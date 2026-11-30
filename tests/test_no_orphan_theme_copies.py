"""The sync writes each active mirror at DreamcoderThemes/<name> (gitignored)
and per-mode variants at DreamcoderThemes/dreamcoder/<name>-{dark,light}.*.
A tracked DreamcoderThemes/dreamcoder/<name> with the active mirror's name is
an orphan nobody regenerates; six of them kept the retired July palette."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_no_tracked_copy_shadows_an_active_mirror() -> None:
    ignored = {
        line.strip().removeprefix("/DreamcoderThemes/")
        for line in (ROOT / ".gitignore").read_text().splitlines()
        if line.strip().startswith("/DreamcoderThemes/") and line.count("/") == 2
    }
    tracked = set(
        subprocess.run(
            ["git", "ls-files", "DreamcoderThemes/dreamcoder"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.split()
    )
    orphans = sorted(f"DreamcoderThemes/dreamcoder/{name}" for name in ignored)
    assert [path for path in orphans if path in tracked] == []
