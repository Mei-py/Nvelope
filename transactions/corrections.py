import json
from dataclasses import asdict, dataclass
from datetime import date, datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import ValidationError
from django.core.signing import Signer
from django.db import transaction
from django.db.models import F, Q, Sum
from django.db.models.functions import Coalesce
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.debug import sensitive_variables

from accounts.models import Account, AccountMovement, MovementType, Reconciliation
from accounts.validators import parse_money
from budgets.models import Budget
from budgets.selectors import get_budget
from envelopes import funding
from envelopes.models import EnvelopeSubcategory

from .history import _events
from .services import (
    check_revision,
    lock_budget,
    positive_amount,
    project_balance,
    require_confirmation,
    validate_reference_ids,
)


@dataclass(frozen=True)
class Entry:
    kind: str
    account_id: int
    amount: Decimal
    day: date
    clock: time
    comment: str
    category_id: int | None = None
    income_source_id: int | None = None
    destination_id: int | None = None
    fee: Decimal | None = None

    envelope_id: int | None = None
    subcategory_id: int | None = None
    outside_budget: bool = False

    def movements(self) -> dict[int, Decimal]:
        if self.destination_id:
            return {
                self.account_id: -self.amount - (self.fee or 0),
                self.destination_id: self.amount,
            }
        return {self.account_id: -self.amount if self.kind == "expense" else self.amount}


def read_entry(budget: Budget, movement_id: int) -> tuple[AccountMovement, Entry]:
    validate_reference_ids(movement_id)
    events = _events(budget, date.min, date.max).select_related(
        "account", "income_source", "outgoing_transfer__incoming__account", "outgoing_transfer__fee"
    )
    movement = get_object_or_404(
        events.annotate(
            category_id=F("expense_lines__category_id"),
            category_name=Coalesce(
                "expense_lines__category__name",
                "expense_lines__subcategory__name",
                "expense_lines__envelope__name",
            ),
            linked=F("expense_lines__envelope_id"),
            child=F("expense_lines__subcategory_id"),
            outside=F("expense_lines__outside_budget"),
        ),
        pk=movement_id,
    )
    kind = movement.movement_type
    destination_id = fee = category_id = None
    if kind == MovementType.TRANSFER_OUT:
        kind = "transfer"
        transfer = movement.outgoing_transfer
        destination_id = transfer.incoming.account_id
        if transfer.fee:
            fee = -transfer.fee.amount
    elif kind == MovementType.EXPENSE:
        category_id = movement.category_id
    elif kind == MovementType.ADJUSTMENT:
        get_object_or_404(Reconciliation, adjustment=movement, account_id=movement.account_id)
    return movement, Entry(
        kind,
        movement.account_id,
        movement.amount if kind == MovementType.ADJUSTMENT else abs(movement.amount),
        movement.effective_date,
        movement.effective_time,
        movement.comment,
        category_id,
        movement.income_source_id,
        destination_id,
        fee,
        movement.linked,
        movement.child,
        bool(movement.outside),
    )


@sensitive_variables()
def _edit(budget: Budget, old: Entry, data: dict) -> Entry:
    account = data["account_id"]
    day = data["effective_date"]
    clock = data["effective_time"]
    if old.kind == "adjustment":
        if (
            (account and account != old.account_id)
            or (day and day != old.day)
            or (clock and clock != old.clock)
        ):
            raise ValidationError("Счёт и время корректировки менять нельзя.")
        account, day, clock = old.account_id, old.day, old.clock
        value = data["amount"]
        if value.startswith("+") and value[1:2].isdigit():
            value = value[1:]
        amount = parse_money(value)
        if not amount:
            raise ValidationError("Корректировка не может быть нулевой.")
    else:
        amount = positive_amount(data["amount"])
        if not account or not day or not clock:
            raise ValidationError("Укажите счёт, дату и время операции.")
    category = source = destination = fee = None
    envelope, child, outside = old.envelope_id, old.subcategory_id, old.outside_budget
    if envelope:
        purpose = data.get("purpose")
        current = f"child:{child}" if child else f"envelope:{envelope}"
        if purpose and purpose != current:
            kind, value = purpose.split(":")
            pk = int(value)
            validate_reference_ids(pk)
            if kind == "child":
                selected = get_object_or_404(
                    EnvelopeSubcategory,
                    pk=pk,
                    envelope__budget=budget,
                    envelope__archived_at=None,
                    archived_at=None,
                )
                envelope, child = selected.envelope_id, pk
            else:
                envelope = get_object_or_404(budget.envelopes, pk=pk, archived_at=None).pk
                child = None
        if account != old.account_id:
            outside = not get_object_or_404(budget.accounts, pk=account).include_in_budget
    elif old.kind == "expense":
        category = data["category_id"]
        if not category:
            raise ValidationError("Выберите категорию.")
        if category != old.category_id:
            get_object_or_404(
                budget.expense_categories.filter(Q(parent=None) | Q(parent__budget=budget)),
                pk=category,
                archived_at=None,
                parent__archived_at=None,
            )
    if old.kind == "income":
        source = data["income_source_id"]
        if source and source != old.income_source_id:
            get_object_or_404(budget.income_sources, pk=source, archived_at=None)
    if old.kind == "transfer":
        destination = data["destination_id"]
        if not destination or destination == account:
            raise ValidationError("Выберите другой счёт для зачисления.")
        if data["fee"]:
            fee = parse_money(data["fee"]) or None
            if fee and fee < 0:
                raise ValidationError("Комиссия не может быть отрицательной.")
    return Entry(
        old.kind,
        account,
        amount,
        day,
        clock,
        data["comment"],
        category,
        source,
        destination,
        fee,
        envelope,
        child,
        outside,
    )


def _check_deletion(budget: Budget, account: Account, amount: Decimal) -> None:
    if account.current_balance < amount:
        raise ValidationError("На счёте недостаточно средств для удаления дохода.")
    if account.include_in_budget:
        available = funding.free_funds(budget)
        if available < amount:
            raise ValidationError("В бюджете недостаточно средств для удаления дохода.")


def _recheck(budget: Budget, old: Entry, new: Entry | None, posted_at: datetime) -> bool:
    if new and old.movements() == new.movements() and (old.day, old.clock) == (new.day, new.clock):
        return False
    if old.kind == "adjustment":
        return True
    zone = ZoneInfo(budget.timezone)
    for entry in (old, new):
        if not entry:
            continue
        since = datetime.combine(entry.day, entry.clock, tzinfo=zone)
        # A later clock time today still affects the balance as soon as it is posted.
        if entry is old:
            since = min(since, posted_at)
        if Reconciliation.objects.filter(
            account_id__in=entry.movements(), voided_at=None, confirmed_at__gte=since
        ).exists():
            return True
    return False


def _write_transfer(movement: AccountMovement, entry: Entry) -> None:
    transfer = movement.outgoing_transfer
    incoming = transfer.incoming
    incoming.account_id = entry.destination_id
    incoming.amount = entry.amount
    incoming.effective_date = entry.day
    incoming.effective_time = entry.clock
    incoming.save()
    old_fee = transfer.fee
    if entry.fee:
        fee = old_fee or AccountMovement(movement_type=MovementType.TRANSFER_FEE)
        fee.account_id = entry.account_id
        fee.amount = -entry.fee
        fee.effective_date = entry.day
        fee.effective_time = entry.clock
        fee.save()
        transfer.fee = fee
    else:
        transfer.fee = None
    transfer.save()
    if old_fee and not entry.fee:
        old_fee.delete()


def _coverage(
    budget: Budget,
    movement: AccountMovement,
    old: Entry,
    new: Entry | None,
    balances: list[dict],
    eligible_delta: Decimal,
) -> Decimal:
    line = movement.expense_lines.get()
    if (
        line.funding_events.exclude(budget=budget).exists()
        or line.funding_events.filter(~Q(entries__envelope_id=line.envelope_id)).exists()
        or funding.EnvelopeEntry.objects.filter(event__line=line)
        .exclude(envelope_id=line.envelope_id)
        .exists()
    ):
        raise ValidationError("Проверьте журнал конверта.")
    added = line.funding_events.filter(kind="allocation").aggregate(
        total=Sum("entries__amount", default=funding.ZERO)
    )["total"]
    used = old.amount - added if not old.outside_budget else funding.ZERO
    amounts = funding.balances(budget)
    needed = spent = funding.ZERO
    if new and not new.outside_budget:
        current = amounts.get(new.envelope_id, funding.ZERO)
        if old.envelope_id == new.envelope_id and not old.outside_budget:
            # Later independent allocations must survive edits to the original purchase.
            delta = new.amount - old.amount
            needed = (
                max(funding.ZERO, added + delta)
                if delta <= 0
                else added + max(funding.ZERO, delta - current)
            )
        else:
            needed = max(funding.ZERO, new.amount - current)
        spent = new.amount - needed
    free = funding.residual(budget)
    projected_free = free + eligible_delta - used + spent
    if (needed > added or (needed and new and old.envelope_id != new.envelope_id)) and (
        needed - added > free
        or projected_free < 0
        or budget.accounts.filter(current_balance__lt=0).exists()
    ):
        raise ValidationError("Сначала полностью покройте расход и погасите отрицательные остатки.")
    ids = {old.envelope_id}
    if new:
        ids.add(new.envelope_id)
    for env in budget.envelopes.filter(pk__in=ids).order_by("pk"):
        before = amounts.get(env.pk, funding.ZERO)
        after = (
            before
            + (used if env.pk == old.envelope_id else 0)
            - (spent if new and env.pk == new.envelope_id else 0)
        )
        if after != before:
            if env.archived_at:
                raise ValidationError("Сначала восстановите конверт из архива.")
            balances.append(
                dict(name=f"Конверт «{env.name}»", before=str(before), after=str(after))
            )
    if projected_free != free:
        balances.append(
            dict(
                name="Свободно",
                before=str(max(funding.ZERO, free)),
                after=str(max(funding.ZERO, projected_free)),
            )
        )
    return needed


def _write(
    movement: AccountMovement,
    old: Entry,
    new: Entry | None,
    budget: Budget,
    addition: Decimal | None,
) -> None:
    rewrite = old.envelope_id and (
        not new
        or (old.amount, old.envelope_id, old.day, old.clock, old.outside_budget)
        != (new.amount, new.envelope_id, new.day, new.clock, new.outside_budget)
    )
    if rewrite:
        movement.expense_lines.get().funding_events.all().delete()
    if old.kind == "adjustment" and (not new or old.amount != new.amount):
        check = Reconciliation.objects.filter(account_id=old.account_id, adjustment=movement)
        check.filter(voided_at=None).update(voided_at=timezone.now())
        if not new:
            check.update(adjustment=None)
    if not new:
        if old.kind == "transfer":
            transfer = movement.outgoing_transfer
            transfer.delete()
            transfer.incoming.delete()
            if transfer.fee:
                transfer.fee.delete()
        elif old.kind == "expense":
            movement.expense_lines.all().delete()
        movement.delete()
        return
    movement.account_id = new.account_id
    movement.effective_date = new.day
    movement.effective_time = new.clock
    movement.comment = new.comment
    movement.amount = -new.amount if new.kind in ("expense", "transfer") else new.amount
    movement.income_source_id = new.income_source_id
    movement.save()
    if new.kind == "expense":
        line = movement.expense_lines.get()
        line.amount = new.amount
        line.category_id = new.category_id
        line.envelope_id = new.envelope_id
        line.subcategory_id = new.subcategory_id
        line.outside_budget = new.outside_budget
        line.save()
        if rewrite and not new.outside_budget:
            funding.record_purchase(budget, line, addition)
    elif new.kind == "transfer":
        _write_transfer(movement, new)


@sensitive_variables()
def _prepare(budget: Budget, movement_id: int, data: dict, *, save: bool) -> dict:
    check_revision(budget, data["revision"])
    today = budget.local_date()
    movement, old = read_entry(budget, movement_id)
    if data["kind"] and data["kind"] != old.kind:
        raise ValidationError("Нельзя менять тип операции.")
    new = _edit(budget, old, data) if data["action"] == "edit" else None
    before = old.movements()
    after = new.movements() if new else {}
    ids = before.keys() | after.keys()
    query = budget.accounts.filter(pk__in=ids).order_by("pk")
    if save:
        query = query.select_for_update()
    accounts = {a.pk: a for a in query}
    if ids != accounts.keys():
        raise Http404
    if any(a.archived_at for a in accounts.values()):
        raise ValidationError("Сначала восстановите счёт из архива.")
    if not new and old.kind == "income":
        _check_deletion(budget, accounts[old.account_id], old.amount)
    balances = []
    overdraft = False
    for account_id, account in accounts.items():
        delta = after.get(account_id, 0) - before.get(account_id, 0)
        day = new.day if new and account_id in after else old.day
        balance = project_balance(account, day, today, delta)
        overdraft |= balance.projected_balance < 0 and delta < 0
        balances.append(
            {
                "id": account_id,
                "name": account.name,
                "before": str(balance.current_balance),
                "after": str(balance.projected_balance),
            }
        )
        account.current_balance = balance.projected_balance
    eligible_delta = sum(
        (after.get(pk, 0) - before.get(pk, 0) for pk, a in accounts.items() if a.include_in_budget),
        funding.ZERO,
    )
    if (
        old.kind == "income"
        and new
        and eligible_delta < 0
        and -eligible_delta > funding.free_funds(budget)
        and any(funding.balances(budget).values())
    ):
        raise ValidationError("Сначала освободите распределённые средства.")
    addition = (
        _coverage(budget, movement, old, new, balances, eligible_delta) if old.envelope_id else None
    )
    reconcile = _recheck(budget, old, new, movement.created_at)
    months = []
    if new and old.day.replace(day=1) != new.day.replace(day=1):
        months = [old.day.isoformat()[:7], new.day.isoformat()[:7]]
    elif old.day < today.replace(day=1) and (
        not new
        or before != after
        or old.day != new.day
        or old.envelope_id != new.envelope_id
        or old.subcategory_id != new.subcategory_id
        or old.category_id != new.category_id
        or old.income_source_id != new.income_source_id
    ):
        months = [old.day.isoformat()[:7]]
    signature = Signer(salt="transactions.correction").signature(
        json.dumps(
            [
                budget.owner_id,
                budget.pk,
                budget.revision,
                today,
                movement_id,
                asdict(old),
                asdict(new) if new else None,
                balances,
                reconcile,
            ],
            default=str,
        )
    )
    if not save:
        return dict(
            confirmation=signature,
            balances=balances,
            overdraft=overdraft,
            reconcile=reconcile,
            months=months,
        )
    require_confirmation(signature, data["confirmation"], "Проверьте изменения ещё раз.")
    if overdraft and data["confirm_overdraft"] != "1":
        raise ValidationError("Подтвердите отрицательный остаток.")
    _write(movement, old, new, budget, addition)
    for account in accounts.values():
        if after.get(account.pk, 0) != before.get(account.pk, 0):
            account.save(update_fields=["current_balance", "updated_at"])
    budget.revision += 1
    budget.save(update_fields=["revision"])
    return dict(saved=True, revision=budget.revision, reconcile=reconcile)


@sensitive_variables()
def apply_correction(user: User | AnonymousUser, movement_id: int, data: dict) -> dict:
    if data["confirmation"]:
        with transaction.atomic(durable=True):
            return _prepare(lock_budget(user), movement_id, data, save=True)
    budget = get_budget(user)
    preview = _prepare(budget, movement_id, data, save=False)
    check_revision(get_budget(user), budget.revision)
    return preview
