"""Private transaction history, written under the same budget lock as the operation."""

from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Exists, OuterRef
from django.utils import timezone
from django.views.decorators.debug import sensitive_variables

from accounts.models import AccountMovement, MovementType, Reconciliation
from budgets.models import Budget
from envelopes.models import FundingEvent

from .models import RevisionAction, TransactionRevision, Transfer


def _money(amount: Decimal) -> str:
    return format(amount, ".2f")


def _movement(row: AccountMovement) -> dict:
    return {
        "id": row.pk,
        "account_id": row.account_id,
        "movement_type": row.movement_type,
        "amount": _money(row.amount),
        "effective_date": row.effective_date.isoformat(),
        "effective_time": row.effective_time.isoformat() if row.effective_time else None,
        "income_source_id": row.income_source_id,
        "comment": row.comment,
    }


def _funding(budget: Budget, events: list[FundingEvent]) -> list[dict]:
    result = []
    for event in events:
        entries = list(
            event.entries.order_by("pk").values_list("envelope_id", "amount", "envelope__budget_id")
        )
        if event.budget_id != budget.pk or any(owner != budget.pk for _, _, owner in entries):
            raise ValidationError("Проверьте журнал конвертов.")
        result.append(
            dict(
                id=event.pk,
                kind=event.kind,
                movement_id=event.movement_id,
                line_id=event.line_id,
                release_event_id=event.release_event_id,
                receipt_uuid=str(event.receipt_uuid) if event.receipt_uuid else None,
                budget_revision=event.budget_revision,
                effective_date=event.effective_date.isoformat(),
                effective_time=event.effective_time.isoformat(),
                entries=[dict(envelope_id=pk, amount=_money(value)) for pk, value, _ in entries],
            )
        )
    return result


@sensitive_variables()
def snapshot(budget: Budget, movement: AccountMovement) -> dict:
    if movement.account.budget_id != budget.pk:
        raise ValidationError("Проверьте счёт операции.")
    data = _movement(movement)
    kind = movement.movement_type
    if kind == MovementType.EXPENSE:
        data["lines"] = [
            dict(
                id=line.pk,
                amount=_money(line.amount),
                category_id=line.category_id,
                occurrence_id=line.occurrence_id,
                closed_for_less=line.occurrence.closed_for_less if line.occurrence_id else None,
                envelope_id=line.envelope_id,
                subcategory_id=line.subcategory_id,
                envelope_version_id=line.envelope_version_id,
                envelope_type=line.envelope_version.envelope_type
                if line.envelope_version_id
                else None,
                outside_budget=line.outside_budget,
                deferred=line.deferred,
                funding=_funding(budget, list(line.funding_events.order_by("pk"))),
            )
            for line in movement.expense_lines.select_related(
                "envelope_version", "occurrence"
            ).order_by("pk")
        ]
    elif kind == MovementType.TRANSFER_OUT:
        # Re-read after editing: a cached transfer can still reference a removed fee.
        transfer = Transfer.objects.select_related("incoming", "fee").get(
            outgoing=movement, incoming__account__budget=budget
        )
        if transfer.fee and transfer.fee.account_id != movement.account_id:
            raise ValidationError("Проверьте комиссию перевода.")
        data.update(
            transfer_id=transfer.pk,
            incoming=_movement(transfer.incoming),
            fee=_movement(transfer.fee) if transfer.fee else None,
            funding=_funding(
                budget,
                list(
                    FundingEvent.objects.filter(
                        movement_id__in=[movement.pk, transfer.fee_id]
                    ).order_by("pk")
                ),
            ),
        )
    elif kind == MovementType.ADJUSTMENT:
        check = Reconciliation.objects.get(adjustment=movement, account_id=movement.account_id)
        data["reconciliation"] = dict(
            id=check.pk,
            confirmed_at=check.confirmed_at.isoformat(),
            voided_at=check.voided_at.isoformat() if check.voided_at else None,
            recorded_balance=_money(check.recorded_balance),
            observed_balance=_money(check.observed_balance),
        )
        data["funding"] = _funding(budget, list(movement.funding_events.order_by("pk")))
    return data


@sensitive_variables()
def record_revision(
    budget: Budget,
    movement: AccountMovement,
    before: dict | None = None,
    *,
    effects: list[FundingEvent] | None = None,
) -> None:
    """Call before advancing the shared revision. A deleted root keeps its UUID."""
    after = snapshot(budget, movement) if movement.pk else None
    if after is not None and effects:
        after["funding"] = _funding(budget, effects)
    action = RevisionAction.CREATE if before is None else RevisionAction.EDIT
    if after is None:
        action = RevisionAction.DELETE
    TransactionRevision.objects.create(
        budget=budget,
        budget_revision=budget.revision + 1,
        actor_id=budget.owner_id,
        transaction_uuid=movement.transaction_uuid,
        operation_kind=movement.movement_type,
        before=before,
        after=after,
        action=action,
    )


def purge_expired(*, now: datetime | None = None) -> int:
    """Remove whole expired chains, never retry keys or envelope entries."""
    cutoff = (now or timezone.now()) - timedelta(days=30)
    revisions = TransactionRevision.objects
    newer = revisions.filter(
        budget_id=OuterRef("budget_id"),
        transaction_uuid=OuterRef("transaction_uuid"),
        budget_revision__gt=OuterRef("budget_revision"),
    )
    expired = revisions.filter(action=RevisionAction.DELETE, recorded_at__lte=cutoff).filter(
        ~Exists(newer),
        ~Exists(AccountMovement.objects.filter(transaction_uuid=OuterRef("transaction_uuid"))),
    )
    count = 0
    for budget_id in expired.values_list("budget_id", flat=True).distinct():
        while True:
            with transaction.atomic():
                budget = Budget.objects.select_for_update().get(pk=budget_id)
                keys: list[UUID] = list(
                    expired.filter(budget=budget).values_list("transaction_uuid", flat=True)[:500]
                )
                if not keys:
                    break
                count += revisions.filter(budget=budget, transaction_uuid__in=keys).delete()[0]
    return count
