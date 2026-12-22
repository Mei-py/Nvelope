import csv
from pathlib import Path

from django import forms


def _read_groups() -> list[dict]:
    groups = {}
    with Path(__file__).with_suffix(".csv").open(encoding="utf-8", newline="") as source:
        for icon in csv.DictReader(source):
            groups.setdefault(icon.pop("group"), []).append(icon)
    return [{"name": name, "icons": icons} for name, icons in groups.items()]


GROUPS = _read_groups()
ICONS_BY_ID = {icon["id"]: icon for group in GROUPS for icon in group["icons"]}


class IconWidget(forms.Widget):
    template_name = "shared/icon_picker.html"

    class Media:
        js = ("shared/icon_picker.js",)
        css = {"all": ("shared/controls.css", "shared/icon_picker.css")}

    def get_context(self, name: str, value: object, attrs: dict | None) -> dict:
        context = super().get_context(name, value, attrs)
        widget = context["widget"]
        selected = ICONS_BY_ID.get(widget["value"])
        widget.update(groups=GROUPS, selected=selected, value=selected["id"] if selected else None)
        return context


class IconField(forms.ChoiceField):
    widget = IconWidget

    def __init__(self, **kwargs: object) -> None:
        kwargs.setdefault("label", "Иконка")
        choices = [(key, icon["name"]) for key, icon in ICONS_BY_ID.items()]
        super().__init__(choices=choices, **kwargs)
