from decimal import Decimal

from django import template

from shared.templatetags.catalogue_style import icon_gradient, icon_path

register = template.Library()


@register.filter
def rub(value: Decimal) -> str:
    amount = f"{value:,.2f}".removesuffix(".00")
    return amount.replace(",", "\u00a0").replace(".", ",") + "\u00a0₽"


@register.filter
def account_icon(icon_id: str) -> str:
    return icon_path(icon_id)


@register.filter
def account_color(color_id: str, theme: str) -> str:
    return icon_gradient(color_id, theme)
