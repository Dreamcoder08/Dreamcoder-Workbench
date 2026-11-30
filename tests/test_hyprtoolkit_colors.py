"""Hyprland's own dialogs (hyprland-guiutils: "app not responding", ...) read
~/.config/hypr/hyprtoolkit.conf. Matugen filled it from the wallpaper; the
sync now writes it from Dreamcoder roles for the active mode."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from dreamcoder_theme.palette_tokens import VARIANTS
from dreamcoder_theme.renderers import hyprtoolkit_content, ml4w_colors_json_content
from dreamcoder_theme.settings import theme_paths
from dreamcoder_theme.sync import sync_hyprtoolkit

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = (ROOT / "tests/fixtures/ml4w/hyprtoolkit-colors.conf.tmpl").read_text()


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_every_template_key_carries_its_material_role(mode: str) -> None:
    material = json.loads(ml4w_colors_json_content(VARIANTS[mode]))
    content = hyprtoolkit_content(VARIANTS[mode])
    expected = {
        key: "0xff" + material[role].lstrip("#")
        for key, role in re.findall(r"^(\w+) = 0xff\{\{colors\.(\w+)\.default", TEMPLATE, re.M)
    }
    rendered = dict(re.findall(r"^(\w+) = (0xff[0-9a-f]{6})$", content, re.M))
    assert expected and rendered == expected
    assert "rounding_large = 12" in content


def test_sync_writes_only_where_hypr_config_exists(tmp_path: Path) -> None:
    target = tmp_path / "hypr/hyprtoolkit.conf"
    assert sync_hyprtoolkit(target, VARIANTS["dark"]) is False
    target.parent.mkdir()
    assert sync_hyprtoolkit(target, VARIANTS["dark"]) is True
    assert target.read_text() == hyprtoolkit_content(VARIANTS["dark"])


def test_default_path(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("DREAMCODER_HYPRTOOLKIT", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert theme_paths().hyprtoolkit == tmp_path / "hypr/hyprtoolkit.conf"
