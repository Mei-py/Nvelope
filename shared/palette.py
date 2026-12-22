import csv
from pathlib import Path

from django import forms


def _read_colors() -> tuple[dict, ...]:
    # File order controls the grid. A saved ID stays stable when swatches move.
    with Path(__file__).with_suffix(".csv").open(encoding="utf-8", newline="") as source:
        colors = []
        for row in csv.DictReader(source):
            color = {"id": row["id"], "name": row["name"]}
            for theme in ("light", "dark"):
                color[theme] = {
                    part: row[f"{theme}_{part}"] for part in ("flap", "front", "shadow")
                }
            colors.append(color)
        return tuple(colors)


COLORS = _read_colors()
COLORS_BY_ID = {color["id"]: color for color in COLORS}


class PaletteWidget(forms.RadioSelect):
    template_name = "shared/palette.html"

    class Media:
        js = ("shared/palette.js",)
        css = {"all": ("shared/palette.css",)}

    def create_option(self, *args: object, **kwargs: object) -> dict:
        option = super().create_option(*args, **kwargs)
        option["color"] = COLORS_BY_ID[option["value"]]
        return option


class PaletteField(forms.ChoiceField):
    widget = PaletteWidget

    def __init__(self, **kwargs: object) -> None:
        kwargs.setdefault("label", "Цвет")
        super().__init__(choices=[(c["id"], c["name"]) for c in COLORS], **kwargs)
