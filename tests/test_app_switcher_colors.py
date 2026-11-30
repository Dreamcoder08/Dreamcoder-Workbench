"""hypr-app-switcher (ALT+Tab) follows Dreamcoder Dark and Light."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests/fixtures/ml4w/AppSwitcher-8aca395.qml"
_spec = importlib.util.spec_from_file_location(
    "patch_app_switcher", ROOT / "scripts/patch-app-switcher-colors.py"
)
assert _spec and _spec.loader
patcher = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(patcher)

# The 40% black scrim over the desktop is mode-neutral and stays.
SCRIM = 'color: "#000000"'


def test_every_hardcoded_panel_and_text_colour_is_routed_through_the_mode() -> None:
    patched = patcher.patch(FIXTURE.read_text())
    assert patched is not None
    body = patched.split(patcher.MARKER, 1)[1].split("Process {", 1)[1]
    assert "Qt.rgba(1.0, 1.0, 1.0" not in patched
    assert re.findall(r'"#[0-9a-fA-F]{6}"', body.replace(SCRIM, "")) == []
    assert patched.count("dcThemeReader.running = true;") == 1
    assert "/.config/ml4w/colors/colors.json" in patched


def test_patching_twice_is_a_no_op(tmp_path: Path) -> None:
    target = tmp_path / "AppSwitcher.qml"
    target.write_text(FIXTURE.read_text())
    patcher.main(["x", str(target)])
    first = target.read_text()
    patcher.main(["x", str(target)])
    assert target.read_text() == first


def test_an_unknown_layout_is_left_untouched(tmp_path: Path, capsys) -> None:
    target = tmp_path / "AppSwitcher.qml"
    target.write_text(FIXTURE.read_text().replace('"#f5ece8"', '"#eeeeee"'))
    before = target.read_text()
    assert patcher.main(["x", str(target)]) == 0
    assert target.read_text() == before
    assert "not recognised" in capsys.readouterr().err


def test_a_missing_switcher_is_skipped(tmp_path: Path) -> None:
    assert patcher.main(["x", str(tmp_path / "absent.qml")]) == 0
