"""Turn scaled amounts into text a cook can measure: "1 1/2 cups", "2 tbsp"."""
from recipe_scaler import units


def format_number(value, unit=None):
    """Write a number as a whole number, fraction or mixed number.

    Kilograms and liters are written as decimals ("1.5").
    """
    if unit in ("kilogram", "liter"):
        return f"{float(value):g}"
    if value.denominator == 1:
        return str(value.numerator)
    whole = value.numerator // value.denominator
    rest = value - whole
    fraction = f"{rest.numerator}/{rest.denominator}"
    if whole == 0:
        return fraction
    return f"{whole} {fraction}"


def format_exact(value):
    """Write a number without rounding it to a measuring grid (package sizes)."""
    if value.denominator in (1, 2, 3, 4, 8):
        return format_number(value)
    return f"{float(value):g}"


def join_number_and_unit(number_text, unit, quantity):
    unit_text = units.display_unit(unit, quantity)
    if unit_text == "":
        return number_text
    return number_text + " " + unit_text


def format_range(amount, chosen_unit):
    """Write a range in one unit: "1 to 2 cups"."""
    low = amount.quantity
    high = amount.quantity_max
    if units.is_measurable(amount.unit) and units.is_measurable(chosen_unit):
        low = units.convert(low, amount.unit, chosen_unit)
        high = units.convert(high, amount.unit, chosen_unit)
    else:
        chosen_unit = amount.unit
    low = units.snap(low, chosen_unit)
    high = units.snap(high, chosen_unit)
    if low == 0:
        low = amount.quantity.limit_denominator(8)
    text = format_number(low, chosen_unit) + " to " + format_number(high, chosen_unit)
    return join_number_and_unit(text, chosen_unit, high)


def format_amount(amount, estimate=False):
    """Write one amount, choosing the clearest unit. "" when there's no quantity.

    estimate: the amount is a rough suggestion (curved), so round further.
    """
    if amount.quantity is None:
        return ""

    # A package size is a label ("14.5 oz can"): show it exactly as it is.
    if amount.per_item:
        return join_number_and_unit(format_exact(amount.quantity), amount.unit,
                                    amount.quantity)

    parts = units.choose_units(amount.quantity, amount.unit, estimate)

    if amount.quantity_max is not None and amount.quantity_max != amount.quantity:
        # A range uses one unit: the smallest one chosen for the low end.
        last_unit = parts[-1][1]
        text = format_range(amount, last_unit)
    else:
        pieces = []
        for quantity, unit in parts:
            pieces.append(join_number_and_unit(format_number(quantity, unit), unit, quantity))
        text = " plus ".join(pieces)

    if amount.approximate:
        text = "about " + text
    return text


def format_ingredient(scaled):
    """Write a scaled ingredient as one line.

    Lines that weren't scaled, or were scaled by 1, keep their original
    text when there is one.
    """
    ingredient = scaled.ingredient
    if ingredient.text and (not scaled.scaled or scaled.multiplier == 1):
        return ingredient.text

    main = ""
    in_brackets = []
    for amount in scaled.amounts:
        text = format_amount(amount, scaled.curved)
        if text == "":
            continue
        if amount.per_item:
            in_brackets.append(text + " each")
        elif main == "":
            main = text
        else:
            in_brackets.append(text)

    pieces = []
    if main:
        pieces.append(main)
    if in_brackets:
        pieces.append("(" + ", ".join(in_brackets) + ")")
    if ingredient.name:
        pieces.append(ingredient.name)
    line = " ".join(pieces)

    for extra in (ingredient.preparation, ingredient.purpose, ingredient.comment):
        line = add_extra(line, extra)
    return line


def add_extra(line, extra):
    """Add preparation, purpose or comment text: after a comma, or in brackets."""
    if not extra:
        return line
    extra = extra.strip().lstrip(",").strip()
    if extra == "":
        return line
    if extra.startswith("("):
        return line + " " + extra
    return line + ", " + extra
