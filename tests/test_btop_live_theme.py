"""btop loads ~/.config/btop/themes/dreamcoder.theme. It was a symlink flipped
to per-mode copies in ~/.config/btop/themes that nothing regenerated, so btop
kept the retired July palette. The sync now writes it with the active mode."""

from __future__ import annotations

from pathlib import Path

import pytest

from dreamcoder_theme.palette_tokens import VARIANTS
from dreamcoder_theme.renderers import btop_content
from dreamcoder_theme.settings import theme_paths
from dreamcoder_theme.sync import sync_btop_live_theme


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_sync_writes_the_active_palette(tmp_path: Path, mode: str) -> None:
    target = tmp_path / "btop/themes/dreamcoder.theme"
    target.parent.mkdir(parents=True)
    assert sync_btop_live_theme(target, VARIANTS[mode]) is True
    assert target.read_text() == btop_content(VARIANTS[mode])


def test_a_stale_legacy_symlink_is_replaced_not_written_through(tmp_path: Path) -> None:
    themes = tmp_path / "btop/themes"
    themes.mkdir(parents=True)
    stale = themes / "dreamcoder-dark.theme"
    stale.write_text('theme[main_bg]="#100f0d"\n')
    target = themes / "dreamcoder.theme"
    target.symlink_to(stale.name)

    sync_btop_live_theme(target, VARIANTS["dark"])

    assert not target.is_symlink()
    assert target.read_text() == btop_content(VARIANTS["dark"])
    assert stale.read_text() == 'theme[main_bg]="#100f0d"\n'


def test_nothing_is_written_without_btop(tmp_path: Path) -> None:
    target = tmp_path / "btop/themes/dreamcoder.theme"
    assert sync_btop_live_theme(target, VARIANTS["dark"]) is False
    assert not (tmp_path / "btop").exists()


def test_default_path(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("DREAMCODER_BTOP_LIVE_THEME", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert theme_paths().btop_live_theme == tmp_path / "btop/themes/dreamcoder.theme"
