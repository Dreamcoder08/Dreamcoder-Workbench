"""Dreamcoder Dark ANSI magenta (slots 5/13) is not a second blue for colour-blind readers.

Slot 5 used to resolve to ``mauve`` (#D8B4FE), a lilac that deuteranopes saw as
ANSI blue (#7DD3FC, delta-E 0.2): ``ls`` directories and magenta output merged.
``ansi_magenta`` owns slot 5 and Dark derives bright magenta (13) from it, the
same way slot 14 follows ``ansi_cyan``.
"""

from __future__ import annotations

import pytest

from dreamcoder_theme._math import contrast, cvd_delta_e
from dreamcoder_theme.palette import ansi, mix
from dreamcoder_theme.palette_tokens import VARIANTS

DARK = VARIANTS["dark"]
SURFACES = ("bg", "bg_soft", "surface0", "surface1", "surface2", "selection")
VISIONS = ("normal", "deutan", "protan")


def test_slot_five_comes_from_the_ansi_magenta_token() -> None:
    assert ansi(DARK)[5] == DARK["ansi_magenta"]


def test_dark_bright_magenta_follows_the_token() -> None:
    slots = ansi(DARK)
    assert slots[13] == mix(DARK["ansi_magenta"], DARK["text"], 0.15)


@pytest.mark.parametrize("slot", [5, 13])
def test_magenta_keeps_aaa_on_every_dark_surface(slot: int) -> None:
    assert min(contrast(ansi(DARK)[slot], DARK[s]) for s in SURFACES) >= 7.0


@pytest.mark.parametrize("vision", VISIONS)
def test_magenta_is_no_longer_read_as_blue(vision: str) -> None:
    slots = ansi(DARK)
    assert cvd_delta_e(slots[5], slots[4], vision) >= 3.5
    assert cvd_delta_e(slots[13], slots[12], vision) >= 3.0


def test_light_magenta_is_unchanged() -> None:
    assert ansi(VARIANTS["light"])[5] == VARIANTS["light"]["ansi_magenta"] == "#853c70"
