"""ML4W's swaync themes reference colour names Matugen never defines, and GTK
drops every declaration that uses an undefined name. The shared colors.css
defines them from Dreamcoder tokens."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from dreamcoder_theme.palette_tokens import VARIANTS
from dreamcoder_theme.renderers import waybar_matugen_content

ROOT = Path(__file__).resolve().parent.parent
THEMES = ROOT / "tests/fixtures/ml4w/swaync"


def _used_names() -> set[str]:
    names: set[str] = set()
    for css in THEMES.glob("*/*.css"):
        names |= set(re.findall(r"@([a-z_][a-z_0-9]*)", css.read_text()))
    return names - {"import", "define"}


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_every_name_the_swaync_themes_use_is_defined(mode: str) -> None:
    content = waybar_matugen_content(VARIANTS[mode])
    defined = set(re.findall(r"@define-color ([a-z_0-9]+) ", content))
    assert _used_names() - defined == set()


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_text_alias_is_the_dreamcoder_text_token(mode: str) -> None:
    content = waybar_matugen_content(VARIANTS[mode])
    assert f"@define-color text {VARIANTS[mode]['text']};" in content


OVERRIDES = ROOT / "ml4w_assets/swaync/dreamcoder.css"


def test_overrides_use_only_defined_named_colours() -> None:
    css = re.sub(r"/\*.*?\*/", "", OVERRIDES.read_text(), flags=re.S)
    defined = set(
        re.findall(r"@define-color ([a-z_0-9]+) ", waybar_matugen_content(VARIANTS["dark"]))
    )
    assert set(re.findall(r"@([a-z_][a-z_0-9]*)", css)) <= defined
    # Literal colours are exactly what made the theme ignore the mode.
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|\b(black|white|rgba?)\b", css)
