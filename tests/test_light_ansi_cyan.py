"""Dreamcoder Light ANSI cyan (slot 6) is a cyan that colour-blind readers can tell apart.

It used to resolve to ``lavender`` (#5b4c99): a violet bluer than ANSI blue,
identical to it for deuteranopes (delta-E 0.8) and off-hue next to the teal
bright cyan (slot 14). ``ansi_cyan`` in tokens.json now owns the slot.
"""

from __future__ import annotations

import colorsys

import pytest

from dreamcoder_theme._math import contrast, cvd_delta_e
from dreamcoder_theme.palette import ansi
from dreamcoder_theme.palette_tokens import VARIANTS

LIGHT = VARIANTS["light"]
SURFACES = ("bg", "bg_soft", "surface0", "surface1", "surface2", "selection")
CHROMATIC = {1: "red", 2: "green", 3: "yellow", 4: "blue", 5: "magenta"}


def _hue(color: str) -> float:
    channels = tuple(int(color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return colorsys.rgb_to_hsv(*channels)[0] * 360


def test_slot_six_comes_from_the_ansi_cyan_token() -> None:
    assert ansi(LIGHT)[6] == LIGHT["ansi_cyan"]


def test_cyan_is_in_the_cyan_hue_family_like_bright_cyan() -> None:
    slots = ansi(LIGHT)
    assert 160 <= _hue(slots[6]) <= 200
    assert abs(_hue(slots[6]) - _hue(slots[14])) <= 15


def test_cyan_keeps_aa_on_every_light_surface() -> None:
    assert min(contrast(LIGHT["ansi_cyan"], LIGHT[s]) for s in SURFACES) >= 4.5


@pytest.mark.parametrize("vision", ["normal", "deutan", "protan"])
@pytest.mark.parametrize("slot", sorted(CHROMATIC))
def test_cyan_stays_distinct_from_the_other_chromatic_slots(slot: int, vision: str) -> None:
    slots = ansi(LIGHT)
    floor = 8.0 if vision == "normal" else 5.5
    assert cvd_delta_e(slots[6], slots[slot], vision) >= floor, CHROMATIC[slot]


def test_dark_keeps_its_cyan_pair() -> None:
    # Dark already had a dedicated cyan; it now comes from the same token.
    slots = ansi(VARIANTS["dark"])
    assert slots[6] == VARIANTS["dark"]["ansi_cyan"] == "#58d3ca"
    assert slots[14] == "#6dd6ce"
