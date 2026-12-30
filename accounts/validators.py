from shared import validators as style_validators
from shared.money import parse_money as parse_money


def validate_icon(value: str) -> None:
    # Keep the original callable path referenced by the account migration.
    style_validators.validate_icon(value)


def validate_color(value: str) -> None:
    style_validators.validate_color(value)
