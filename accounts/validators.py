import re
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import DecimalValidator

from shared import validators as style_validators


def validate_icon(value: str) -> None:
    # Keep the original callable path referenced by the account migration.
    style_validators.validate_icon(value)


def validate_color(value: str) -> None:
    style_validators.validate_color(value)


def parse_money(value: Decimal | str | int) -> Decimal:
    if isinstance(value, str) and re.fullmatch(
        r"-?(?:[0-9]+|[0-9]{1,3}(?:[ \u00a0\u202f][0-9]{3})+)(?:[.,][0-9]{1,2})?", value
    ):
        value = Decimal("".join(value.split()).replace(",", "."))
    elif type(value) is int:
        value = Decimal(value)
    if not isinstance(value, Decimal) or not value.is_finite() or value.as_tuple().exponent > 0:
        raise ValidationError("Введите сумму в рублях с точностью до копейки.")
    DecimalValidator(12, 2)(value)
    return value
