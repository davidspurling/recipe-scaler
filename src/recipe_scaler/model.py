"""Data classes for ingredients before and after scaling."""
from dataclasses import dataclass, field
from fractions import Fraction


def to_fraction(value):
    """Turn an int, float, Fraction or text like "1 1/2" into a Fraction.

    None stays None.
    """
    if value is None:
        return None
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, float):
        return Fraction(str(value))
    text = str(value).strip()
    parts = text.split()
    if len(parts) == 2:
        return Fraction(parts[0]) + Fraction(parts[1])
    return Fraction(text)


@dataclass
class Amount:
    """One quantity with its unit, e.g. 1 1/2 cup or 1-2 tsp.

    unit: a name from units.UNIT_SIZES ("cup", "gram"), a count word
        ("can", "clove"), or None for a plain count ("3 eggs").
    quantity_max: the top of a range, or None.
    per_item: the size of each item, e.g. the 4 oz in "1 (4 oz) jar".
        It is never scaled.
    approximate: the recipe said "about".
    """
    quantity: Fraction | None
    unit: str | None = None
    quantity_max: Fraction | None = None
    per_item: bool = False
    approximate: bool = False

    def __post_init__(self):
        self.quantity = to_fraction(self.quantity)
        self.quantity_max = to_fraction(self.quantity_max)


@dataclass
class Ingredient:
    """One ingredient line, already split into parts.

    amounts: the first non-per_item amount is the main one; others are the
        same quantity in other units, e.g. "1 cup (100 g)".
    category: set this to override the keyword classification.
    text: the original line, shown unchanged when it can't be scaled.
    """
    name: str
    amounts: list[Amount] = field(default_factory=list)
    preparation: str | None = None
    comment: str | None = None
    purpose: str | None = None
    category: str | None = None
    text: str | None = None


@dataclass
class ScaledIngredient:
    """The result of scaling one ingredient.

    amounts: the scaled amounts (exact; format.py rounds them for display).
    factor: what the amounts were multiplied by (differs from multiplier
        when a non-linear exponent was used, and is 1 when not scaled).
    scaled: False when nothing could be or should be scaled.
    notes: short advice for the cook.
    curved: True when a non-linear exponent changed a measured amount; the
        result is an estimate, so it is rounded more loosely for display.
    """
    ingredient: Ingredient
    amounts: list[Amount]
    category: str
    multiplier: Fraction
    factor: Fraction
    scaled: bool
    notes: list[str] = field(default_factory=list)
    curved: bool = False
