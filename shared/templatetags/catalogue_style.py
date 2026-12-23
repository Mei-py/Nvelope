from django import template

from shared.icons import ICONS_BY_ID
from shared.palette import COLORS_BY_ID

register = template.Library()


@register.filter
def icon_path(icon_id: str) -> str:
    return ICONS_BY_ID.get(icon_id, ICONS_BY_ID["finance-wallet"])["path"]


@register.filter
def icon_gradient(color_id: str, theme: str) -> str:
    color = COLORS_BY_ID.get(color_id, COLORS_BY_ID["01"])[theme]
    return f"linear-gradient(150deg,{color['flap']},{color['front']} 58%,{color['shadow']})"
