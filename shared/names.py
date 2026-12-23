from django.core.exceptions import ValidationError
from django.db.models import Expression
from django.db.models.functions import Lower

# PostgreSQL's space class can omit non-breaking spaces and control separators.
_WORD = r"[^\s\u001c-\u001f\u0085\u00a0\u2007\u202f]+"
CANONICAL_NAME = rf"^{_WORD}( {_WORD})*$"


def normalize_name(value: str) -> str:
    if not isinstance(value, str) or any(
        c in value for c in "\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029"
    ):
        raise ValidationError("Введите название в одну строку.")
    name = " ".join(value.split())
    if not name:
        raise ValidationError("Введите название.")
    return name


def normalized_name(expression: str | Expression) -> Lower:
    """Compare canonical display names using the database's Cyrillic case rules."""
    return Lower(expression)
