"""Adapter for ingredient-parser-nlp (install with recipe-scaler[nlp]).

    from recipe_scaler.adapters.ingredient_parser_nlp import parse
    ingredient = parse("1 (14.5 oz) can diced tomatoes")

Fixes one known parser mistake: "1-10 oz pkg" is one 10 oz package, not a
range of 1 to 10 oz.
"""
import re
from fractions import Fraction

from recipe_scaler import units
from recipe_scaler.model import Amount, Ingredient

CONTAINER_WORDS = r"(pkgs?|packages?|cans?|jars?|box(?:es)?|bags?|bottles?|containers?)"
COUNT_SIZE_PATTERN = re.compile(
    r"^\s*(\d+)\s*-\s*(\d+(?:\.\d+)?)\s*(oz|ounces?|lbs?|pounds?|g|grams?)\.?\s+"
    + CONTAINER_WORDS + r"\b",
    re.IGNORECASE)
LEADING_CONTAINER = re.compile(r"^" + CONTAINER_WORDS + r"\.?\s+", re.IGNORECASE)


def parse(text, **options):
    """Parse one ingredient line with ingredient-parser-nlp."""
    from ingredient_parser import parse_ingredient

    return from_parsed(parse_ingredient(text, **options))


def to_quantity(value):
    """A parser quantity as a Fraction, or None if it isn't a number."""
    if value is None:
        return None
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, float):
        return Fraction(str(value))
    try:
        return Fraction(str(value))
    except (ValueError, ZeroDivisionError):
        return None


def convert_single(parsed_amount):
    quantity = to_quantity(parsed_amount.quantity)
    if quantity is None:
        return None
    quantity_max = to_quantity(parsed_amount.quantity_max)
    if quantity_max == quantity:
        quantity_max = None
    unit = units.normalize_unit(str(parsed_amount.unit))
    return Amount(
        quantity,
        unit,
        quantity_max,
        per_item=bool(getattr(parsed_amount, "SINGULAR", False)),
        approximate=bool(getattr(parsed_amount, "APPROXIMATE", False)),
    )


def combine_composite(parts):
    """Add up "1 tbsp plus 1 tsp" into one amount in the smaller unit."""
    amounts = []
    for part in parts:
        amount = convert_single(part)
        if amount is not None:
            amounts.append(amount)
    if not amounts:
        return None

    first = amounts[0]
    if not units.is_measurable(first.unit):
        return first
    for amount in amounts:
        if not units.is_measurable(amount.unit):
            return first
        if units.family(amount.unit) != units.family(first.unit):
            return first

    smallest = first.unit
    for amount in amounts:
        if units.size(amount.unit) < units.size(smallest):
            smallest = amount.unit
    total = Fraction(0)
    for amount in amounts:
        total = total + units.convert(amount.quantity, amount.unit, smallest)
    return Amount(total, smallest)


def convert_amount(parsed_amount):
    """One parser amount as an Amount, or None."""
    if hasattr(parsed_amount, "amounts"):
        # CompositeIngredientAmount, e.g. "1 tablespoon plus 1 teaspoon".
        return combine_composite(parsed_amount.amounts)
    return convert_single(parsed_amount)


def count_size_amounts(text):
    """For "1-10 oz pkg ...", return [1 package, 10 oz each]; otherwise None."""
    match = COUNT_SIZE_PATTERN.match(text)
    if match is None:
        return None
    count = Amount(Fraction(match.group(1)), units.normalize_unit(match.group(4)))
    item_size = Amount(Fraction(match.group(2)), units.normalize_unit(match.group(3)),
                       per_item=True)
    return [count, item_size]


def text_or_none(parsed_text):
    if parsed_text is None:
        return None
    text = parsed_text.text.strip()
    if text == "":
        return None
    return text


def from_parsed(parsed):
    """Turn an ingredient_parser ParsedIngredient into an Ingredient."""
    text = parsed.sentence

    names = []
    for part in parsed.name:
        names.append(part.text)
    name = " or ".join(names)
    if parsed.size is not None:
        name = parsed.size.text + " " + name
    name = name.strip()

    amounts = count_size_amounts(text)
    if amounts is not None:
        # The parser leaves the container word in the name ("pkg marshmallows").
        name = LEADING_CONTAINER.sub("", name)
    else:
        amounts = []
        for parsed_amount in parsed.amount:
            amount = convert_amount(parsed_amount)
            if amount is not None:
                amounts.append(amount)

    return Ingredient(
        name=name,
        amounts=amounts,
        preparation=text_or_none(parsed.preparation),
        comment=text_or_none(parsed.comment),
        purpose=text_or_none(parsed.purpose),
        text=text,
    )
