from fractions import Fraction as F

import pytest

from recipe_scaler import Amount, Ingredient, classify
from recipe_scaler.classify import (BULK, CHILI, DRIED_SPICE, EXTRACT, FIXED, FRESH_HERB,
                                    LEAVENER, LIQUID, SALT)


def ingredient(name, unit=None, purpose=None, comment=None):
    return Ingredient(name=name, amounts=[Amount(F(1), unit)], purpose=purpose,
                      comment=comment)


@pytest.mark.parametrize("name, unit, expected", [
    ("all-purpose flour", "cup", BULK),
    ("kosher salt", "teaspoon", SALT),
    ("garlic salt", "teaspoon", SALT),
    ("unsalted butter", "cup", BULK),
    ("salted butter", "cup", BULK),
    ("salt and pepper", None, SALT),
    ("pepper", "teaspoon", DRIED_SPICE),
    ("freshly ground black pepper", "teaspoon", DRIED_SPICE),
    ("green bell pepper", None, BULK),
    ("cayenne pepper", "teaspoon", CHILI),
    ("red pepper flakes", "teaspoon", CHILI),
    ("sweet chili sauce", "tablespoon", BULK),
    ("ground cinnamon", "teaspoon", DRIED_SPICE),
    ("italian seasoning", "teaspoon", DRIED_SPICE),
    ("pumpkin pie spice", "teaspoon", DRIED_SPICE),
    ("cloves", "teaspoon", DRIED_SPICE),
    ("garlic", "clove", BULK),
    ("fresh basil", "cup", FRESH_HERB),
    ("dried oregano", "teaspoon", DRIED_SPICE),
    ("oregano", "teaspoon", DRIED_SPICE),
    ("parsley", "cup", FRESH_HERB),
    ("parsley flakes", "tablespoon", DRIED_SPICE),
    ("cream cheese with chives", "ounce", BULK),
    ("vanilla extract", "teaspoon", EXTRACT),
    ("vanilla", "teaspoon", EXTRACT),
    ("vanilla ice cream", "cup", BULK),
    ("baking powder", "teaspoon", LEAVENER),
    ("active dry yeast", "package", LEAVENER),
    ("nutritional yeast", "tablespoon", BULK),
    ("chicken broth", "cup", LIQUID),
    ("warm water", "cup", LIQUID),
    ("water chestnuts", "can", BULK),
    ("vanilla sugar", "cup", BULK),
    ("vanilla instant pudding", "package", BULK),
    ("vanilla protein powder", "scoop", BULK),
    ("hot pepper jelly", "jar", BULK),
    ("salt pork", "ounce", BULK),
    ("epsom salt", "cup", BULK),
    ("salt-free italian-herb seasoning", "teaspoon", DRIED_SPICE),
    ("cheddar cheese or chives or bacon", None, BULK),
    ("salt or pepper", None, SALT),
])
def test_classify_by_name(name, unit, expected):
    assert classify(ingredient(name, unit)) == expected


def test_oil_for_greasing_is_fixed():
    oil = ingredient("vegetable oil", "tablespoon", purpose="for greasing the pan")
    assert classify(oil) == FIXED


def test_plus_extra_for_dusting_still_scales():
    flour = ingredient("bread flour", "cup", comment="plus extra for dusting")
    assert classify(flour) == BULK


def test_category_override_wins():
    salt = Ingredient(name="salt", amounts=[Amount(F(1), "teaspoon")], category=BULK)
    assert classify(salt) == BULK


def test_extra_keywords_are_checked_first():
    rub = ingredient("grandma's rub", "tablespoon")
    assert classify(rub) == BULK
    assert classify(rub, extra_keywords={DRIED_SPICE: ["rub"]}) == DRIED_SPICE
