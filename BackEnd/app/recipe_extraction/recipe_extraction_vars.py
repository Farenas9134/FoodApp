import re
"""
    This file contains variables that are used
    in finding sections of the recipe as well as
    determining what is an ingredient

    Variables are lists that are very long hence 
    why they are in their own file
"""

INGREDIENT_HEADERS = [
    "ingredients",
    "ingredient list",
    "what you'll need",
    "what you need",
    "you'll need"
]

INSTRUCTION_HEADERS = [
    "instructions",
    "directions",
    "method",
    "steps",
    "preparation",
    "how to make"
]

UNITS = [
    "teaspoons", "teaspoon", "tsp",
    "tablespoons", "tablespoon", "tbsp",
    "cups", "cup",
    "ounces", "ounce", "oz",
    "pounds", "pound", "lbs", "lb",
    "grams", "gram", "g",
    "kilograms", "kilogram", "kg",
    "milliliters", "milliliter", "ml",
    "liters", "liter", "l",
    "cloves", "clove",
    "pieces", "piece",
    "slices", "slice"
]

UNIT_ALIASES = {
    "teaspoon": "tsp",
    "teaspoons": "tsp",
    "tablespoon": "tbsp",
    "tablespoons": "tbsp",
    "cups": "cup",
    "ounces": "oz",
    "ounce": "oz",
    "pounds": "lb",
    "pound": "lb",
    "lbs": "lb",
    "grams": "g",
    "gram": "g",
    "kilograms": "kg",
    "kilogram": "kg",
    "milliliters": "ml",
    "milliliter": "ml",
    "liters": "l",
    "liter": "l",
    "cloves": "clove",
    "pieces": "piece",
    "slices": "slice"
}

UNIT_PATTERN = "|".join(sorted(UNITS, key=len, reverse=True))

QUANTITY_PATTERN = r"\d+(?:\.\d+)?(?:/\d+)?|½|⅓|⅔|¼|¾"

INGREDIENT_PATTERN = re.compile(
    rf"^\s*"
    rf"(?P<quantity>{QUANTITY_PATTERN})?"
    rf"\s*(?P<unit>{UNIT_PATTERN}\b)?"
    rf"\s*(?P<name>.+?)\s*$",
    re.IGNORECASE
)

fractions = {
    "½": " 1/2",
    "⅓": " 1/3",
    "⅔": " 2/3",
    "¼": " 1/4",
    "¾": " 3/4",
    "⅕": " 1/5",
    "⅖": " 2/5",
    "⅗": " 3/5",
    "⅘": " 4/5",
    "⅙": " 1/6",
    "⅚": " 5/6",
    "⅛": " 1/8",
    "⅜": " 3/8",
    "⅝": " 5/8",
    "⅞": " 7/8",
}

COOKING_VERBS_RE = re.compile(
    r"^(?:marinate|preheat|heat|bake|broil|cook|mix|stir|whisk|combine|add|put|place|pour|season|chop|slice|dice|serve|let|cover|simmer|boil|fry|saute|sauté|roast|grill|toss|fold|roll|spread)\b",
    re.IGNORECASE,
)

PROMO_LINE_RE = re.compile(
    r"^(?:follow\s+@|cre(?:dit)?\s*(?:by|:)\s*@|via\s+@|recipe\s+by\s+@)",
    re.IGNORECASE,
)

INLINE_SEASONING_RE = re.compile(
    r"^season\b[^:]+:\s*(.+)$",
    re.IGNORECASE,
)

# Matches cross-references like "Season Flour Mixture With Same Seasonings As Above"
SEASONING_REF_RE = re.compile(
    r"^season\b.+\bwith\b.+\b(?:same|above|listed)\b",
    re.IGNORECASE,
)