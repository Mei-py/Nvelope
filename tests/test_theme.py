import re
from pathlib import Path

import pytest

THEME_CSS = Path(__file__).resolve().parents[1] / "static/shared/theme.css"


def relative_luminance(rgb):
    def linear(channel):
        value = channel / 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = map(linear, bytes.fromhex(rgb))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


@pytest.mark.parametrize("selector", [":root", '[data-theme="dark"]'], ids=["light", "dark"])
def test_theme_contrast(selector):
    css = re.sub(r"/\*.*?\*/", "", THEME_CSS.read_text(encoding="utf-8"), flags=re.S)
    block = re.search(re.escape(selector) + r"\s*(?:,[^{]+)?\{([^}]*)\}", css)
    assert block, f"Missing theme {selector}"
    colors = dict(re.findall(r"--([\w-]+):\s*#([\da-fA-F]{6})\b", block[1]))

    def check(foreground, background, minimum=4.5):
        low, high = sorted(relative_luminance(colors[key]) for key in (foreground, background))
        ratio = (high + 0.05) / (low + 0.05)
        assert ratio >= minimum, f"{foreground} on {background}: {ratio:.3f}:1"

    for surface in ("page", "surface"):
        for label in ("text", "muted", "income", "expense", "warning"):
            check(label, surface)
        check("focus", surface, minimum=3)
    check("nav-text", "nav")
    check("on-primary", "primary")
    check("on-leisure", "leisure")
    check("banner-text", "banner-start")
    check("banner-text", "banner-end")
