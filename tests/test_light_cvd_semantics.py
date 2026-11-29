"""Dreamcoder Light semantics stay distinguishable under colour-vision deficiency.

The Lúcuma accent, ``accent_2`` and ``warning`` are all warm browns. ``error``
must not collapse into them (or into ``success``) for deuteranopes and
protanopes, who are about 8% of men. Distances are OKLab delta-E x 100 after the
Machado et al. (2009) severity-1.0 simulation; below ~5 two colours read as one.
"""

from __future__ import annotations

import pytest

from dreamcoder_theme._math import contrast, cvd_delta_e
from dreamcoder_theme.palette_tokens import VARIANTS

LIGHT = VARIANTS["light"]
SURFACES = ("bg", "bg_soft", "surface0", "surface1", "surface2", "selection")
MIN_DELTA_E = 7.0


@pytest.mark.parametrize("vision", ["normal", "deutan", "protan"])
@pytest.mark.parametrize("other", ["accent", "accent_2", "warning", "success", "text"])
def test_error_stays_distinct(other: str, vision: str) -> None:
    assert cvd_delta_e(LIGHT["error"], LIGHT[other], vision) >= MIN_DELTA_E


def test_error_keeps_aa_on_every_light_surface() -> None:
    assert min(contrast(LIGHT["error"], LIGHT[s]) for s in SURFACES) >= 4.5


def test_the_previous_error_would_have_failed() -> None:
    # #a12623 read as the accent for deuteranopes (ΔE 1.2): the rule must catch it.
    assert cvd_delta_e("#a12623", LIGHT["accent"], "deutan") < MIN_DELTA_E
