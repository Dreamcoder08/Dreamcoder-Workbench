"""ML4W's Rofi paints the selected row, the selected button and the search bar
with @surface over a @background list. Dreamcoder's selected-row convention is
the `selection` token, so the highlight must stand apart from the canvas."""

from __future__ import annotations

import re

import pytest

from dreamcoder_theme._math import contrast
from dreamcoder_theme.palette_tokens import VARIANTS
from dreamcoder_theme.renderers import rofi_matugen_content


def _var(content: str, name: str) -> str:
    match = re.search(rf"^\s*{name}:\s*(#[0-9A-Fa-f]{{6}});", content, re.M)
    assert match, name
    return match.group(1)


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_selected_row_uses_the_selection_token(mode: str) -> None:
    palette = VARIANTS[mode]
    content = rofi_matugen_content(palette)
    surface = _var(content, "surface")
    assert surface.lower() == palette["selection"].lower()
    assert surface.lower() != palette["bg"].lower()
    assert contrast(_var(content, "on-surface"), surface) >= 4.5


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_colors_rasi_has_no_hash_comments(mode: str) -> None:
    # Rasi comments are /* */ or //; a `#` line is a parse error that makes
    # rofi refuse the whole theme.
    content = rofi_matugen_content(VARIANTS[mode])
    assert not [line for line in content.splitlines() if line.lstrip().startswith("#")]
