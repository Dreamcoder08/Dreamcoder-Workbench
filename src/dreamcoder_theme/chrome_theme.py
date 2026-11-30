"""Seed every Google Chrome profile with the Dreamcoder accent.

Chrome's "Customize Chrome" colour (``browser.theme.user_color2`` in each
profile's Preferences) seeds a Material You palette that still follows the
system light/dark mode. The BrowserThemeColor policy does not: measured on
Chrome 158 it painted the frame with the seed itself and stayed light while the
system was Dark, so it is not used.

Chrome rewrites Preferences on exit, so scripts/install-chrome-theme.sh only
runs this while Chrome is closed.

Usage: python -m dreamcoder_theme.chrome_theme {dark|light|--uninstall} CHROME_HOME
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

from .palette import mode_palette

BACKUP_SUFFIX = ".dreamcoder-backup"


def argb(hex_colour: str) -> int:
    """Opaque ``#RRGGBB`` as Chrome stores an SkColor: a signed 32-bit ARGB int."""
    value = 0xFF000000 | int(hex_colour.lstrip("#"), 16)
    return value - (1 << 32)


def chrome_profiles(chrome_home: Path) -> list[Path]:
    """Preferences files of the profiles listed in Local State that exist on disk."""
    try:
        state = json.loads((chrome_home / "Local State").read_text())
    except (OSError, json.JSONDecodeError):
        return []
    names = state.get("profile", {}).get("info_cache", {})
    return [p for p in (chrome_home / name / "Preferences" for name in names) if p.is_file()]


def _write_json(path: Path, data: dict[str, Any]) -> None:
    tmp = path.with_name(path.name + ".dreamcoder-tmp")
    tmp.write_text(json.dumps(data, separators=(",", ":")))
    os.replace(tmp, path)


def seed_profile(prefs: Path, colour: int) -> bool:
    """Set the profile colour, backing up the original Preferences once."""
    text = prefs.read_text()
    data = json.loads(text)
    theme = data.setdefault("browser", {}).setdefault("theme", {})
    if theme.get("user_color2") == colour:
        return False
    backup = prefs.with_name(prefs.name + BACKUP_SUFFIX)
    if not backup.exists():
        backup.write_text(text)
    theme["user_color2"] = colour
    _write_json(prefs, data)
    return True


def restore_profile(prefs: Path) -> bool:
    """Put back the Preferences saved by the first seed_profile."""
    backup = prefs.with_name(prefs.name + BACKUP_SUFFIX)
    if not backup.exists():
        return False
    os.replace(backup, prefs)
    return True


def seed_profiles(mode: str, chrome_home: Path) -> int:
    """Seed every profile with the ``mode`` accent; returns how many were found."""
    colour = argb(mode_palette(mode)["accent"])
    profiles = chrome_profiles(chrome_home)
    for prefs in profiles:
        seed_profile(prefs, colour)
    return len(profiles)


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    action, chrome_home = argv[1], Path(argv[2])
    if action == "--uninstall":
        restored = sum(restore_profile(p) for p in chrome_profiles(chrome_home))
        print(f"✓ restored {restored} Chrome profile(s)")
        return 0
    try:
        count = seed_profiles(action, chrome_home)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    print(f"✓ Dreamcoder {action} accent set on {count} Chrome profile(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
