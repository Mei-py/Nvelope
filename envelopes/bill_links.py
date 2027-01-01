"""Bill link deltas join the existing envelope transaction and revision."""

from datetime import date

from django.core.exceptions import ValidationError
from django.http import Http404

from budgets.models import Budget
from shared.money import parse_money
from shared.names import normalize_name

from .models import Envelope, EnvelopeType, PaymentSchedule

LINK_TYPES = (EnvelopeType.REQUIRED, EnvelopeType.EVERYDAY, EnvelopeType.DISCRETIONARY)
INVALID = "Проверьте выбранные платежи."


def bill_id(value: object) -> int:
    if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 19:
        value = int(value)
    if type(value) is not int or not 0 < value < 2**63:
        raise ValidationError(INVALID)
    return value


def bill_value(key: str, value: str) -> object:
    if not isinstance(value, str):
        raise ValidationError(INVALID)
    if key == "amount":
        amount = parse_money(value)
        if amount <= 0:
            raise ValidationError("Введите сумму больше нуля.")
        return amount
    if key == "name":
        name = normalize_name(value)
        if len(name) > 70 or "\x00" in name:
            raise ValidationError("Название платежа должно быть не длиннее 70 символов.")
        return name
    if key == "due_date":
        try:
            return date.fromisoformat(value)
        except ValueError:
            raise ValidationError("Выберите дату платежа.") from None
    if key == "frequency" and value in ("once", "monthly"):
        return value
    raise ValidationError(INVALID)


def new_bill(data: dict) -> dict:
    if not isinstance(data, dict) or set(data) != {"name", "frequency", "due_date", "amount"}:
        raise ValidationError(INVALID)
    return {key: bill_value(key, value) for key, value in data.items()}


def apply_bill_links(budget: Budget, envelope: Envelope | None, changes: list | None) -> bool:
    """Only explicit changes. Never replace the selection from a stale browser list."""
    from .payments import create_payment, link_payment

    if changes is None:
        changes = []
    if not isinstance(changes, list):
        raise ValidationError(INVALID)
    seen = set()
    for change in changes:
        if not isinstance(change, dict):
            raise ValidationError(INVALID)
        destination = change.get("to")
        if destination == "current" and envelope:
            target = envelope.pk
        elif destination is None:
            target = None
        else:
            target = bill_id(destination)
        if set(change) == {"new", "to"}:
            if target and envelope is None:
                raise ValidationError(INVALID)
            create_payment(budget, envelope_id=target, **new_bill(change["new"]), advance=False)
            continue
        if not envelope or set(change) != {"id", "from", "to"}:
            raise ValidationError(INVALID)
        pk = bill_id(change["id"])
        source = None if change["from"] is None else bill_id(change["from"])
        if pk in seen or envelope.pk not in (source, target):
            raise ValidationError(INVALID)
        seen.add(pk)
        if not PaymentSchedule.objects.filter(pk=pk, budget=budget, envelope_id=source).exists():
            raise Http404
        link_payment(budget, pk, target, advance=False)
    if (
        envelope
        and envelope.envelope_type not in LINK_TYPES
        and PaymentSchedule.objects.filter(budget=budget, envelope=envelope).exists()
    ):
        raise ValidationError("Сначала перенесите или отвяжите платежи.")
    return bool(changes)
