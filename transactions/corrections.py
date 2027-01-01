import json
from dataclasses import asdict, dataclass
from datetime import date, datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import ValidationError
from django.core.signing import Signer
from django.db import transaction
from django.db.models import F, Q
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
from envelopes.coverage import FREE, project_sources
from envelopes.models import EnvelopeSubcategory

from .bill_payments import linked_bill, payment_effect, set_closure
from .history import _events
from .purchase_funding import linked_sources, return_sources
from .receipt_funding import project_receipt
from .reconciliation_funding import project_reconciliation
from .revisions import record_revision, snapshot
from .services import (
    check_revision,
    lock_budget,
    positive_amount,
    project_balance,
    require_confirmation,
    validate_reference_ids,
)
from .transfer_funding import Instruction, make_instruction, project_transfer, read_instruction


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
    fee_envelope_id: int | None = None
    occurrence_id: int | None = None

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
            bill_id=F("expense_lines__occurrence_id"),
        ),
        pk=movement_id,
    )
    kind = movement.movement_type
    destination_id = fee = category_id = fee_envelope_id = None
    if kind == MovementType.TRANSFER_OUT:
        kind = "transfer"
        transfer = movement.outgoing_transfer
        destination_id = transfer.incoming.account_id
        if transfer.fee:
            fee = -transfer.fee.amount
            fee_envelope_id = read_instruction(budget, transfer).fee_envelope_id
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
        fee_envelope_id,
        movement.bill_id,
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
        data.get("fee_envelope_id", old.fee_envelope_id) if fee else None,
        old.occurrence_id if envelope == old.envelope_id else None,
    )


def _check_deletion(budget: Budget, account: Account, amount: Decimal) -> None:
    if account.current_balance < amount:
        raise ValidationError("На счёте недостаточно средств для удаления дохода.")
    if funding.free_funds(budget) < amount:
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


def _transfer_projection(budget: Budget, movement: AccountMovement, new: Entry | None):
    transfer = movement.outgoing_transfer
    original = read_instruction(budget, transfer)
    instruction = Instruction()
    if new:
        # A change of accounts alone never selects or releases envelope money.
        instruction = make_instruction(
            amount=new.amount,
            fee=new.fee,
            fee_envelope_id=new.fee_envelope_id,
            source_envelope_id=original.source_envelope_id,
            destination_envelope_id=original.destination_envelope_id,
            envelope_amount=original.envelope_amount,
        )
    return project_transfer(
        budget, fee=new.fee if new else None, instruction=instruction, old_transfer=transfer
    )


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


@dataclass(frozen=True)
class Coverage:
    addition: Decimal
    deferred: bool
    review: dict | None
    contributions: dict[int, Decimal]
    sources: dict | None


def _coverage(
    budget: Budget,
    movement: AccountMovement,
    old: Entry,
    new: Entry | None,
    balances: list[dict],
    cash_delta: Decimal,
    data: dict,
) -> Coverage:
    choice = data.get("coverage", "")
    selected = data.get("contributions")
    confirmed = data.get("confirm_required", False)
    if choice and selected is not None:
        raise ValidationError("Выберите один способ покрытия.")
    line = movement.expense_lines.get()
    prior = linked_sources(budget, line)
    added = sum(prior.values(), funding.ZERO)
    used = old.amount - added if not old.outside_budget else funding.ZERO
    amounts = funding.balances(budget)
    state = funding.position(budget, amounts)
    restored = amounts.copy()
    restored[old.envelope_id] = restored.get(old.envelope_id, funding.ZERO) + used
    for pk, value in prior.items():
        if pk:
            restored[pk] = restored.get(pk, funding.ZERO) + value
    contributions = {}
    deferred = False
    review = sources = None
    if (
        not old.outside_budget
        and (not new or old.envelope_id != new.envelope_id or old.amount != new.amount)
        and line.envelope.archived_at
    ):
        raise ValidationError("Сначала восстановите конверт из архива.")
    if new and not new.outside_budget:
        current = amounts.get(new.envelope_id, funding.ZERO)
        eligible = state.free
        candidates = amounts
        if old.envelope_id == new.envelope_id:
            delta = new.amount - old.amount
            contributions = prior.copy()
            if delta < 0 and added:
                contributions, sources = return_sources(
                    budget, prior, min(-delta, added), selected, amounts, state.free
                )
            shortage = max(funding.ZERO, delta - max(funding.ZERO, current))
            deferred = line.deferred and sum(contributions.values(), funding.ZERO) < new.amount
        else:
            candidates = restored
            eligible = funding.Position(state.cash + old.amount, funding.assigned(restored)).free
            shortage = max(
                funding.ZERO,
                new.amount - max(funding.ZERO, restored.get(new.envelope_id, funding.ZERO)),
            )
        if shortage:
            free = funding.ZERO if state.blocked else eligible
            available = min(shortage, free)
            method = (
                "custom"
                if selected is not None
                else choice or ("free" if available == shortage else "later")
            )
            if method == "free" and not available:
                raise ValidationError("Нет свободных средств для покрытия.")
            sources = project_sources(
                budget,
                amounts=candidates,
                target_id=new.envelope_id,
                needed=shortage,
                free=free,
                contributions={FREE: available} if method == "free" else selected,
                confirm_required=confirmed,
            )
            for item in sources["items"]:
                pk = int(item["id"])
                value = Decimal(item["amount"])
                if value:
                    contributions[pk] = contributions.get(pk, funding.ZERO) + value
            applied = Decimal(sources["total"])
            if method == "custom" and not applied:
                sources["ready"] = False
            review = dict(
                needed=str(shortage), available=str(available), applied=str(applied), choice=method
            )
            deferred |= applied < shortage
    if (
        (choice and not review)
        or (selected is not None and not sources)
        or (confirmed and not review)
    ):
        raise ValidationError("Проверьте покрытие расхода.")
    addition = sum(contributions.values(), funding.ZERO)
    ids = {old.envelope_id, *prior, *contributions} - {FREE}
    if new and not new.outside_budget:
        ids.add(new.envelope_id)
    for env in budget.envelopes.filter(pk__in=ids).order_by("pk"):
        before = amounts.get(env.pk, funding.ZERO)
        after = restored.get(env.pk, funding.ZERO) - contributions.get(env.pk, funding.ZERO)
        if new and not new.outside_budget and env.pk == new.envelope_id:
            after += addition - new.amount
            if sources:
                sources.update(name=env.name, before=str(before), after=str(after))
        if after != before:
            if env.archived_at:
                raise ValidationError("Сначала восстановите конверт из архива.")
            balances.append(
                dict(name=f"Конверт «{env.name}»", before=str(before), after=str(after))
            )
            amounts[env.pk] = parse_money(after)
    projected = funding.Position(state.cash + cash_delta, funding.assigned(amounts))
    funding.set_free_preview(sources, projected)
    for label, previous, result in (
        ("Свободно", state.free, projected.free),
        ("Не хватает в бюджете", state.gap, projected.gap),
    ):
        if previous != result:
            balances.append(dict(name=label, before=str(previous), after=str(result)))
    return Coverage(addition, deferred, review, contributions, sources)


def _write(
    movement: AccountMovement,
    old: Entry,
    new: Entry | None,
    budget: Budget,
    coverage: Coverage | None,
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
        if line.envelope_id != new.envelope_id:
            line.envelope_version = funding.current_version(budget, new.envelope_id)
        if coverage is not None:
            line.deferred = coverage.deferred
        line.amount = new.amount
        line.category_id = new.category_id
        line.envelope_id = new.envelope_id
        line.occurrence_id = new.occurrence_id
        line.subcategory_id = new.subcategory_id
        line.outside_budget = new.outside_budget
        line.save()
        if rewrite and not new.outside_budget:
            funding.record_purchase(budget, line, coverage.addition, coverage.contributions)
    elif new.kind == "transfer":
        _write_transfer(movement, new)


def _bill_projection(
    budget: Budget,
    old: Entry,
    new: Entry | None,
    balances: list[dict],
    decision: str,
    *,
    save: bool,
) -> dict | None:
    if not old.occurrence_id or (new and old.amount == new.amount and new.occurrence_id):
        if decision:
            raise ValidationError("Для этого изменения нельзя выбрать остаток платежа.")
        return None
    bill = linked_bill(budget, old.occurrence_id, lock=save)
    # Exclude only the corrected line, keeping every other actual payment.
    remaining = bill.amount - (bill.paid - old.amount)
    removed = not new or not new.occurrence_id
    if removed:
        if decision:
            raise ValidationError("При снятии связи нельзя закрыть платёж.")
        effect = dict(name=bill.name, date=bill.due_date, removed=True, ready=True)
        after = max(funding.ZERO, remaining)
    else:
        effect = payment_effect(bill, remaining, new.amount, decision, save=save)
        after = funding.ZERO if decision == "close" else max(funding.ZERO, effect["difference"])
    balances.append(
        dict(
            name=f"К оплате · {bill.name}",
            before=str(bill.outstanding),
            after=str(after) if effect["ready"] else None,
        )
    )
    return effect


@sensitive_variables()
def _prepare(budget: Budget, movement_id: int, data: dict, *, save: bool) -> dict:
    check_revision(budget, data["revision"])
    today = budget.local_date()
    movement, old = read_entry(budget, movement_id)
    if data["kind"] and data["kind"] != old.kind:
        raise ValidationError("Нельзя менять тип операции.")
    new = _edit(budget, old, data) if data["action"] == "edit" else None
    if data.get("fee_envelope_id") and (not new or not new.fee):
        raise ValidationError("Источник можно выбрать только для комиссии перевода.")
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
    overdrawn = []
    for account_id, account in accounts.items():
        delta = after.get(account_id, 0) - before.get(account_id, 0)
        day = new.day if new and account_id in after else old.day
        balance = project_balance(account, day, today, delta)
        if balance.projected_balance < 0 and delta < 0:
            overdrawn.append({"id": str(account_id), "name": account.name})
        balances.append(
            {
                "id": account_id,
                "name": account.name,
                "before": str(balance.current_balance),
                "after": str(balance.projected_balance),
            }
        )
        account.current_balance = balance.projected_balance
    cash_delta = sum(after.values(), funding.ZERO) - sum(before.values(), funding.ZERO)
    transfer_plan = None
    if old.kind == "transfer":
        transfer_plan = _transfer_projection(budget, movement, new)
        balances.extend(transfer_plan.rows)
    receipt = None
    adjustment = None
    amounts = data.get("receipt_amounts", {})
    if old.kind == "income":
        receipt = project_receipt(
            budget, movement, cash_delta, accounts, amounts, balances, deleting=new is None
        )
    elif old.kind == "adjustment" and (not new or new.amount != old.amount):
        adjustment = project_reconciliation(
            budget,
            delta=new.amount if new else funding.ZERO,
            selected=amounts,
            old_movement=movement,
        )
        balances.extend(adjustment.rows)
    elif amounts:
        raise ValidationError("Для этого изменения нельзя выбрать конверты.")
    selection = adjustment.review if adjustment else receipt.review if receipt else None
    if not old.envelope_id and (
        data.get("contributions") is not None or data.get("confirm_required")
    ):
        raise ValidationError("Выбор источников доступен только для расхода.")
    coverage = (
        _coverage(budget, movement, old, new, balances, cash_delta, data)
        if old.envelope_id
        else None
    )
    review = coverage.review if coverage else None
    payment = _bill_projection(budget, old, new, balances, data.get("remainder", ""), save=save)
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
        or old.fee_envelope_id != new.fee_envelope_id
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
                payment,
                asdict(coverage) if coverage else None,
                asdict(receipt) if receipt else None,
                adjustment.review if adjustment else None,
                reconcile,
            ],
            default=str,
        )
    )
    if not save:
        return dict(
            confirmation=signature,
            payment=payment,
            required_fee=bool(transfer_plan and transfer_plan.requires_confirmation),
            coverage=review,
            sources=coverage.sources if coverage else None,
            receipt_funding=selection,
            balances=balances,
            overdraft=bool(overdrawn),
            reconcile=reconcile,
            months=months,
        )
    require_confirmation(signature, data["confirmation"], "Проверьте изменения ещё раз.")
    if coverage and coverage.sources and not coverage.sources["ready"]:
        raise ValidationError("Проверьте суммы и подтвердите источники покрытия.")
    if adjustment and selection and not selection["ready"]:
        raise ValidationError("Полностью покройте разницу из конвертов.")
    if overdrawn and data["confirm_overdraft"] != "1":
        raise ValidationError("Подтвердите отрицательный остаток.")
    if new == old:
        return dict(saved=True, revision=budget.revision, reconcile=False)
    original = snapshot(budget, movement)
    if payment:
        set_closure(linked_bill(budget, old.occurrence_id), payment.get("decision") == "close")
    effects = receipt.post(budget, movement) if receipt else None
    replace_funding = transfer_plan and (
        not new
        or old.fee_envelope_id != new.fee_envelope_id
        or (old.fee, old.day, old.clock) != (new.fee, new.day, new.clock)
    )
    if replace_funding:
        transfer_plan.clear()
    if adjustment:
        adjustment.clear()
    _write(movement, old, new, budget, coverage)
    if adjustment and new:
        adjustment.post(budget, movement)
    if replace_funding and new:
        transfer_plan.post(budget, movement.outgoing_transfer)
    record_revision(budget, movement, original, effects=effects)
    for account in accounts.values():
        if after.get(account.pk, 0) != before.get(account.pk, 0):
            account.save(update_fields=["current_balance", "updated_at"])
    budget.revision += 1
    budget.save(update_fields=["revision"])
    result = dict(saved=True, revision=budget.revision, reconcile=reconcile)
    if overdrawn:
        result["reconcile_accounts"] = overdrawn
    return result


@sensitive_variables()
def apply_correction(user: User | AnonymousUser, movement_id: int, data: dict) -> dict:
    if data["confirmation"]:
        with transaction.atomic(durable=True):
            return _prepare(lock_budget(user), movement_id, data, save=True)
    budget = get_budget(user)
    preview = _prepare(budget, movement_id, data, save=False)
    check_revision(get_budget(user), budget.revision)
    return preview
