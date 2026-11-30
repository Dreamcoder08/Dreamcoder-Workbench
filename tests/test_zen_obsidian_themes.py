"""Zen and Obsidian follow Dreamcoder Dark and Light from one file each."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dreamcoder_theme.palette_tokens import VARIANTS
from dreamcoder_theme.renderers import obsidian_snippet_content, zen_dreamcoder_content
from dreamcoder_theme.settings import _obsidian_vaults, _zen_profiles
from dreamcoder_theme.sync import sync_obsidian_snippet, sync_zen_theme

DARK, LIGHT = VARIANTS["dark"], VARIANTS["light"]
PREF = 'user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);'


def test_zen_css_pairs_light_and_dark_values() -> None:
    css = zen_dreamcoder_content(DARK, LIGHT)
    assert (
        f"--zen-primary-color: light-dark({LIGHT['accent']}, {DARK['accent']}) !important;" in css
    )
    frame = css.split("#zen-toolbar-background::after {", 1)[1]
    assert f"background: light-dark({LIGHT['bg']}, {DARK['bg']}) !important;" in frame


def test_obsidian_snippet_carries_both_palettes() -> None:
    css = obsidian_snippet_content(DARK, LIGHT)
    assert ".theme-dark" in css and ".theme-light" in css


def _profile(tmp_path: Path, name: str, user_js: str | None = None) -> Path:
    profile = tmp_path / ".zen" / name
    (profile / "chrome").mkdir(parents=True)
    if user_js is not None:
        (profile / "user.js").write_text(user_js)
    return profile


def test_zen_profiles_come_from_profiles_ini_and_skip_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("DREAMCODER_ZEN_PROFILES")
    zen = tmp_path / ".zen"
    _profile(tmp_path, "a.Dev")
    (zen / "profiles.ini").write_text(
        "[Profile0]\r\nName=Dev\r\nIsRelative=1\r\nPath=a.Dev\r\n\r\n"
        "[Profile1]\r\nName=Gone\r\nIsRelative=1\r\nPath=b.Gone\r\n\r\n"
        "[General]\r\nVersion=2\r\n"
    )
    assert _zen_profiles(zen) == (zen / "a.Dev",)


def test_sync_installs_zen_theme_import_and_pref_with_backups(tmp_path: Path) -> None:
    profile = _profile(
        tmp_path, "a.Dev", user_js='user_pref("zen.theme.accent-color", "#0EA5E9");\n'
    )
    (profile / "chrome/userChrome.css").write_text("#nav-bar { opacity: 1; }\n")

    assert sync_zen_theme((profile,), DARK, LIGHT) is True

    assert (profile / "chrome/dreamcoder.css").read_text() == zen_dreamcoder_content(DARK, LIGHT)
    user_chrome = (profile / "chrome/userChrome.css").read_text()
    assert user_chrome.startswith('@import "dreamcoder.css";\n')
    assert "#nav-bar { opacity: 1; }" in user_chrome
    assert PREF in (profile / "user.js").read_text()
    assert (profile / "user.js.dreamcoder-backup").read_text().startswith('user_pref("zen.theme')
    assert (profile / "chrome/userChrome.css.dreamcoder-backup").exists()
    assert sync_zen_theme((profile,), DARK, LIGHT) is False


def test_sync_creates_user_js_and_user_chrome_when_absent(tmp_path: Path) -> None:
    profile = _profile(tmp_path, "c.Research")
    sync_zen_theme((profile,), DARK, LIGHT)
    assert (profile / "user.js").read_text() == PREF + "\n"
    assert (profile / "chrome/userChrome.css").read_text() == '@import "dreamcoder.css";\n'
    assert not (profile / "user.js.dreamcoder-backup").exists()


def test_obsidian_vaults_come_from_obsidian_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("DREAMCODER_OBSIDIAN_VAULTS")
    vault = tmp_path / "Vault"
    (vault / ".obsidian").mkdir(parents=True)
    config = tmp_path / "obsidian.json"
    config.write_text(json.dumps({"vaults": {"x": {"path": str(vault)}, "y": {"path": "/gone"}}}))
    assert _obsidian_vaults(config) == (vault,)


def test_sync_installs_and_enables_the_obsidian_snippet(tmp_path: Path) -> None:
    vault = tmp_path / "Vault"
    (vault / ".obsidian").mkdir(parents=True)
    appearance = vault / ".obsidian/appearance.json"
    appearance.write_text(json.dumps({"theme": "obsidian", "enabledCssSnippets": ["Minecraft"]}))

    assert sync_obsidian_snippet((vault,), DARK, LIGHT) is True

    snippet = vault / ".obsidian/snippets/dreamcoder.css"
    assert snippet.read_text() == obsidian_snippet_content(DARK, LIGHT)
    data = json.loads(appearance.read_text())
    assert data["enabledCssSnippets"] == ["Minecraft", "dreamcoder"]
    assert data["theme"] == "system"
    assert (
        json.loads((vault / ".obsidian/appearance.json.dreamcoder-backup").read_text())["theme"]
        == "obsidian"
    )
    assert sync_obsidian_snippet((vault,), DARK, LIGHT) is False


@pytest.mark.parametrize("target", ["zen", "obsidian"])
def test_nothing_happens_without_targets(target: str) -> None:
    sync = sync_zen_theme if target == "zen" else sync_obsidian_snippet
    assert sync((), DARK, LIGHT) is False
