"""Sort an ingredient into a scaling category by keywords in its name.

Categories decide which notes an ingredient gets and, when non-linear
scaling is on, which exponent applies. When nothing matches the answer is
BULK (scaled linearly), which is the safe default.
"""
import re

BULK = "bulk"
SALT = "salt"
DRIED_SPICE = "dried_spice"
CHILI = "chili"
FRESH_HERB = "fresh_herb"
EXTRACT = "extract"
LEAVENER = "leavener"
LIQUID = "liquid"
FIXED = "fixed"

SEASONINGS = (SALT, DRIED_SPICE, CHILI, FRESH_HERB, EXTRACT)

# Checked first: names containing a keyword below that are ordinary
# ingredients.
BULK_PHRASES = [
    "nutritional yeast", "bell pepper", "bell peppers", "sweet pepper", "chili sauce",
    "sweet chili", "water chestnut", "water chestnuts", "pepper jack", "vanilla ice cream",
    "vanilla pudding", "vanilla wafer", "vanilla wafers", "vanilla yogurt", "vanilla sugar",
    "pudding", "protein powder", "pepper jelly", "pesto", "pickle", "pickles",
    "salt pork", "salt water", "epsom salt", "epson salt",
]

# Checked next: phrases that would otherwise hit the wrong keyword.
SPECIAL_PHRASES = [
    ("salt-free", DRIED_SPICE),
    ("salt free", DRIED_SPICE),
]

# A name with this many alternatives ("cheddar or chives or bacon") is a
# list of toppings, not one seasoning.
MAX_ALTERNATIVES = 2

# Checked in this order; the first match wins.
KEYWORDS = [
    (LEAVENER, ["baking powder", "baking soda", "bicarbonate of soda", "yeast",
                "cream of tartar"]),
    (EXTRACT, ["vanilla", "extract", "food coloring", "liquid smoke"]),
    (SALT, ["salt"]),
    (CHILI, ["cayenne", "red pepper flakes", "crushed red pepper", "chili flakes",
             "chile flakes", "chili powder", "chile powder", "chipotle", "hot sauce",
             "sriracha", "tabasco", "jalapeno", "jalapeño", "jalapenos", "jalapeños",
             "habanero", "serrano", "chili pepper", "chile pepper", "hot pepper",
             "gochujang", "harissa", "sambal"]),
    (DRIED_SPICE, ["black pepper", "white pepper", "ground pepper", "cracked pepper",
                   "peppercorns", "cinnamon", "nutmeg", "cumin", "paprika", "ground ginger",
                   "garlic powder", "onion powder", "allspice", "ground cloves",
                   "whole cloves", "coriander", "turmeric", "cardamom", "curry powder",
                   "garam masala", "five spice", "five-spice", "mace", "seasoning",
                   "spice", "spices", "bay leaf", "bay leaves", "dry mustard",
                   "mustard powder", "ground mustard", "mustard seed", "mustard seeds",
                   "celery seed", "fennel seed", "fennel seeds", "caraway", "anise",
                   "saffron", "sumac", "herbes de provence", "old bay"]),
]

# Plain names that are a dried spice only on their own.
DRIED_SPICE_EXACT = ["pepper", "cloves"]

HERBS = ["basil", "thyme", "oregano", "parsley", "cilantro", "rosemary", "dill", "mint",
         "sage", "tarragon", "chives", "marjoram"]
DRIED_WORDS = ["dried", "dry", "flakes", "ground", "rubbed"]

LIQUID_WORDS = ["water", "broth", "stock", "wine", "beer", "cider", "sherry", "marsala"]

# Words in the purpose or comment that mean "for the pan, not the food".
FIXED_WORDS = ["greas", "for brushing", "for frying", "for deep frying", "for dusting",
               "for coating", "for the pan", "for the skillet", "for the baking"]


def contains(name, phrase):
    """True if the phrase appears in the name as whole words."""
    return re.search(r"\b" + re.escape(phrase) + r"\b", name) is not None


def main_name(name):
    """The lowercased name without "with ..." ("cream cheese with chives")."""
    lower = name.lower()
    position = lower.find(" with ")
    if position >= 0:
        lower = lower[:position]
    return lower.strip()


def is_fixed(ingredient):
    """True for an amount used on the pan, such as oil for greasing."""
    text = ((ingredient.purpose or "") + " " + (ingredient.comment or "")).lower()
    # "flour, plus extra for dusting": the main amount still scales.
    if "plus" in text:
        return False
    for word in FIXED_WORDS:
        if word in text:
            return True
    return False


def first_unit(ingredient):
    for amount in ingredient.amounts:
        if not amount.per_item:
            return amount.unit
    return None


def herb_category(name, ingredient):
    for word in DRIED_WORDS:
        if contains(name, word):
            return DRIED_SPICE
    if contains(name, "fresh"):
        return FRESH_HERB
    # No hint: small spoon amounts are usually dried herbs.
    if first_unit(ingredient) == "teaspoon":
        return DRIED_SPICE
    return FRESH_HERB


def classify(ingredient, extra_keywords=None):
    """Return the scaling category for an ingredient.

    extra_keywords: optional {category: [phrases]} checked before the
        built-in lists, to add or correct words for a recipe collection.
    """
    if ingredient.category:
        return ingredient.category
    if is_fixed(ingredient):
        return FIXED

    name = main_name(ingredient.name)

    if extra_keywords:
        for category, phrases in extra_keywords.items():
            for phrase in phrases:
                if contains(name, phrase.lower()):
                    return category

    for phrase in BULK_PHRASES:
        if contains(name, phrase):
            return BULK

    if len(name.split(" or ")) > MAX_ALTERNATIVES:
        return BULK

    for phrase, category in SPECIAL_PHRASES:
        if contains(name, phrase):
            return category

    for category, phrases in KEYWORDS:
        for phrase in phrases:
            if contains(name, phrase):
                return category

    if name in DRIED_SPICE_EXACT:
        return DRIED_SPICE

    for herb in HERBS:
        if contains(name, herb):
            return herb_category(name, ingredient)

    for word in LIQUID_WORDS:
        if contains(name, word):
            return LIQUID

    return BULK
