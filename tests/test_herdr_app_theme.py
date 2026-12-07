"""herdr-app desktop themes are generated from the canonical tokens."""

from __future__ import annotations

import json
from pathlib import Path

from dreamcoder_theme.palette import ansi
from dreamcoder_theme.palette_tokens import VARIANTS
from dreamcoder_theme.renderers_herdr import herdr_app_theme_content

ROOT = Path(__file__).resolve().parent.parent
THEMES = ROOT / "DreamcoderHerdr/.config/herdr-app/themes"


def test_dark_theme_keeps_the_shipped_bytes() -> None:
    shipped = (THEMES / "dreamcoder-dark.json").read_text()
    assert herdr_app_theme_content(VARIANTS["dark"]) == shipped


def test_light_theme_maps_canonical_light_tokens() -> None:
    light = VARIANTS["light"]
    theme = json.loads(herdr_app_theme_content(light))

    assert theme["background"] == light["bg"].upper()
    assert theme["foreground"] == light["text"].upper()
    assert theme["selection"] == light["selection"].upper()
    assert theme["cursor"] == light["accent"].upper()
    assert theme["ansi"] == [color.upper() for color in ansi(light)]
    assert theme["colors"] == {
        "background": light["bg"].upper(),
        "canvas": light["bg"].upper(),
        "chrome": light["bg_soft"].upper(),
        "surface": light["surface0"].upper(),
        "popover": light["surface0"].upper(),
        "raised": light["surface1"].upper(),
        "hover": light["bg_soft"].upper(),
        "selected": light["selection"].upper(),
        "border": light["border_ui"].upper(),
        "input": light["border_ui"].upper(),
        "selection": light["selection"].upper(),
        "foreground": light["text"].upper(),
        "muted": light["subtle"].upper(),
        "dim": light["border_ui"].upper(),
        "accent": light["accent"].upper(),
        "accent_foreground": light["bg"].upper(),
        "solid": light["accent"].upper(),
        "solid_foreground": light["bg"].upper(),
        "blocked": light["error"].upper(),
        "done": light["success"].upper(),
        "working": light["warning"].upper(),
        "idle": light["subtle"].upper(),
        "unknown": light["subtle"].upper(),
    }


def test_shipped_light_theme_matches_the_renderer() -> None:
    shipped = (THEMES / "dreamcoder-light.json").read_text()
    assert shipped == herdr_app_theme_content(VARIANTS["light"])


def test_programs_json_tiles_align_with_dark_palette_tokens() -> None:
    """Custom program tiles in programs.json stay aligned with canonical dark tokens."""
    dark = VARIANTS["dark"]
    programs = json.loads((THEMES.parent / "programs.json").read_text())["programs"]
    expected = {
        "gentle-shell": ("accent", "bg"),
        "yazi": ("info", "bg"),
        "btop": ("success", "bg"),
    }
    for name, (tile_token, fg_token) in expected.items():
        entry = programs[name]
        assert entry["tile"].upper() == dark[tile_token].upper()
        assert entry["color"].upper() == dark[fg_token].upper()
