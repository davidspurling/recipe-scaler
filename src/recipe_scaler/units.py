"""Unit names, sizes, rounding grids and moving between units.

Volume and weight are never converted into each other, and US units are
never converted to metric or back.
"""
import math
from fractions import Fraction

US_VOLUME = "us_volume"
METRIC_VOLUME = "metric_volume"
US_WEIGHT = "us_weight"
METRIC_WEIGHT = "metric_weight"

# Canonical unit -> (family, size in the family's base unit).
# Base units: teaspoon, milliliter, ounce, gram.
UNIT_SIZES = {
    "teaspoon": (US_VOLUME, Fraction(1)),
    "tablespoon": (US_VOLUME, Fraction(3)),
    "fluid ounce": (US_VOLUME, Fraction(6)),
    "cup": (US_VOLUME, Fraction(48)),
    "pint": (US_VOLUME, Fraction(96)),
    "quart": (US_VOLUME, Fraction(192)),
    "gallon": (US_VOLUME, Fraction(768)),
    "milliliter": (METRIC_VOLUME, Fraction(1)),
    "liter": (METRIC_VOLUME, Fraction(1000)),
    "ounce": (US_WEIGHT, Fraction(1)),
    "pound": (US_WEIGHT, Fraction(16)),
    "gram": (METRIC_WEIGHT, Fraction(1)),
    "kilogram": (METRIC_WEIGHT, Fraction(1000)),
}

# Spellings (lowercase, no trailing dot) -> canonical unit.
ALIASES = {
    "tsp": "teaspoon", "tsps": "teaspoon", "teaspoon": "teaspoon", "teaspoons": "teaspoon",
    "tbsp": "tablespoon", "tbsps": "tablespoon", "tbs": "tablespoon", "tbl": "tablespoon",
    "tablespoon": "tablespoon", "tablespoons": "tablespoon",
    "fl oz": "fluid ounce", "fluid ounce": "fluid ounce", "fluid ounces": "fluid ounce",
    "c": "cup", "cup": "cup", "cups": "cup",
    "pt": "pint", "pint": "pint", "pints": "pint",
    "qt": "quart", "quart": "quart", "quarts": "quart",
    "gal": "gallon", "gallon": "gallon", "gallons": "gallon",
    "ml": "milliliter", "milliliter": "milliliter", "milliliters": "milliliter",
    "millilitre": "milliliter", "millilitres": "milliliter",
    "l": "liter", "liter": "liter", "liters": "liter", "litre": "liter", "litres": "liter",
    "oz": "ounce", "ounce": "ounce", "ounces": "ounce",
    "lb": "pound", "lbs": "pound", "pound": "pound", "pounds": "pound",
    "g": "gram", "gram": "gram", "grams": "gram", "gramme": "gram", "grammes": "gram",
    "kg": "kilogram", "kilogram": "kilogram", "kilograms": "kilogram",
    "pkg": "package", "pkgs": "package",
}

# Count words, singular. Plurals are recognised by normalize_unit.
COUNT_UNITS = {
    "can", "jar", "package", "packet", "envelope", "box", "bag", "bottle", "carton",
    "container", "tub", "tube", "sleeve", "stick", "clove", "slice", "piece", "strip",
    "pinch", "dash", "drop", "sprig", "stalk", "rib", "head", "bunch", "loaf", "leaf",
    "block", "bar", "cube", "link", "fillet", "scoop", "handful",
}

IRREGULAR_PLURALS = {
    "loaf": "loaves", "leaf": "leaves", "box": "boxes", "pinch": "pinches",
    "dash": "dashes", "bunch": "bunches",
}

# Short display names; these never take a plural "s".
SHORT_NAMES = {
    "teaspoon": "tsp", "tablespoon": "tbsp", "fluid ounce": "fl oz", "ounce": "oz",
    "pound": "lb", "gram": "g", "kilogram": "kg", "milliliter": "ml", "liter": "l",
}

# Units tried when choosing how to show an amount, largest first.
LADDERS = {
    US_VOLUME: ["cup", "tablespoon", "teaspoon"],
    METRIC_VOLUME: ["liter", "milliliter"],
    US_WEIGHT: ["pound", "ounce"],
    METRIC_WEIGHT: ["kilogram", "gram"],
}

# Fractions a cook would measure, per unit. Counts round to halves.
QUARTERS = [Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(3, 4)]
FRACTION_GRIDS = {
    "cup": [Fraction(0), Fraction(1, 4), Fraction(1, 3), Fraction(1, 2), Fraction(2, 3),
            Fraction(3, 4)],
    "tablespoon": [Fraction(0), Fraction(1, 2)],
    "teaspoon": [Fraction(0), Fraction(1, 8), Fraction(1, 4), Fraction(1, 2), Fraction(3, 4)],
    "fluid ounce": [Fraction(0), Fraction(1, 2)],
    "pint": QUARTERS,
    "quart": QUARTERS,
    "gallon": QUARTERS,
    "ounce": [Fraction(0), Fraction(1, 2)],
    "pound": QUARTERS,
}
COUNT_GRID = [Fraction(0), Fraction(1, 2)]
# Coarser teaspoon grid for estimates (curved seasonings): no eighths.
ESTIMATE_TEASPOON_GRID = QUARTERS

# Metric units round to steps and are shown as decimals.
DECIMAL_STEPS = {
    "gram": Fraction(1),
    "milliliter": Fraction(1),
    "kilogram": Fraction(1, 100),
    "liter": Fraction(1, 100),
}

# A unit is chosen only if rounding changes the amount by at most this much.
DEFAULT_TOLERANCE = Fraction(1, 20)
# Curved (non-linear) amounts are estimates, so they may round further.
CURVED_TOLERANCE = Fraction(3, 20)

# More tablespoons than this are written with cups.
MAX_TABLESPOONS = 8

PINCH_BELOW_TEASPOONS = Fraction(1, 8)


def normalize_unit(text):
    """Return the canonical unit for a spelling, or the cleaned text if unknown.

    "T" is tablespoon and "t" is teaspoon (case matters only for these).
    Empty text gives None.
    """
    if text is None:
        return None
    cleaned = text.strip().rstrip(".").strip()
    if cleaned == "":
        return None
    if cleaned == "T":
        return "tablespoon"
    if cleaned == "t":
        return "teaspoon"
    lower = cleaned.lower().replace("_", " ")
    if lower in ALIASES:
        return ALIASES[lower]
    if lower in COUNT_UNITS:
        return lower
    for singular, plural in IRREGULAR_PLURALS.items():
        if lower == plural:
            return singular
    if lower.endswith("s") and lower[:-1] in COUNT_UNITS:
        return lower[:-1]
    return lower


def is_measurable(unit):
    """True for units with a size (cup, gram...), False for counts."""
    return unit in UNIT_SIZES


def family(unit):
    return UNIT_SIZES[unit][0]


def size(unit):
    return UNIT_SIZES[unit][1]


def convert(quantity, from_unit, to_unit):
    """Convert between two measurable units of the same family."""
    if from_unit == to_unit:
        return quantity
    return quantity * size(from_unit) / size(to_unit)


def display_unit(unit, quantity):
    """How to write a unit after a number: tsp, cups, cans, or ""."""
    if unit is None:
        return ""
    if unit in SHORT_NAMES:
        return SHORT_NAMES[unit]
    if quantity <= 1:
        return unit
    if unit in IRREGULAR_PLURALS:
        return IRREGULAR_PLURALS[unit]
    if unit.endswith("s"):
        return unit
    return unit + "s"


def snap(value, unit, estimate=False):
    """Round a value to the nearest amount a cook would measure in this unit.

    estimate: the value is a rough suggestion (a curved seasoning), so
        teaspoons round to quarters, not eighths (from 1/4 tsp up).
    """
    if unit in DECIMAL_STEPS:
        step = DECIMAL_STEPS[unit]
        if unit in ("gram", "milliliter") and value >= 100:
            step = Fraction(5)
        return Fraction(round(value / step)) * step
    grid = FRACTION_GRIDS.get(unit, COUNT_GRID)
    if estimate and unit == "teaspoon" and value >= Fraction(1, 4):
        grid = ESTIMATE_TEASPOON_GRID
    whole = math.floor(value)
    best = Fraction(whole)
    for part in grid + [Fraction(1)]:
        candidate = whole + part
        if abs(candidate - value) < abs(best - value):
            best = candidate
    return best


def snap_down(value, unit):
    """The largest amount on this unit's grid that is not more than value."""
    grid = FRACTION_GRIDS.get(unit, COUNT_GRID)
    whole = math.floor(value)
    best = Fraction(whole)
    for part in grid:
        candidate = whole + part
        if best < candidate <= value:
            best = candidate
    return best


def candidate_units(unit):
    """Units to try for this unit's family, largest first."""
    # Recipes write "oz" for fluid ounces too ("8 oz cream"), so ounces are
    # never turned into pounds.
    if unit == "ounce":
        return ["ounce"]
    candidates = list(LADDERS[family(unit)])
    if unit not in candidates:
        candidates.append(unit)
    candidates.sort(key=size, reverse=True)
    return candidates


def minimum_value(candidate, original_unit, smallest):
    """Smallest amount worth writing in a candidate unit."""
    if candidate == "cup":
        return Fraction(1, 4)
    if candidate == "tablespoon":
        return Fraction(1)
    if candidate == original_unit or candidate == smallest:
        return Fraction(0)
    return Fraction(1)


def cups_and_tablespoons(teaspoons, tolerance):
    """Split an amount into cups plus tablespoons ("1/2 cup plus 2 tbsp"), or None."""
    cups = snap_down(teaspoons / size("cup"), "cup")
    if cups < Fraction(1, 4):
        return None
    rest = snap((teaspoons - cups * size("cup")) / size("tablespoon"), "tablespoon")
    if rest == 0 or rest >= 4:
        return None
    total = cups * size("cup") + rest * size("tablespoon")
    if abs(total - teaspoons) > tolerance * teaspoons:
        return None
    return [(cups, "cup"), (rest, "tablespoon")]


def tablespoons_and_teaspoons(teaspoons, tolerance, estimate=False):
    """Split an amount into whole tablespoons plus teaspoons, or None."""
    whole = math.floor(teaspoons / 3)
    if whole < 1 or whole >= MAX_TABLESPOONS:
        return None
    rest = snap(teaspoons - whole * 3, "teaspoon", estimate)
    if rest == 0 or rest >= 3:
        return None
    total = whole * 3 + rest
    if abs(total - teaspoons) > tolerance * teaspoons:
        return None
    return [(Fraction(whole), "tablespoon"), (rest, "teaspoon")]


def choose_units(quantity, unit, estimate=False):
    """Pick how to show an amount: a list of (rounded quantity, unit) parts.

    Usually one part ("1/2 cup"); for US volume it may be two
    ("1 tbsp" plus "1 tsp"). Counts and unknown units keep their unit.
    estimate: the amount is a rough suggestion (a curved seasoning), so it
        may round further (CURVED_TOLERANCE and coarser teaspoons).
    """
    tolerance = DEFAULT_TOLERANCE
    if estimate:
        tolerance = CURVED_TOLERANCE
    if not is_measurable(unit):
        snapped = snap(quantity, unit)
        if snapped == 0:
            snapped = quantity.limit_denominator(8)
        return [(snapped, unit)]

    unit_family = family(unit)
    base = quantity * size(unit)
    if unit_family == US_VOLUME and 0 < base < PINCH_BELOW_TEASPOONS:
        return [(Fraction(1), "pinch")]

    candidates = candidate_units(unit)
    smallest = candidates[-1]
    for candidate in candidates:
        # Three teaspoons or more read better as tablespoons (plus teaspoons).
        if candidate == "teaspoon" and base >= 3:
            continue
        value = base / size(candidate)
        if candidate == "tablespoon" and value > MAX_TABLESPOONS:
            continue
        if value < minimum_value(candidate, unit, smallest):
            continue
        snapped = snap(value, candidate, estimate)
        if snapped > 0 and abs(snapped - value) <= tolerance * value:
            return [(snapped, candidate)]

    if unit_family == US_VOLUME:
        parts = cups_and_tablespoons(base, tolerance)
        if parts is not None:
            return parts
        parts = tablespoons_and_teaspoons(base, tolerance, estimate)
        if parts is not None:
            return parts

    # Nothing fits closely: use the largest sensible unit, nearest amount.
    for candidate in candidates:
        value = base / size(candidate)
        if candidate == "tablespoon" and value > MAX_TABLESPOONS:
            continue
        if value < minimum_value(candidate, unit, smallest):
            continue
        snapped = snap(value, candidate, estimate)
        if snapped > 0:
            return [(snapped, candidate)]

    value = base / size(smallest)
    return [(value.limit_denominator(8), smallest)]
