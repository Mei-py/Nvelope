"""D385. Optional envelope instructions apply once alongside the cash legs."""

from dataclasses import dataclass
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import Http404
from django.views.decorators.debug import sensitive_variables

from budgets.models import Budget
from envelopes.funding import ZERO, Position, assigned, balances, position
from envelopes.models import EnvelopeEntry, EnvelopeType, FundingEvent
from shared.money import parse_money

from .models import Transfer
from .services import positive_amount, validate_reference_ids


def fee_choices(budget: Budget, current: int | None = None) -> list[dict]:
    amounts = balances(budget)
    return [
        dict(
            id=env.pk,
            name=env.name,
            balance=amounts.get(env.pk, ZERO),
            archived=bool(env.archived_at),
            icon_id=env.icon_id,
            color_id=env.color_id,
        )
        for env in budget.envelopes.filter(Q(archived_at=None) | Q(pk=current)).order_by(
            "name", "pk"
        )
    ]


@dataclass(frozen=True)
class Instruction:
    fee_envelope_id: int | None = None
    source_envelope_id: int | None = None
    destination_envelope_id: int | None = None
    envelope_amount: Decimal | None = None

    def principal(self) -> dict[int, Decimal]:
        if self.source_envelope_id is None or self.envelope_amount is None:
            return {}
        changes = {self.source_envelope_id: -self.envelope_amount}
        if self.destination_envelope_id:
            changes[self.destination_envelope_id] = self.envelope_amount
        return changes

    def changes(self, fee: Decimal | None) -> dict[int, Decimal]:
        changes = self.principal()
        if self.fee_envelope_id and fee:
            pk = self.fee_envelope_id
            changes[pk] = changes.get(pk, ZERO) - fee
        return changes


def make_instruction(
    *,
    amount: Decimal,
    fee: Decimal | None,
    fee_envelope_id: int | None = None,
    source_envelope_id: int | None = None,
    destination_envelope_id: int | None = None,
    envelope_amount: Decimal | str | int | None = None,
) -> Instruction:
    ids = (fee_envelope_id, source_envelope_id, destination_envelope_id)
    validate_reference_ids(*(pk for pk in ids if pk is not None))
    if fee_envelope_id and not fee:
        raise ValidationError("Для списания из конверта укажите комиссию.")
    if destination_envelope_id and (
        not source_envelope_id or destination_envelope_id == source_envelope_id
    ):
        raise ValidationError("Выберите разные конверты для перевода.")
    if (source_envelope_id is None) != (envelope_amount is None):
        raise ValidationError("Укажите исходный конверт и сумму.")
    value = positive_amount(envelope_amount) if envelope_amount is not None else None
    if value and value > amount:
        raise ValidationError("Сумма из конверта превышает сумму перевода.")
    return Instruction(fee_envelope_id, source_envelope_id, destination_envelope_id, value)


@sensitive_variables()
def read_instruction(budget: Budget, transfer: Transfer) -> Instruction:
    """Reconstruct only this transfer's postings, including a removed fee's source."""
    if (
        transfer.outgoing.account.budget_id != budget.pk
        or transfer.incoming.account.budget_id != budget.pk
        or (transfer.fee_id and transfer.fee.account_id != transfer.outgoing.account_id)
    ):
        raise Http404
    events = FundingEvent.objects.filter(
        movement_id__in=[transfer.outgoing_id, transfer.incoming_id, transfer.fee_id]
    ).prefetch_related("entries__envelope")
    invalid = "Проверьте журнал перевода."
    source = target = fee_source = value = None
    for event in events:
        entries = list(event.entries.all())
        if (
            event.budget_id != budget.pk
            or any(row.envelope.budget_id != budget.pk for row in entries)
            or event.effective_date != transfer.outgoing.effective_date
            or event.effective_time != transfer.outgoing.effective_time
        ):
            raise ValidationError(invalid)
        if event.kind == FundingEvent.Kind.TRANSFER_FEE:
            if (
                event.movement_id != transfer.fee_id
                or len(entries) != 1
                or entries[0].amount != transfer.fee.amount
            ):
                raise ValidationError(invalid)
            fee_source = entries[0].envelope_id
        elif event.kind == FundingEvent.Kind.TRANSFER and event.movement_id == transfer.outgoing_id:
            debits = [row for row in entries if row.amount < 0]
            credits = [row for row in entries if row.amount > 0]
            if len(debits) != 1 or len(credits) > 1:
                raise ValidationError(invalid)
            source, value = debits[0].envelope_id, -debits[0].amount
            if value > -transfer.outgoing.amount or (credits and credits[0].amount != value):
                raise ValidationError(invalid)
            target = credits[0].envelope_id if credits else None
        else:
            raise ValidationError(invalid)
    return Instruction(fee_source, source, target, value)


@dataclass(frozen=True)
class TransferPlan:
    budget_id: int
    rows: list[dict]
    instruction: Instruction
    old_movement_ids: tuple[int, ...]
    requires_confirmation: bool

    def clear(self) -> None:
        if self.old_movement_ids:
            FundingEvent.objects.filter(
                budget_id=self.budget_id, movement_id__in=self.old_movement_ids
            ).delete()

    @sensitive_variables()
    def post(self, budget: Budget, transfer: Transfer) -> None:
        principal = self.instruction.principal()
        fee_id = self.instruction.fee_envelope_id
        charges = {fee_id: transfer.fee.amount} if fee_id else {}
        for kind, movement, entries in (
            (FundingEvent.Kind.TRANSFER, transfer.outgoing, principal),
            (FundingEvent.Kind.TRANSFER_FEE, transfer.fee, charges),
        ):
            if entries:
                event = FundingEvent.objects.create(
                    budget=budget,
                    budget_revision=budget.revision + 1,
                    movement=movement,
                    effective_date=movement.effective_date,
                    effective_time=movement.effective_time,
                    kind=kind,
                )
                EnvelopeEntry.objects.bulk_create(
                    [
                        EnvelopeEntry(event=event, envelope_id=pk, amount=value)
                        for pk, value in entries.items()
                    ]
                )


@sensitive_variables()
def project_transfer(
    budget: Budget,
    *,
    fee: Decimal | None,
    instruction: Instruction,
    old_transfer: Transfer | None = None,
) -> TransferPlan:
    old = Instruction()
    old_fee = ZERO
    ids = ()
    if old_transfer:
        old = read_instruction(budget, old_transfer)
        if old_transfer.fee_id:
            old_fee = -old_transfer.fee.amount
        ids = tuple(pk for pk in (old_transfer.outgoing_id, old_transfer.fee_id) if pk)
    prior = old.changes(old_fee)
    changes = instruction.changes(fee)
    amounts = balances(budget)
    before = position(budget, amounts)
    affected = changes.keys() | prior.keys()
    envelopes = {env.pk: env for env in budget.envelopes.filter(pk__in=affected).order_by("pk")}
    if envelopes.keys() != affected:
        raise Http404
    rows = []
    confirm = False
    for pk, env in envelopes.items():
        current = amounts.get(pk, ZERO)
        delta = changes.get(pk, ZERO) - prior.get(pk, ZERO)
        if env.archived_at and (delta or old != instruction):
            raise ValidationError("Сначала восстановите конверт из архива.")
        if delta < ZERO and current < -delta:
            raise ValidationError("Недостаточно денег в конверте для изменения перевода.")
        if pk == instruction.fee_envelope_id == instruction.destination_envelope_id and (
            instruction != old or fee > old_fee
        ):
            # A new incoming assignment cannot fund its own fee.
            if fee > current - prior.get(pk, ZERO):
                raise ValidationError("В конверте недостаточно денег для комиссии.")
        if delta:
            amounts[pk] = parse_money(current + delta)
            rows.append(
                dict(name=f"Конверт «{env.name}»", before=str(current), after=str(amounts[pk]))
            )
            if delta < ZERO and env.envelope_type == EnvelopeType.REQUIRED:
                confirm = True
    after = Position(before.cash + old_fee - (fee or ZERO), assigned(amounts))
    rows.extend(
        [
            dict(name="Средства в бюджете", before=str(before.cash), after=str(after.cash)),
            dict(name="Не распределено", before=str(before.free), after=str(after.free)),
        ]
    )
    if before.gap or after.gap:
        rows.append(dict(name="Не хватает в бюджете", before=str(before.gap), after=str(after.gap)))
    return TransferPlan(budget.pk, rows, instruction, ids, confirm)
