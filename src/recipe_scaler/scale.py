"""Scale ingredients by a multiplier."""
import re
from fractions import Fraction

from recipe_scaler import units
from recipe_scaler.classify import FIXED, LEAVENER, SEASONINGS, classify
from recipe_scaler.formatting import format_number
from recipe_scaler.model import Amount, ScaledIngredient, to_fraction
from recipe_scaler.rules import effective_factor

SEASONING_NOTE = "Seasonings may not need the full amount: add gradually and taste."
CURVED_NOTE = "Scaled less than the rest of the recipe: taste and adjust."
LEAVENER_NOTE = ("Check the leavener: about 1 tsp baking powder or 1/4 tsp baking soda "
                 "per cup of flour is the usual maximum.")
FIXED_NOTE = "Kept the same: an amount for the pan doesn't change with the batch size."
EGG_NOTE = "For half an egg, beat 1 egg and use about half (1 1/2 tbsp)."
TIME_NOTE = "Cooking times may change: check for doneness rather than going by the clock."
PAN_NOTE = ("Use a pan sized for the new amount, or several pans of the original size, "
            "and keep the oven temperature the same.")

# A count rounded by more than this gets a note saying so.
ROUNDING_NOTE_LIMIT = Fraction(1, 10)


def round_count(value, unit):
    """Round a count (eggs, cans, cloves) to a half, or to a whole pinch or dash."""
    step = Fraction(1, 2)
    if unit in ("pinch", "dash"):
        step = Fraction(1)
    rounded = Fraction(round(value / step)) * step
    if rounded < step:
        rounded = step
    return rounded


def scale_amount(amount, factor, multiplier, notes):
    """Return a scaled copy of one amount; per-item sizes don't change.

    Measured amounts (spoons, weights) use factor, which may be curved.
    Counts (jalapeños, sprigs, jars) always use the plain multiplier: half
    a jalapeño less is not a useful adjustment.
    """
    if amount.per_item or amount.quantity is None:
        return Amount(amount.quantity, amount.unit, amount.quantity_max, amount.per_item,
                      amount.approximate)

    if not units.is_measurable(amount.unit):
        factor = multiplier

    quantity = amount.quantity * factor
    quantity_max = None
    if amount.quantity_max is not None:
        quantity_max = amount.quantity_max * factor

    if not units.is_measurable(amount.unit):
        exact = quantity
        quantity = round_count(quantity, amount.unit)
        if quantity_max is not None:
            quantity_max = round_count(quantity_max, amount.unit)
        if abs(quantity - exact) > ROUNDING_NOTE_LIMIT * exact:
            notes.append(f"Rounded to {format_number(quantity)} from about {float(exact):.1f}.")

    return Amount(quantity, amount.unit, quantity_max, amount.per_item, amount.approximate)


def is_egg(name):
    return re.search(r"\beggs?\b", name.lower()) is not None


def has_half(amounts):
    for amount in amounts:
        if amount.quantity is not None and not amount.per_item:
            if amount.quantity.denominator == 2:
                return True
    return False


def scale_ingredient(ingredient, multiplier, exponents=None, curve_when_reducing=True,
                     extra_keywords=None):
    """Scale one ingredient.

    multiplier: desired servings / original servings (int, float, Fraction).
    exponents: None for linear scaling, or {category: exponent}, e.g.
        rules.SUGGESTED.
    curve_when_reducing: apply exponents when multiplier < 1 too.
    extra_keywords: passed to classify().
    """
    multiplier = to_fraction(multiplier)
    if multiplier <= 0:
        raise ValueError("multiplier must be greater than 0")

    category = classify(ingredient, extra_keywords)
    notes = []

    has_quantity = False
    for amount in ingredient.amounts:
        if amount.quantity is not None:
            has_quantity = True

    if not has_quantity:
        return ScaledIngredient(ingredient, list(ingredient.amounts), category, multiplier,
                                Fraction(1), False, notes)

    if category == FIXED:
        if multiplier != 1:
            notes.append(FIXED_NOTE)
        return ScaledIngredient(ingredient, list(ingredient.amounts), category, multiplier,
                                Fraction(1), False, notes)

    exponent = 1
    if exponents is not None and category in exponents:
        exponent = exponents[category]
    if multiplier < 1 and not curve_when_reducing:
        exponent = 1
    factor = effective_factor(multiplier, exponent)

    amounts = []
    curved = False
    for amount in ingredient.amounts:
        amounts.append(scale_amount(amount, factor, multiplier, notes))
        if factor != multiplier and units.is_measurable(amount.unit) and not amount.per_item:
            curved = True

    if curved:
        notes.append(CURVED_NOTE)
    elif multiplier > 1 and category in SEASONINGS:
        notes.append(SEASONING_NOTE)
    if multiplier > 1 and category == LEAVENER:
        notes.append(LEAVENER_NOTE)
    if is_egg(ingredient.name) and has_half(amounts):
        notes.append(EGG_NOTE)

    return ScaledIngredient(ingredient, amounts, category, multiplier, factor, True, notes,
                            curved)


def scale_recipe(ingredients, multiplier, exponents=None, curve_when_reducing=True,
                 extra_keywords=None):
    """Scale a list of ingredients; returns a list of ScaledIngredient."""
    results = []
    for ingredient in ingredients:
        results.append(scale_ingredient(ingredient, multiplier, exponents,
                                        curve_when_reducing, extra_keywords))
    return results


def recipe_notes(multiplier, baked=False):
    """General notes for the whole recipe at this multiplier."""
    multiplier = to_fraction(multiplier)
    notes = []
    if multiplier == 1:
        return notes
    notes.append(TIME_NOTE)
    if baked:
        notes.append(PAN_NOTE)
    return notes
