"""Chrome profiles take the Dreamcoder accent as their colour (install-chrome-theme.sh)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dreamcoder_theme.chrome_theme import (
    argb,
    chrome_profiles,
    restore_profile,
    seed_profile,
    seed_profiles,
)

LAVENDER = -5917444  # 0xFFA5B4FC as Chrome's signed 32-bit SkColor


def _chrome_home(tmp_path: Path, profiles: dict[str, dict]) -> Path:
    home = tmp_path / "google-chrome"
    home.mkdir()
    cache = {name: {} for name in profiles}
    (home / "Local State").write_text(json.dumps({"profile": {"info_cache": cache}}))
    for name, prefs in profiles.items():
        (home / name).mkdir()
        (home / name / "Preferences").write_text(json.dumps(prefs))
    return home


def test_argb_matches_chromes_signed_skcolor() -> None:
    assert argb("#A5B4FC") == LAVENDER
    assert argb("#8b440c") == 0xFF8B440C - (1 << 32)


def test_profiles_come_from_local_state_and_must_exist(tmp_path: Path) -> None:
    home = _chrome_home(tmp_path, {"Default": {}, "Profile 1": {}})
    state = json.loads((home / "Local State").read_text())
    state["profile"]["info_cache"]["Profile 9"] = {}
    (home / "Local State").write_text(json.dumps(state))
    assert chrome_profiles(home) == [home / "Default/Preferences", home / "Profile 1/Preferences"]


def test_no_chrome_means_no_profiles(tmp_path: Path) -> None:
    assert chrome_profiles(tmp_path / "missing") == []


def test_seed_sets_the_colour_and_keeps_everything_else(tmp_path: Path) -> None:
    prefs = {"browser": {"theme": {"color_scheme2": 0, "user_color2": -1564}}, "x": 1}
    home = _chrome_home(tmp_path, {"Default": prefs})
    target = home / "Default/Preferences"
    assert seed_profile(target, LAVENDER) is True
    data = json.loads(target.read_text())
    assert data["browser"]["theme"] == {"color_scheme2": 0, "user_color2": LAVENDER}
    assert data["x"] == 1
    assert json.loads((home / "Default/Preferences.dreamcoder-backup").read_text()) == prefs


def test_seed_is_idempotent_and_backs_up_once(tmp_path: Path) -> None:
    home = _chrome_home(tmp_path, {"Default": {"browser": {"theme": {"user_color2": 7}}}})
    target = home / "Default/Preferences"
    seed_profile(target, LAVENDER)
    assert seed_profile(target, LAVENDER) is False
    seed_profile(target, argb("#8b440c"))
    backup = json.loads((home / "Default/Preferences.dreamcoder-backup").read_text())
    assert backup["browser"]["theme"]["user_color2"] == 7


def test_restore_puts_the_backup_back(tmp_path: Path) -> None:
    original = {"browser": {"theme": {"user_color2": 7}}}
    home = _chrome_home(tmp_path, {"Default": original})
    target = home / "Default/Preferences"
    seed_profile(target, LAVENDER)
    assert restore_profile(target) is True
    assert json.loads(target.read_text()) == original
    assert not (home / "Default/Preferences.dreamcoder-backup").exists()
    assert restore_profile(target) is False


@pytest.mark.parametrize(("mode", "colour"), [("dark", LAVENDER), ("light", argb("#8b440c"))])
def test_seed_profiles_uses_the_mode_accent(tmp_path: Path, mode: str, colour: int) -> None:
    home = _chrome_home(tmp_path, {"Default": {}, "Profile 1": {}})
    assert seed_profiles(mode, home) == 2
    for name in ("Default", "Profile 1"):
        theme = json.loads((home / name / "Preferences").read_text())["browser"]["theme"]
        assert theme["user_color2"] == colour


def test_seed_profiles_rejects_unknown_modes(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="dark or light"):
        seed_profiles("dusk", tmp_path)
