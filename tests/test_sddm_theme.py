"""The SDDM login screen follows Dreamcoder (scripts/install-sddm-theme.sh)."""

from __future__ import annotations

import configparser
from pathlib import Path

import pytest

from dreamcoder_theme._math import contrast
from dreamcoder_theme.palette_tokens import VARIANTS
from dreamcoder_theme.renderers import sddm_metadata_content, sddm_theme_conf_content
from dreamcoder_theme.sddm_theme import build_theme

MODES = ("dark", "light")
# (text key, background key) pairs the greeter draws text on.
TEXT_PAIRS = (
    ("LoginFieldTextColor", "LoginFieldBackgroundColor"),
    ("PasswordFieldTextColor", "PasswordFieldBackgroundColor"),
    ("PlaceholderTextColor", "LoginFieldBackgroundColor"),
    ("LoginButtonTextColor", "LoginButtonBackgroundColor"),
    ("DropdownTextColor", "DropdownBackgroundColor"),
    ("HighlightTextColor", "HighlightBackgroundColor"),
    ("TimeTextColor", "BackgroundColor"),
    ("DateTextColor", "BackgroundColor"),
    ("HeaderTextColor", "FormBackgroundColor"),
    ("WarningColor", "FormBackgroundColor"),
    ("SessionButtonTextColor", "FormBackgroundColor"),
)


def _general(text: str) -> dict[str, str]:
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str  # keep SDDM's CamelCase keys
    parser.read_string(text)
    return {k: v.strip('"') for k, v in parser["General"].items()}


@pytest.mark.parametrize("mode", MODES)
def test_every_colour_is_a_dreamcoder_token(mode: str) -> None:
    palette = VARIANTS[mode]
    tokens = {v.lower() for v in palette.values() if v.startswith("#")}
    colours = {
        k: v for k, v in _general(sddm_theme_conf_content(palette)).items() if k.endswith("Color")
    }
    assert colours, "no colour keys rendered"
    assert {k for k, v in colours.items() if v.lower() not in tokens} == set()


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(("text", "background"), TEXT_PAIRS)
def test_greeter_text_meets_aa(mode: str, text: str, background: str) -> None:
    conf = _general(sddm_theme_conf_content(VARIANTS[mode]))
    assert contrast(conf[text], conf[background]) >= 4.5, (conf[text], conf[background])


def test_background_is_the_canvas_without_an_image() -> None:
    conf = _general(sddm_theme_conf_content(VARIANTS["dark"]))
    assert conf["Background"] == ""
    assert conf["BackgroundColor"] == VARIANTS["dark"]["bg"]


def test_metadata_points_at_the_generated_config() -> None:
    meta = configparser.ConfigParser(interpolation=None)
    meta.optionxform = str
    meta.read_string(sddm_metadata_content())
    theme = meta["SddmGreeterTheme"]
    assert theme["Name"] == "Dreamcoder"
    assert theme["ConfigFile"] == "theme.conf"
    assert theme["MainScript"] == "Main.qml"
    assert theme["QtVersion"] == "6"


@pytest.mark.parametrize("mode", MODES)
def test_build_theme_writes_config_and_metadata(tmp_path: Path, mode: str) -> None:
    build_theme(mode, tmp_path)
    assert (tmp_path / "theme.conf").read_text() == sddm_theme_conf_content(VARIANTS[mode])
    assert (tmp_path / "metadata.desktop").read_text() == sddm_metadata_content()


def test_build_theme_rejects_unknown_modes(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="dark or light"):
        build_theme("dusk", tmp_path)
