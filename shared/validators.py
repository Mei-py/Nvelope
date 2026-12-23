from django.core.exceptions import ValidationError

from .icons import ICONS_BY_ID
from .palette import COLORS_BY_ID


def validate_icon(value: str) -> None:
    if value not in ICONS_BY_ID:
        raise ValidationError("Выберите значок из каталога.")


def validate_color(value: str) -> None:
    if value not in COLORS_BY_ID:
        raise ValidationError("Выберите цвет из палитры.")
