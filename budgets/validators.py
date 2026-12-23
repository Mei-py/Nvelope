from functools import cache
from zoneinfo import available_timezones

from django.core.exceptions import ValidationError


@cache
def _iana_zones() -> set[str]:
    return available_timezones()


def validate_timezone(value: str) -> None:
    if value not in _iana_zones():
        raise ValidationError("Укажите часовой пояс из базы IANA.", code="invalid_timezone")
