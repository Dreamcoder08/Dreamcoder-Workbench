"""ML4W Quickshell colours (status bar, sidebar, dock, power menu) follow Dreamcoder."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from dreamcoder_theme._math import contrast, mix
from dreamcoder_theme.palette_tokens import VARIANTS
from dreamcoder_theme.renderers import (
    ml4w_color_roles_content,
    ml4w_colors_json_content,
    ml4w_quickshell_opacity_content,
    quickshell_overview_colors_content,
)
from dreamcoder_theme.settings import theme_paths
from dreamcoder_theme.sync import (
    sync_ml4w_color_roles,
    sync_ml4w_colors,
    sync_ml4w_quickshell_opacity,
    sync_quickshell_overview_colors,
)

ROOT = Path(__file__).resolve().parent.parent
# The key set of ML4W's matugen template (templates/colors.json), which every
# Quickshell app parses into its Theme singleton.
ML4W_TEMPLATE_KEYS = frozenset(
    json.loads((ROOT / "tests/fixtures/ml4w/matugen-colors-keys.json").read_text())
)
HEX = re.compile(r"^#[0-9a-f]{6}$")


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_colors_json_has_every_template_key_as_plain_hex(mode: str) -> None:
    colors = json.loads(ml4w_colors_json_content(VARIANTS[mode]))
    assert set(colors) == ML4W_TEMPLATE_KEYS
    assert all(HEX.match(value) for value in colors.values()), colors


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_colors_json_carries_the_dreamcoder_roles(mode: str) -> None:
    palette = VARIANTS[mode]
    colors = json.loads(ml4w_colors_json_content(palette))
    assert colors["background"] == palette["bg"].lower()
    assert colors["primary"] == palette["accent"].lower()
    assert colors["on_surface"] == palette["on_surface"].lower()
    assert colors["error"] == palette["error"].lower()


def test_sync_writes_only_where_the_ml4w_app_is_installed(tmp_path: Path) -> None:
    installed = tmp_path / "ml4w-dock/colors.json"
    installed.parent.mkdir()
    absent = tmp_path / "ml4w-powermenu/colors.json"
    palette = VARIANTS["light"]

    changed = sync_ml4w_colors((installed, absent), palette)

    assert json.loads(installed.read_text())["background"] == palette["bg"].lower()
    assert not absent.parent.exists()
    assert changed == {str(installed): True}
    assert sync_ml4w_colors((installed, absent), palette) == {str(installed): False}


def test_default_paths_cover_every_quickshell_colour_copy(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("DREAMCODER_ML4W_COLORS", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    assert theme_paths().ml4w_colors == (
        tmp_path / "config/ml4w/colors/colors.json",
        tmp_path / "data/ml4w-dotfiles-settings/colors/colors.json",
        tmp_path / "config/ml4w-dock/colors.json",
        tmp_path / "config/ml4w-powermenu/colors.json",
    )


def test_paths_can_be_overridden(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    first, second = tmp_path / "a.json", tmp_path / "b.json"
    monkeypatch.setenv("DREAMCODER_ML4W_COLORS", f"{first}:{second}")
    assert theme_paths().ml4w_colors == (first, second)


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_quickshell_opacity_follows_the_panel_token(mode: str) -> None:
    alpha = float(VARIANTS[mode]["panel_rgba"].rstrip(")").split(",")[-1])
    assert ml4w_quickshell_opacity_content(VARIANTS[mode]) == f"{round(alpha * 100)}\n"


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_panel_opacity_keeps_accent_text_readable_over_any_wallpaper(mode: str) -> None:
    # The bar blends its fill over the wallpaper; a black or white wallpaper is
    # the worst case, so the accent must clear WCAG AA (4.5:1) over both.
    palette = VARIANTS[mode]
    fill = int(ml4w_quickshell_opacity_content(palette)) / 100
    for wallpaper in ("#000000", "#ffffff"):
        assert contrast(palette["accent"], mix(wallpaper, palette["bg"], fill)) >= 4.5


def test_sync_writes_the_opacity_only_where_ml4w_settings_exist(tmp_path: Path) -> None:
    target = tmp_path / "ml4w/settings/quickshell-opacity"
    assert sync_ml4w_quickshell_opacity(target, VARIANTS["light"]) is False
    assert not target.parent.exists()
    target.parent.mkdir(parents=True)
    assert sync_ml4w_quickshell_opacity(target, VARIANTS["light"]) is True
    assert target.read_text() == ml4w_quickshell_opacity_content(VARIANTS["light"])


def test_default_opacity_path(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("DREAMCODER_ML4W_QS_OPACITY", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert theme_paths().ml4w_quickshell_opacity == tmp_path / "ml4w/settings/quickshell-opacity"


# The app switcher (ALT+Tab) reads its accent from single-colour files that
# matugen's primary/secondary/on_surface/on_primary templates write.
ROLE_FILES = {"primary": "accent", "secondary": "accent_2", "onsurface": "on_surface"}


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_color_role_files_carry_the_dreamcoder_roles(mode: str) -> None:
    palette = VARIANTS[mode]
    files = ml4w_color_roles_content(palette)
    assert set(files) == {"primary", "secondary", "onsurface", "onprimary"}
    for name, token in ROLE_FILES.items():
        assert files[name] == palette[token].lower() + "\n"
    assert all(HEX.match(value.rstrip("\n")) for value in files.values())


def test_sync_writes_role_files_only_where_ml4w_colors_exist(tmp_path: Path) -> None:
    target = tmp_path / "ml4w/colors"
    assert sync_ml4w_color_roles(target, VARIANTS["dark"]) is False
    assert not target.exists()
    target.mkdir(parents=True)
    assert sync_ml4w_color_roles(target, VARIANTS["dark"]) is True
    assert (target / "primary").read_text().strip() == VARIANTS["dark"]["accent"].lower()
    assert sync_ml4w_color_roles(target, VARIANTS["dark"]) is False


OVERVIEW_TEMPLATE = (ROOT / "tests/fixtures/ml4w/quickshell-overview-colors.qml.tmpl").read_text()
OVERVIEW_ROLES = dict(
    re.findall(
        r"property color (m3\w+): \"\{\{colors\.(\w+)\.default\.hex\}\}\"", OVERVIEW_TEMPLATE
    )
)


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_overview_colors_fill_every_template_property(mode: str) -> None:
    palette = VARIANTS[mode]
    content = quickshell_overview_colors_content(palette)
    material = json.loads(ml4w_colors_json_content(palette))
    rendered = dict(re.findall(r"property color (m3\w+): \"(#[0-9a-f]{6})\"", content))
    assert OVERVIEW_ROLES, "fixture parse failed"
    assert {key: rendered[key] for key in OVERVIEW_ROLES} == {
        key: material[role] for key, role in OVERVIEW_ROLES.items()
    }
    assert rendered["m3primary"] == palette["accent"].lower()
    assert "{{" not in content


def test_sync_writes_overview_colors_only_where_it_is_installed(tmp_path: Path) -> None:
    target = tmp_path / "quickshell-overview/common/Appearance.colors.qml"
    assert sync_quickshell_overview_colors(target, VARIANTS["light"]) is False
    target.parent.mkdir(parents=True)
    assert sync_quickshell_overview_colors(target, VARIANTS["light"]) is True
    assert target.read_text() == quickshell_overview_colors_content(VARIANTS["light"])


def test_default_role_and_overview_paths(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("DREAMCODER_ML4W_COLOR_ROLES", raising=False)
    monkeypatch.delenv("DREAMCODER_QS_OVERVIEW_COLORS", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    paths = theme_paths()
    assert paths.ml4w_color_roles == tmp_path / "config/ml4w/colors"
    assert paths.quickshell_overview_colors == (
        tmp_path / "data/quickshell-overview/common/Appearance.colors.qml"
    )
