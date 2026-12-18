from fractions import Fraction as F

import pytest

pytest.importorskip("ingredient_parser")

from recipe_scaler import format_ingredient, scale_ingredient  # noqa: E402
from recipe_scaler.adapters.ingredient_parser_nlp import parse  # noqa: E402


def scaled_line(text, multiplier):
    return format_ingredient(scale_ingredient(parse(text), multiplier))


def test_simple_line():
    ingredient = parse("1 1/2 cups all-purpose flour")
    assert ingredient.amounts[0].quantity == F(3, 2)
    assert ingredient.amounts[0].unit == "cup"
    assert ingredient.name == "all-purpose flour"


def test_capital_t_is_tablespoon():
    assert parse("2 T brown sugar").amounts[0].unit == "tablespoon"


def test_package_size_is_per_item():
    ingredient = parse("1 (4 oz) jar diced pimiento, drained")
    assert ingredient.amounts[0].unit == "jar"
    assert ingredient.amounts[1].per_item is True
    assert ingredient.amounts[1].quantity == F(4)


def test_count_size_trap_fixed():
    ingredient = parse("1-10 oz pkg marshmallows")
    assert ingredient.amounts[0].quantity == F(1)
    assert ingredient.amounts[0].unit == "package"
    assert ingredient.amounts[0].quantity_max is None
    assert ingredient.amounts[1].quantity == F(10)
    assert ingredient.amounts[1].per_item is True
    assert ingredient.name == "marshmallows"


def test_composite_added_up():
    ingredient = parse("1 tablespoon plus 1 teaspoon baking powder")
    assert len(ingredient.amounts) == 1
    assert ingredient.amounts[0].quantity == F(4)
    assert ingredient.amounts[0].unit == "teaspoon"


def test_to_taste_not_scaled():
    assert scaled_line("salt to taste", 2) == "salt to taste"


def test_end_to_end_halving():
    assert scaled_line("1/4 cup sugar", F(1, 2)) == "2 tbsp sugar"
