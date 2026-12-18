from fractions import Fraction as F

import pytest

from recipe_scaler import (RECIPE_SCALE_CHEMIST, SUGGESTED, Amount, Ingredient, format_amount, format_ingredient,
                           recipe_notes, scale_ingredient)
from recipe_scaler.formatting import format_number
from recipe_scaler.scale import (CURVED_NOTE, EGG_NOTE, FIXED_NOTE, LEAVENER_NOTE,
                                 SEASONING_NOTE)


def line(name, quantity, unit=None, multiplier=2, **options):
    ingredient = Ingredient(name=name, amounts=[Amount(quantity, unit)])
    return format_ingredient(scale_ingredient(ingredient, multiplier, **options))


@pytest.mark.parametrize("value, expected", [
    (F(3, 2), "1 1/2"),
    (F(1, 4), "1/4"),
    (F(2), "2"),
])
def test_format_number(value, expected):
    assert format_number(value) == expected


def test_format_number_metric_decimals():
    assert format_number(F(3, 2), "kilogram") == "1.5"


@pytest.mark.parametrize("amount, expected", [
    (Amount(F(1, 4), "cup"), "1/4 cup"),
    (Amount(F(2), "cup"), "2 cups"),
    (Amount(F(1), "cup", quantity_max=F(2)), "1 to 2 cups"),
    (Amount(F(1, 4), "teaspoon", quantity_max=F(1, 2)), "1/4 to 1/2 tsp"),
    (Amount(F(3, 2), "kilogram"), "1.5 kg"),
    (Amount(F(3)), "3"),
    (Amount(F(2), "can"), "2 cans"),
    (Amount(F(1), "cup", approximate=True), "about 1 cup"),
    (Amount(None), ""),
])
def test_format_amount(amount, expected):
    assert format_amount(amount) == expected


@pytest.mark.parametrize("name, quantity, unit, multiplier, expected", [
    ("all-purpose flour", F(1), "cup", 2, "2 cups all-purpose flour"),
    ("all-purpose flour", F(3, 4), "cup", F(1, 2), "6 tbsp all-purpose flour"),
    ("sugar", F(1, 4), "cup", F(1, 2), "2 tbsp sugar"),
    ("sugar", F(1, 3), "cup", F(1, 2), "2 tbsp plus 2 tsp sugar"),
    ("lemon juice", F(1), "teaspoon", 3, "1 tbsp lemon juice"),
    ("butter", F(1, 2), "cup", F(3, 2), "3/4 cup butter"),
    ("ground beef", F(1), "pound", F(3, 2), "1 1/2 lb ground beef"),
    ("cheddar cheese", F(8), "ounce", 3, "24 oz cheddar cheese"),
    ("pasta", F(450), "gram", 3, "1.35 kg pasta"),
])
def test_linear_lines(name, quantity, unit, multiplier, expected):
    assert line(name, quantity, unit, multiplier) == expected


def test_linear_seasoning_gets_note():
    ingredient = Ingredient(name="kosher salt", amounts=[Amount(F(1), "teaspoon")])
    scaled = scale_ingredient(ingredient, 2)
    assert format_ingredient(scaled) == "2 tsp kosher salt"
    assert scaled.notes == [SEASONING_NOTE]


def test_no_seasoning_note_when_reducing():
    ingredient = Ingredient(name="kosher salt", amounts=[Amount(F(1), "teaspoon")])
    assert scale_ingredient(ingredient, F(1, 2)).notes == []


def test_suggested_exponent_for_salt():
    ingredient = Ingredient(name="kosher salt", amounts=[Amount(F(1), "teaspoon")])
    scaled = scale_ingredient(ingredient, 2, exponents=SUGGESTED)
    # 2 ** 0.8 = 1.74
    assert abs(float(scaled.factor) - 1.7411) < 0.001
    assert format_ingredient(scaled) == "1 3/4 tsp kosher salt"
    assert scaled.notes == [CURVED_NOTE]


def test_curved_amount_rounds_loosely():
    # 1/2 tsp cayenne x3 with 0.75 = 1.14 tsp: quarters, not 1 1/8.
    cayenne = Ingredient(name="cayenne", amounts=[Amount(F(1, 2), "teaspoon")])
    scaled = scale_ingredient(cayenne, 3, exponents=SUGGESTED)
    assert scaled.curved is True
    assert format_ingredient(scaled) == "1 1/4 tsp cayenne"


def test_curve_skips_counts():
    jalapeno = Ingredient(name="jalapeño", amounts=[Amount(F(1))])
    scaled = scale_ingredient(jalapeno, 2, exponents=SUGGESTED)
    assert scaled.amounts[0].quantity == F(2)
    assert scaled.curved is False
    assert CURVED_NOTE not in scaled.notes
    assert SEASONING_NOTE in scaled.notes


def test_suggested_leaves_fresh_herbs_and_extracts_linear():
    parsley = Ingredient(name="fresh parsley", amounts=[Amount(F(1, 3), "cup")])
    assert format_ingredient(scale_ingredient(parsley, 2, exponents=SUGGESTED)) == \
        "2/3 cup fresh parsley"
    vanilla = Ingredient(name="vanilla extract", amounts=[Amount(F(2), "teaspoon")])
    assert format_ingredient(scale_ingredient(vanilla, 3, exponents=SUGGESTED)) == \
        "2 tbsp vanilla extract"


def test_recipe_scale_chemist_preset_curves_extracts():
    vanilla = Ingredient(name="vanilla extract", amounts=[Amount(F(2), "teaspoon")])
    scaled = scale_ingredient(vanilla, 3, exponents=RECIPE_SCALE_CHEMIST)
    assert scaled.curved is True


def test_suggested_exponent_leaves_flour_linear():
    assert line("flour", F(1), "cup", 2, exponents=SUGGESTED) == "2 cups flour"


def test_curve_when_reducing_can_be_turned_off():
    ingredient = Ingredient(name="salt", amounts=[Amount(F(1), "teaspoon")])
    curved = scale_ingredient(ingredient, F(1, 2), exponents=SUGGESTED)
    straight = scale_ingredient(ingredient, F(1, 2), exponents=SUGGESTED,
                                curve_when_reducing=False)
    assert curved.factor > F(1, 2)
    assert straight.factor == F(1, 2)


def test_leavener_note():
    ingredient = Ingredient(name="baking soda", amounts=[Amount(F(1), "teaspoon")])
    assert LEAVENER_NOTE in scale_ingredient(ingredient, 2).notes


def test_per_item_size_is_not_scaled():
    tomatoes = Ingredient(name="diced tomatoes",
                          amounts=[Amount(F(1), "can"), Amount(F(29, 2), "ounce", per_item=True)])
    scaled = scale_ingredient(tomatoes, F(3, 2))
    assert format_ingredient(scaled) == "1 1/2 cans (14 1/2 oz each) diced tomatoes"


def test_per_item_size_shown_exactly():
    soup = Ingredient(name="cream of chicken soup",
                      amounts=[Amount(F(1), "can"), Amount(F(43, 4), "ounce", per_item=True)])
    assert format_ingredient(scale_ingredient(soup, 2)) == \
        "2 cans (10 3/4 oz each) cream of chicken soup"
    rolls = Ingredient(name="rolls",
                       amounts=[Amount(F(1), "package"), Amount(F(133, 10), "ounce",
                                                                 per_item=True)])
    assert format_ingredient(scale_ingredient(rolls, 2)) == "2 packages (13.3 oz each) rolls"


def test_preparation_in_brackets_has_no_comma():
    garlic = Ingredient(name="garlic", amounts=[Amount(F(2), "clove")],
                        preparation="(minced)")
    assert format_ingredient(scale_ingredient(garlic, 2)) == "4 cloves garlic (minced)"


def test_dual_units_both_scale():
    flour = Ingredient(name="bread flour",
                       amounts=[Amount(F(1), "cup"), Amount(F(120), "gram")])
    assert format_ingredient(scale_ingredient(flour, 2)) == "2 cups (240 g) bread flour"


def test_half_egg_gets_note():
    eggs = Ingredient(name="large eggs", amounts=[Amount(F(3))])
    scaled = scale_ingredient(eggs, F(1, 2))
    assert format_ingredient(scaled) == "1 1/2 large eggs"
    assert EGG_NOTE in scaled.notes


def test_counts_round_to_halves_with_note():
    cans = Ingredient(name="black beans", amounts=[Amount(F(1), "can")])
    scaled = scale_ingredient(cans, F(4, 3))
    assert scaled.amounts[0].quantity == F(3, 2)
    assert scaled.notes == ["Rounded to 1 1/2 from about 1.3."]


def test_count_never_rounds_to_zero():
    garlic = Ingredient(name="garlic", amounts=[Amount(F(1), "clove")])
    assert scale_ingredient(garlic, F(1, 4)).amounts[0].quantity == F(1, 2)


def test_range_scales_both_ends():
    assert line("potatoes", F(4), None, 2) == "8 potatoes"
    potatoes = Ingredient(name="potatoes", amounts=[Amount(F(4), None, quantity_max=F(5))])
    assert format_ingredient(scale_ingredient(potatoes, 2)) == "8 to 10 potatoes"


def test_pan_oil_is_fixed():
    oil = Ingredient(name="oil", amounts=[Amount(F(1), "tablespoon")],
                     purpose="for greasing the pan", text="1 tbsp oil, for greasing the pan")
    scaled = scale_ingredient(oil, 2)
    assert scaled.scaled is False
    assert scaled.notes == [FIXED_NOTE]
    assert format_ingredient(scaled) == "1 tbsp oil, for greasing the pan"


def test_unquantified_line_unchanged():
    salt = Ingredient(name="salt", text="salt to taste")
    scaled = scale_ingredient(salt, 3)
    assert scaled.scaled is False
    assert format_ingredient(scaled) == "salt to taste"


def test_multiplier_one_keeps_original_text():
    flour = Ingredient(name="flour", amounts=[Amount(F(1), "cup")], text="1 C. flour")
    assert format_ingredient(scale_ingredient(flour, 1)) == "1 C. flour"


def test_preparation_and_comment_kept():
    onion = Ingredient(name="onion", amounts=[Amount(F(1))], preparation="diced",
                       comment="(about 1 cup)")
    assert format_ingredient(scale_ingredient(onion, 2)) == "2 onion, diced (about 1 cup)"


def test_float_multiplier():
    assert line("flour", F(1), "cup", 1.5) == "1 1/2 cups flour"


def test_bad_multiplier():
    with pytest.raises(ValueError):
        scale_ingredient(Ingredient(name="flour"), 0)


def test_recipe_notes():
    assert recipe_notes(1) == []
    assert len(recipe_notes(2)) == 1
    assert len(recipe_notes(2, baked=True)) == 2
