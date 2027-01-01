"""D421/D427. One optional bill per expense line. No additional cash movement."""

from calendar import monthrange
from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404

from budgets.models import Budget
from envelopes.models import PaymentOccurrence
from envelopes.payments import occurrences


def payment_options(
    budget: Budget, today: date, envelopes: list[dict], *, materialize: bool = False
) -> list[dict]:
    # Only the explicit form-opening POST may generate missing monthly occurrences.
    if not envelopes or not budget.payment_schedules.filter(envelope__isnull=False).exists():
        return []
    active = {item["id"] for item in envelopes}
    through = today.replace(day=monthrange(today.year, today.month)[1])
    options = []
    for bill in occurrences(budget, through, include_materialized=True, materialize=materialize):
        remaining = bill.outstanding
        if remaining and str(bill.envelope_id) in active:
            options.append(
                dict(
                    id=str(bill.pk),
                    envelope_id=str(bill.envelope_id),
                    name=bill.name,
                    date=bill.due_date,
                    outstanding=remaining,
                    paid=bill.amount - remaining,
                )
            )
    return options


def linked_bill(budget: Budget, occurrence_id: int, *, lock: bool = False) -> PaymentOccurrence:
    bills = PaymentOccurrence.objects.filter(schedule__budget=budget).select_related(
        "schedule", "version"
    )
    if lock:
        bills = bills.select_for_update()
    return get_object_or_404(bills, pk=occurrence_id)


def set_closure(bill: PaymentOccurrence, close: bool) -> None:
    if bill.closed_for_less != close:
        bill.closed_for_less = close
        bill.save(update_fields=["closed_for_less", "updated_at"])


def payment_effect(
    bill: PaymentOccurrence, remaining: Decimal, amount: Decimal, decision: str, *, save: bool
) -> dict:
    difference = remaining - amount
    if decision not in ("", "later", "close") or (difference <= 0 and decision):
        raise ValidationError("Проверьте решение по остатку платежа.")
    if save and difference > 0 and not decision:
        raise ValidationError("Выберите, доплатить позже или закрыть платёж.")
    return dict(
        name=bill.name,
        date=bill.due_date,
        difference=difference,
        decision=decision,
        ready=difference <= 0 or bool(decision),
    )


def purchase_payment(
    budget: Budget,
    occurrence_id: int | None,
    envelope_id: int | None,
    amount: Decimal,
    decision: str,
    *,
    save: bool,
) -> dict | None:
    if occurrence_id is None:
        if decision:
            raise ValidationError("Сначала выберите платёж.")
        return None
    bill = linked_bill(budget, occurrence_id, lock=save)
    if not envelope_id or bill.envelope_id != envelope_id:
        raise ValidationError("Выберите платёж этого конверта.")
    remaining = bill.outstanding
    if remaining <= 0:
        raise ValidationError("Платёж уже закрыт или отменён.")
    effect = payment_effect(bill, remaining, amount, decision, save=save)
    if save:
        set_closure(bill, decision == "close")
    return effect
