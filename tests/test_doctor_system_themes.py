"""The doctor flags one-shot system themes (SDDM, Chrome) that drifted from tokens."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dreamcoder_theme.chrome_theme import argb
from dreamcoder_theme.doctor import _check_chrome_theme, _check_sddm_theme
from dreamcoder_theme.palette import mode_palette
from dreamcoder_theme.renderers import sddm_theme_conf_content


def _sddm(tmp_path: Path, text: str | None) -> Path:
    theme = tmp_path / "dreamcoder"
    if text is not None:
        theme.mkdir()
        (theme / "theme.conf").write_text(text)
    return theme


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_sddm_matching_either_mode_is_ok(tmp_path: Path, mode: str) -> None:
    check = _check_sddm_theme(_sddm(tmp_path, sddm_theme_conf_content(mode_palette(mode))))
    assert (check.status, check.detail) == ("ok", f"current ({mode})")


def test_sddm_drift_warns_with_the_fix(tmp_path: Path) -> None:
    stale = sddm_theme_conf_content(mode_palette("dark")).replace("#000000", "#111111")
    check = _check_sddm_theme(_sddm(tmp_path, stale))
    assert check.status == "warn"
    assert check.repair == "./scripts/install-sddm-theme.sh --mode dark|light"


def test_sddm_not_installed_is_skipped(tmp_path: Path) -> None:
    assert _check_sddm_theme(_sddm(tmp_path, None)).status == "skip"


def _chrome(tmp_path: Path, colours: dict[str, int | None], backed_up: bool = True) -> Path:
    home = tmp_path / "google-chrome"
    home.mkdir()
    (home / "Local State").write_text(
        json.dumps({"profile": {"info_cache": {name: {} for name in colours}}})
    )
    for name, colour in colours.items():
        (home / name).mkdir()
        theme = {} if colour is None else {"user_color2": colour}
        (home / name / "Preferences").write_text(json.dumps({"browser": {"theme": theme}}))
        if backed_up:
            (home / name / "Preferences.dreamcoder-backup").write_text("{}")
    return home


def test_chrome_profiles_on_an_accent_are_ok(tmp_path: Path) -> None:
    dark, light = (argb(mode_palette(m)["accent"]) for m in ("dark", "light"))
    check = _check_chrome_theme(_chrome(tmp_path, {"Default": dark, "Profile 1": light}))
    assert (check.status, check.detail) == ("ok", "2 profile(s) on the Dreamcoder accent")


def test_chrome_drift_names_the_profiles(tmp_path: Path) -> None:
    dark = argb(mode_palette("dark")["accent"])
    check = _check_chrome_theme(_chrome(tmp_path, {"Default": dark, "Profile 2": -24320}))
    assert check.status == "warn"
    assert "Profile 2" in check.detail and "Default" not in check.detail
    assert check.repair == "close Chrome, then ./scripts/install-chrome-theme.sh"


def test_chrome_without_the_installer_is_skipped(tmp_path: Path) -> None:
    check = _check_chrome_theme(_chrome(tmp_path, {"Default": -24320}, backed_up=False))
    assert check.status == "skip"


def test_chrome_absent_is_skipped(tmp_path: Path) -> None:
    assert _check_chrome_theme(tmp_path / "missing").status == "skip"
