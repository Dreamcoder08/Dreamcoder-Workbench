"""custom.lua loads ~/.config/hypr/dreamcoder-colors.lua last, so it decides the
window colours. It used to be a symlink flipped to per-mode copies that nothing
regenerated (the Light copy kept a retired palette); the sync now writes it
with the active mode, replacing any legacy symlink."""

from __future__ import annotations

from pathlib import Path

import pytest

from dreamcoder_theme.palette_tokens import VARIANTS
from dreamcoder_theme.renderers import hypr_colors_lua_content
from dreamcoder_theme.settings import theme_paths
from dreamcoder_theme.sync import sync_hypr_dreamcoder_colors


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_sync_writes_the_active_palette(tmp_path: Path, mode: str) -> None:
    target = tmp_path / "hypr/dreamcoder-colors.lua"
    target.parent.mkdir()
    assert sync_hypr_dreamcoder_colors(target, VARIANTS[mode]) is True
    assert target.read_text() == hypr_colors_lua_content(VARIANTS[mode])


def test_a_stale_legacy_symlink_is_replaced_not_written_through(tmp_path: Path) -> None:
    hypr = tmp_path / "hypr"
    hypr.mkdir()
    stale = hypr / "hypr-colors-light.lua"
    stale.write_text('background = "rgba(f3eadcff)"\n')
    target = hypr / "dreamcoder-colors.lua"
    target.symlink_to(stale.name)

    sync_hypr_dreamcoder_colors(target, VARIANTS["light"])

    assert not target.is_symlink()
    assert target.read_text() == hypr_colors_lua_content(VARIANTS["light"])
    assert stale.read_text() == 'background = "rgba(f3eadcff)"\n'


def test_nothing_is_written_without_a_hypr_config(tmp_path: Path) -> None:
    target = tmp_path / "hypr/dreamcoder-colors.lua"
    assert sync_hypr_dreamcoder_colors(target, VARIANTS["dark"]) is False
    assert not target.parent.exists()


def test_default_path(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("DREAMCODER_HYPR_DC_COLORS", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert theme_paths().hypr_dreamcoder_colors == tmp_path / "hypr/dreamcoder-colors.lua"
