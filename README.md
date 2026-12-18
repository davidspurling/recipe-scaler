# recipe-scaler

[![Tests](https://github.com/davidspurling/recipe-scaler/actions/workflows/tests.yml/badge.svg)](https://github.com/davidspurling/recipe-scaler/actions/workflows/tests.yml)

Scale recipe ingredients by a multiplier and show the result the way a cook
would write it: `1/4 cup` halved becomes `2 tbsp`, `1 tsp` times four
becomes `1 tbsp plus 1 tsp`, and `1 (14.5 oz) can` times 1.5 becomes
`1 1/2 cans (14.5 oz each)`.

**Built with:** Python 3.10+ (standard library only), an optional adapter
for [ingredient-parser-nlp](https://pypi.org/project/ingredient-parser-nlp/),
pytest, ruff and GitHub Actions.

**In use:** written for
[family-recipes](https://github.com/davidspurling/family-recipes), a Flask
site for a family's recipe collection, whose recipe pages use it for their
½× to 3× scale buttons. The rules were tuned on that site's real recipes
(about 3,800 ingredient lines).

## Why this exists

Scaling a recipe looks like simple multiplication, but the result is often
something nobody can measure: half of `1/4 cup` is `1/8 cup`, and triple a
`14.5 oz` can is `43.5 oz`. Some ingredients shouldn't be multiplied at all:
the oil for greasing the pan stays the same, and doubled salt or cayenne can
be too much. This package does the arithmetic, then writes each amount the
way a cook would measure it and flags the ingredients that need a taste.

## What it does

- Works on ingredients that are already split into amount, unit and name.
  It does not parse text itself; an optional adapter for
  [ingredient-parser-nlp](https://pypi.org/project/ingredient-parser-nlp/)
  does that.
- No dependencies in the core.
- Linear scaling by default, with notes ("taste and adjust" for seasonings,
  a leavener check, half-egg advice). Optional non-linear curves for
  seasonings: `new = old * multiplier ** exponent`.
- Never raises on odd ingredients: anything it can't scale comes back
  unchanged.

## Install

```
pip install -e .            # core
pip install -e .[nlp]       # with the ingredient-parser-nlp adapter (Python 3.11+)
pip install -e .[test]      # with pytest
```

## Use

With structured ingredients:

```python
from fractions import Fraction
from recipe_scaler import Amount, Ingredient, scale_ingredient, format_ingredient

flour = Ingredient(name="all-purpose flour", amounts=[Amount(Fraction(3, 4), "cup")])
scaled = scale_ingredient(flour, Fraction(1, 2))
print(format_ingredient(scaled))     # 6 tbsp all-purpose flour
```

From text, with the adapter:

```python
from recipe_scaler import scale_ingredient, format_ingredient, SUGGESTED
from recipe_scaler.adapters.ingredient_parser_nlp import parse

salt = parse("1 tsp kosher salt")
print(format_ingredient(scale_ingredient(salt, 2)))                       # 2 tsp kosher salt
print(format_ingredient(scale_ingredient(salt, 2, exponents=SUGGESTED)))  # 1 3/4 tsp kosher salt
```

Each `ScaledIngredient` also has `notes` (short advice for the cook) and
`category` (how the ingredient was classified). Pass
`Ingredient(category=...)` to override the classification.

## Tests

```
pip install -e .[nlp,test] ruff
pytest
ruff check .
```

GitHub Actions runs both on every push, on Python 3.10 and 3.12.

## Tools

`tools/` holds the scripts used to tune the rules against a real recipe
collection: export every ingredient line from a family-recipes database,
run them through the parser, and scale them all for review. Their output
is real family data, so it stays in `local_data/`, which git ignores.

## Categories and exponents

| Category | Examples | `SUGGESTED` | `RECIPE_SCALE_CHEMIST` |
|---|---|---|---|
| salt | salt, garlic salt | 0.80 | 0.80 |
| dried_spice | cinnamon, black pepper, dried oregano | 0.80 | 0.80 |
| chili | cayenne, red pepper flakes, hot sauce | 0.75 | 0.75 |
| fresh_herb | fresh basil, parsley | 1.00 | 0.85 |
| extract | vanilla, almond extract | 1.00 | 0.90 |
| leavener | baking powder, baking soda, yeast | 1.00 | 0.90 |
| liquid | water, broth, wine | 1.00 | 1.00 |
| fixed | oil "for greasing the pan" | not scaled | not scaled |
| bulk | everything else | 1.00 | 1.00 |

There is no published standard for these numbers: they are starting
points, and every adjusted amount carries a "taste and adjust" note.
`SUGGESTED` was tuned on a real recipe collection: fresh herbs (often a cup
or more) and extracts gained nothing from a curve.

Exponents only change measured amounts (spoons, weights). Counts such as
jalapeños, sprigs or jars always scale linearly. Curved amounts are
estimates, so they round a little more loosely (quarter teaspoons, within
15%) than exact amounts (within 5%).

## Credits

The exponent model, the class exponents in `RECIPE_SCALE_CHEMIST` and the
half-egg rounding advice come from
[recipe-scale-chemist](https://github.com/voronindenis5/recipe-scale-chemist)
by Denis Voronin (MIT license). The keyword lists and code here are new.

## License

MIT. See [LICENSE](LICENSE).
