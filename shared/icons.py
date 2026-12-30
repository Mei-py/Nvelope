import json
from pathlib import Path

from django import forms
from django.templatetags.static import static


def _read_groups() -> list[dict]:
    with Path(__file__).with_suffix(".json").open(encoding="utf-8") as source:
        return json.load(source)


GROUPS = _read_groups()
ICONS_BY_ID = {icon["id"]: icon for group in GROUPS for icon in group["icons"]}


class IconWidget(forms.Widget):
    template_name = "shared/icon_picker.html"

    class Media:
        js = ("shared/icon_picker.js",)
        css = {"all": ("shared/controls.css", static("shared/icon_picker.css") + "?v=ui-030-3")}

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
