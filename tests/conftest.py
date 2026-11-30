import sys
from pathlib import Path

import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


@pytest.fixture(autouse=True)
def _no_real_app_theme_targets(monkeypatch: pytest.MonkeyPatch) -> None:
    """Zen profiles and Obsidian vaults are found from the real HOME and
    XDG config; an empty override keeps every test away from them."""
    monkeypatch.setenv("DREAMCODER_ZEN_PROFILES", "")
    monkeypatch.setenv("DREAMCODER_OBSIDIAN_VAULTS", "")
