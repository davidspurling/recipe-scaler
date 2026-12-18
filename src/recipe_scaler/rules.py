"""Exponent presets for non-linear scaling.

    new amount = old amount * multiplier ** exponent

An exponent below 1 makes an ingredient grow more slowly than the rest of
the recipe (and shrink more slowly when the recipe is cut). Categories not
listed use 1 (linear). Pass a preset, or your own dict, as `exponents` to
scale_ingredient. With no exponents everything scales linearly.

There is no published standard for these numbers: they are starting
points (see "Categories and exponents" in the README).
"""
from fractions import Fraction

from recipe_scaler.classify import CHILI, DRIED_SPICE, EXTRACT, FRESH_HERB, LEAVENER, SALT

# Exponents only change measured amounts (spoons, weights). Counts such as
# jalapeños or sprigs always scale linearly.

# Our starting values, tuned on the family-recipes corpus (2026-12-17).
# Linear (left out): leaveners (a pan of the same depth needs the same
# ratio; they get a ratio note instead), fresh herbs (often a cup or more,
# used as an ingredient) and extracts (0.90 only made amounts fussier).
SUGGESTED = {
    SALT: 0.80,
    DRIED_SPICE: 0.80,
    CHILI: 0.75,
}

# The class exponents from recipe-scale-chemist (MIT, Denis Voronin, 2026),
# for the categories this package has. Its fat (0.95) and alcohol (0.90)
# classes have no category here.
RECIPE_SCALE_CHEMIST = {
    SALT: 0.80,
    DRIED_SPICE: 0.80,
    CHILI: 0.75,
    FRESH_HERB: 0.85,
    EXTRACT: 0.90,
    LEAVENER: 0.90,
}


def effective_factor(multiplier, exponent):
    """multiplier ** exponent as a Fraction (exact when exponent is 1)."""
    if exponent == 1:
        return multiplier
    value = float(multiplier) ** exponent
    return Fraction(value).limit_denominator(10000)
