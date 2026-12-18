from fractions import Fraction as F

import pytest

from recipe_scaler import units


@pytest.mark.parametrize("text, expected", [
    ("Tbsp", "tablespoon"),
    ("TBSP", "tablespoon"),
    ("T", "tablespoon"),
    ("t", "teaspoon"),
    ("tsp.", "teaspoon"),
    ("c.", "cup"),
    ("Cups", "cup"),
    ("lbs", "pound"),
    ("fluid_ounce", "fluid ounce"),
    ("cans", "can"),
    ("pkg", "package"),
    ("boxes", "box"),
    ("loaves", "loaf"),
    ("heaping cup", "heaping cup"),
    ("", None),
    (None, None),
])
def test_normalize_unit(text, expected):
    assert units.normalize_unit(text) == expected


@pytest.mark.parametrize("value, unit, expected", [
    (F(1, 3), "cup", F(1, 3)),
    (F(3, 10), "cup", F(1, 3)),
    (F(13, 10), "tablespoon", F(3, 2)),
    (F(7, 32), "teaspoon", F(1, 4)),
    (F(9, 10), "can", F(1)),
    (F(1234, 10), "gram", F(125)),
    (F(47), "gram", F(47)),
    (F(1474, 1000), "kilogram", F(147, 100)),
])
def test_snap(value, unit, expected):
    assert units.snap(value, unit) == expected


@pytest.mark.parametrize("quantity, unit, expected", [
    # Halving and doubling move between spoons and cups.
    (F(1, 8), "cup", [(F(2), "tablespoon")]),
    (F(8), "tablespoon", [(F(1, 2), "cup")]),
    (F(6), "tablespoon", [(F(6), "tablespoon")]),
    (F(3, 8), "cup", [(F(6), "tablespoon")]),
    (F(6), "teaspoon", [(F(2), "tablespoon")]),
    (F(3, 2), "teaspoon", [(F(3, 2), "teaspoon")]),
    # Leftover teaspoons are written separately.
    (F(4), "teaspoon", [(F(1), "tablespoon"), (F(1), "teaspoon")]),
    (F(8), "teaspoon", [(F(2), "tablespoon"), (F(2), "teaspoon")]),
    # More than 8 tablespoons are written with cups.
    (F(9), "tablespoon", [(F(1, 2), "cup"), (F(1), "tablespoon")]),
    (F(10), "tablespoon", [(F(1, 2), "cup"), (F(2), "tablespoon")]),
    (F(30), "tablespoon", [(F(7, 4), "cup"), (F(2), "tablespoon")]),
    (F(12), "tablespoon", [(F(3, 4), "cup")]),
    # Tiny amounts are a pinch.
    (F(1, 16), "teaspoon", [(F(1), "pinch")]),
    (F(3, 2), "cup", [(F(3, 2), "cup")]),
    (F(4), "quart", [(F(4), "quart")]),
    # Weights. Ounces stay ounces ("oz" is often fluid ounces).
    (F(24), "ounce", [(F(24), "ounce")]),
    (F(12), "ounce", [(F(12), "ounce")]),
    (F(1, 2), "pound", [(F(1, 2), "pound")]),
    (F(1500), "gram", [(F(3, 2), "kilogram")]),
    (F(225), "gram", [(F(225), "gram")]),
    # Counts keep their unit.
    (F(3, 2), "can", [(F(3, 2), "can")]),
    (F(3), None, [(F(3), None)]),
])
def test_choose_units(quantity, unit, expected):
    assert units.choose_units(quantity, unit) == expected


def test_curved_tolerance_rounds_further():
    # 1.08 tbsp: exact rounding needs a teaspoon part, loose rounding doesn't.
    value = F(13, 12)
    assert units.choose_units(value, "tablespoon") == [(F(1), "tablespoon"),
                                                       (F(1, 4), "teaspoon")]
    assert units.choose_units(value, "tablespoon", estimate=True) == [(F(1), "tablespoon")]


def test_estimate_rounds_teaspoons_coarser():
    assert units.choose_units(F(114, 100), "teaspoon") == [(F(9, 8), "teaspoon")]
    assert units.choose_units(F(114, 100), "teaspoon", estimate=True) == [(F(5, 4), "teaspoon")]
    assert units.choose_units(F(3, 10), "teaspoon", estimate=True) == [(F(1, 4), "teaspoon")]


def test_snap_down():
    assert units.snap_down(F(9, 16), "cup") == F(1, 2)
    assert units.snap_down(F(7, 4), "cup") == F(7, 4)


def test_never_converts_volume_to_weight():
    parts = units.choose_units(F(32), "ounce")
    assert parts == [(F(32), "ounce")]
    parts = units.choose_units(F(2), "cup")
    assert parts[0][1] == "cup"


@pytest.mark.parametrize("unit, quantity, expected", [
    ("cup", F(1), "cup"),
    ("cup", F(1, 2), "cup"),
    ("cup", F(2), "cups"),
    ("tablespoon", F(3), "tbsp"),
    ("box", F(2), "boxes"),
    ("can", F(3, 2), "cans"),
    (None, F(2), ""),
])
def test_display_unit(unit, quantity, expected):
    assert units.display_unit(unit, quantity) == expected
