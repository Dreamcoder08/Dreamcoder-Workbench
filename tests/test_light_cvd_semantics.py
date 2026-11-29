"""Dreamcoder Light semantics stay distinguishable under colour-vision deficiency.

The Lúcuma accent, ``accent_2`` and ``warning`` are all warm browns. ``error``
must not collapse into them (or into ``success``) for deuteranopes and
protanopes, who are about 8% of men. Distances are OKLab delta-E x 100 after the
Machado et al. (2009) severity-1.0 simulation; below ~5 two colours read as one.
"""

from __future__ import annotations

import math

import pytest

from dreamcoder_theme._math import contrast
from dreamcoder_theme.palette_tokens import VARIANTS

MACHADO = {
    "normal": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "deutan": (
        (0.367322, 0.860646, -0.227968),
        (0.280085, 0.672501, 0.047413),
        (-0.011820, 0.042940, 0.968881),
    ),
    "protan": (
        (0.152286, 1.052583, -0.204868),
        (0.114503, 0.786281, 0.099216),
        (-0.003882, -0.048116, 1.051998),
    ),
}
LIGHT = VARIANTS["light"]
SURFACES = ("bg", "bg_soft", "surface0", "surface1", "surface2", "selection")
MIN_DELTA_E = 7.0


def _linear(channel: int) -> float:
    c = channel / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _oklab(hex_color: str, vision: str) -> tuple[float, float, float]:
    rgb = [_linear(int(hex_color[i : i + 2], 16)) for i in (1, 3, 5)]
    r, g, b = (
        min(1.0, max(0.0, sum(m * c for m, c in zip(row, rgb, strict=True))))
        for row in MACHADO[vision]
    )
    lms = (
        0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
        0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
        0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b,
    )
    l_, m_, s_ = (v ** (1 / 3) for v in lms)
    return (
        0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720770 * s_,
        1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
        0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_,
    )


def delta_e(left: str, right: str, vision: str) -> float:
    return 100 * math.dist(_oklab(left, vision), _oklab(right, vision))


@pytest.mark.parametrize("vision", ["normal", "deutan", "protan"])
@pytest.mark.parametrize("other", ["accent", "accent_2", "warning", "success", "text"])
def test_error_stays_distinct(other: str, vision: str) -> None:
    assert delta_e(LIGHT["error"], LIGHT[other], vision) >= MIN_DELTA_E


def test_error_keeps_aa_on_every_light_surface() -> None:
    assert min(contrast(LIGHT["error"], LIGHT[s]) for s in SURFACES) >= 4.5


def test_the_previous_error_would_have_failed() -> None:
    # #a12623 read as the accent for deuteranopes (ΔE 1.2): the rule must catch it.
    assert delta_e("#a12623", LIGHT["accent"], "deutan") < MIN_DELTA_E
