"""Scale recipe ingredients with practical cooking rules."""
from recipe_scaler.classify import classify
from recipe_scaler.formatting import format_amount, format_ingredient
from recipe_scaler.model import Amount, Ingredient, ScaledIngredient
from recipe_scaler.rules import RECIPE_SCALE_CHEMIST, SUGGESTED
from recipe_scaler.scale import recipe_notes, scale_ingredient, scale_recipe

__all__ = [
    "Amount",
    "Ingredient",
    "RECIPE_SCALE_CHEMIST",
    "SUGGESTED",
    "ScaledIngredient",
    "classify",
    "format_amount",
    "format_ingredient",
    "recipe_notes",
    "scale_ingredient",
    "scale_recipe",
]
