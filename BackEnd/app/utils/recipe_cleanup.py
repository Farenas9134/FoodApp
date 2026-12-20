import json
import emoji
import re
import unicodedata

from ..utils.recipe_extraction_vars import INGREDIENT_HEADERS, INSTRUCTION_HEADERS, UNITS, UNIT_PATTERN, UNIT_ALIASES, QUANTITY_PATTERN, INGREDIENT_PATTERN, fractions, COOKING_VERBS_RE, PROMO_LINE_RE, INLINE_SEASONING_RE, SEASONING_REF_RE

"""
    This function cleans up captions by removing URLs, standardizing bullet points, and 
    cleaning up excessive space 
"""
def cleanup_caption(caption):
    # Cleaning up fractions
    for fraction, replacement in fractions.items():
        caption = caption.replace(fraction, replacement)

    # Normalizing UNICODE characters
    caption = unicodedata.normalize("NFKC", caption)
    
    # Removing URLs
    caption = re.sub(r"https?://\S+|www\.\S+", "", caption)
    
    # Removing hashtag symbols
    caption = re.sub(r"#\w+", "", caption)
    caption = re.sub(r"#+", "", caption)

    # Normalizing bullet characters to be the same
    caption = re.sub(r"^[\s]*[•▪◦]\s*", "- ", caption, flags=re.MULTILINE)

    # Removing excessive space but keeping newlines
    caption = re.sub(r"[ \t]+", " ", caption)

    # Removing excessive blank lines (more than 3 blank lines)
    caption = re.sub(r"\n{3,}", "\n\n", caption)

    # Strip markdown bold wrappers like **text**
    caption = re.sub(r"\*{2,}", "", caption)

    return caption.strip()

"""
    Helper function for find_sections()
"""
def normalize_header(line):
    line = line.lower().strip()
    line = re.sub(r"^[^\w]+|[^\w]+$", "", line)

    return line

"""
    Helper function to seperate headers like 'for the ___', 'to assemble ___', etc. from ingredients
    Def not the best but eh
"""
def is_ingredient_header(line):
    clean = line.strip()

    if clean.endswith(":"):
        return True

    # Matches "Ingredients: (Chicken)", "For the sauce:", "To assemble", etc.
    if re.match(
        r"^(?:ingredients?\b.*|for\s+the\s+.+|to\s+(?:assemble|serve|garnish|top|marinate))\s*:?$",
        clean,
        re.IGNORECASE,
    ):
        return True

    return False

"""
    Helper function to find instructions when no header present
"""
def looks_like_instructions(line: str):
    stripped = line.strip()
    # Bulleted line (-, 1, 1/2) prob ingredient
    if re.match(r"^(?:[-*•▪◦]|\d+[/.]?\d*\s)", stripped):
        return False
    # Inline seasonings are ingreds
    if re.match(r"^season\b.+\bwith\b", stripped, re.IGNORECASE):
        return False
    # Long sentence or cooking verb? Prob instruction
    if COOKING_VERBS_RE.match(stripped):
        return True
    if "." in stripped and len(stripped.split()) >= 4:
        return True
    return False

def looks_like_ingredient(line: str):
    stripped = line.strip()
    # Starts with bullet or number/fraction
    if re.match(r"^(?:[-*•▪◦]|\d+(?:[./]\d+)?\s)", stripped):
        return True
    return False

"""
    This function identifies ingredient and instruction sections
    Doesn't currently work when sections are not labeled explicitly
    -> may need to use an LLM or NLP to take care of that case in the future
"""
def find_sections(caption):
    sections = {
        "ingredients_text": [],
        "instructions_text": []
    }

    current_section = None
    explicit_instructions = False

    for line in caption.splitlines():
        raw = line.strip()
        if not raw: continue

        # Skip credits
        if PROMO_LINE_RE.match(raw): continue

        clean_line = normalize_header(raw)

        if clean_line in INGREDIENT_HEADERS or re.match(r"^ingredients?\b", clean_line):
            current_section = "ingredients_text"
            explicit_instructions = False
            continue

        if clean_line in INSTRUCTION_HEADERS:
            current_section = "instructions_text"
            explicit_instructions = True
            continue

        if clean_line in ["notes", "important notes", "nutrition", "tips", "storage"]:
            if clean_line in ["notes", "important notes", "tips"]:
                current_section = "instructions_text"
                explicit_instructions = True
            else:
                current_section = None
            continue

        if (
            current_section == "ingredients_text"
            and sections["ingredients_text"]
            and looks_like_instructions(raw)
        ):
            current_section = "instructions_text"

        elif (
            current_section == "instructions_text"
            and not explicit_instructions
            and looks_like_ingredient(raw)
        ):
            current_section = "ingredients_text"

        if raw and current_section:
            sections[current_section].append(raw)

    return {
        "ingredients_text": "\n".join(sections["ingredients_text"]),
        "instructions_text": "\n".join(sections["instructions_text"])
    }

"""
    Parse an ingredient and split it into components like quantity, unit,
    and name of the recipe 
    Helper function for extract_ingredients()

    Not necessarily needed at the moment but could be used in the future
"""
def parse_ingredient(line):

    line = re.sub(r"^\s*(?:[-*•]\s*|\d+[.)]\s*)", "", line)

    if not line:
        return None

    match = INGREDIENT_PATTERN.match(line)

    if not match:
        return {
            "quantity": None,
            "unit": None,
            "name": line,
            "original": line
        }

    quantity = match.group("quantity")
    unit = match.group("unit")
    name = match.group("name")
    name = name.strip(" ,")

    return {
        "quantity": quantity,
        "unit": unit.lower() if unit else None,
        "name": name,
        "original": line
    }

"""
    Extracts only the ingredients from the ingredients_text section of the caption
"""
def extract_ingredients(ingredients_text):
    ingredients = []

    for line in ingredients_text.splitlines():
        line = line.strip()

        if not line or is_ingredient_header(line):
            continue

        # Attempt to strip '1. ', '2) ', '- ', and ect. from ingredients
        line = re.sub(r"^\s*(?:[-*•▪◦]\s*|\d+[.)](?!\d)\s*)", "", line)
        if not line:
            continue
        if SEASONING_REF_RE.match(line):
            continue

        seasoning_match = INLINE_SEASONING_RE.match(line)
        if seasoning_match:
            raw_items = seasoning_match.group(1).split(",")
            for raw_item in raw_items:
                clean_item = raw_item.strip()
                if clean_item:
                    ingredients.append(clean_item)
            continue

        ingredients.append(line)

    return ingredients

"""
    Extracts only the instructions from the instructions_text section of the caption
"""
def extract_instructions(instructions_text):
    if not instructions_text.strip():
        return []

    lines = instructions_text.splitlines()

    steps = []

    for line in lines:
        line = line.strip()

        if not line:
            continue

        # Getting rid of numbers or bullet points
        line = re.sub(r"^\s*(?:\d+[.)](?!\d)\s*|[-*•▪◦]\s*)", "", line).strip()

        if line:
            steps.append(line)

    if len(lines) == 1 and len(steps) == 1:
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", steps[0])

        if len(sentences) > 1:
            steps = sentences

    return steps

"""
    Extracts a recipe title from first line in clean caption. NOT GOOD AT ALL
"""
def extract_recipe_title(caption):
    for line in caption.splitlines():
        line = line.strip()
        if not line: continue
        return line


"""
    Extracts a recipe's servings amount if mentioned. Otherwise defaults to 1
"""
def extract_servings(caption):
    if not caption:
        return '1 serving'

    patterns = [
        # e.g., "Servings: 4", "Serves 4-6", "Yield: 12"
        r"\b(?:servings?|serves|yields?)\s*[:=-]?\s*(\d+)",
        # e.g., "makes 13 servings", "makes 6 tenders"
        r"\bmakes?\s+(?:about\s+|approx\.?\s+)?(\d+)\s*(?:servings?|serves?|portions?|cookies?|tenders?|muffins?|pieces?|bars?)?\b",
        # e.g., "4 servings", "6 portions"
        r"\b(\d+)\s*(?:servings?|portions?)\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, caption, re.IGNORECASE)
        if match:
            return str(int(match.group(1))) + ' servings'

    return '1 serving'

def parse_time_to_minutes(time_str: str) -> int:
    """Helper to convert strings like '1 hr 30 mins' into total minutes."""
    hours = 0
    minutes = 0

    hr_match = re.search(r"(\d+)\s*(?:hours?|hrs?|h)\b", time_str, re.IGNORECASE)
    min_match = re.search(r"(\d+)\s*(?:minutes?|mins?|m)\b", time_str, re.IGNORECASE)

    if hr_match:
        hours = int(hr_match.group(1))
    if min_match:
        minutes = int(min_match.group(1))

    return (hours * 60) + minutes


"""
    Extracts a recipe's total time amount in minutes if mentioned. Otherwise defaults to 0
"""
def extract_total_time(caption):
    if not caption:
        return 0

    # Look for an explicit "Total time:" label first
    total_match = re.search(
        r"\btotal\s*(?:time)?\s*[:=-]?\s*([^\n.;]+)",
        caption,
        re.IGNORECASE,
    )
    if total_match:
        total_mins = parse_time_to_minutes(total_match.group(1))
        if total_mins > 0:
            return total_mins

    # O/w, check for separate Prep + Cook / Bake times and add them
    prep_match = re.search(
        r"\bprep\s*(?:time)?\s*[:=-]?\s*([^\n.;]+)",
        caption,
        re.IGNORECASE,
    )
    cook_match = re.search(
        r"\b(?:cook|bake)\s*(?:time)?\s*[:=-]?\s*([^\n.;]+)",
        caption,
        re.IGNORECASE,
    )
    if prep_match or cook_match:
        prep_mins = parse_time_to_minutes(prep_match.group(1)) if prep_match else 0
        cook_mins = parse_time_to_minutes(cook_match.group(1)) if cook_match else 0
        if (prep_mins + cook_mins) > 0:
            return prep_mins + cook_mins

    # Fallback: look for a generic "ready in 25 mins" / "time: 1 hr" mention
    generic_match = re.search(
        r"\b(?:ready\s+in|takes?|time)\s*[:=-]?\s*([^\n.;]+)",
        caption,
        re.IGNORECASE,
    )
    if generic_match:
        generic_mins = parse_time_to_minutes(generic_match.group(1))
        if generic_mins > 0:
            return generic_mins

    return 0

"""
    Normalizes each recipe so they all use the same unit representation
"""
# def normalize_recipe(ingredients, instructions):
#     normalized_ingredients = []

#     for ingredient in ingredients:
#         unit = ingredient["unit"]

#         if unit:
#             unit = UNIT_ALIASES.get(unit.lower(), unit.lower())

#         normalized_ingredients.append({
#             **ingredient,
#             "unit": unit,
#             "name": ingredient["name"].strip()
#         })

#     normalized_instructions = [
#         step.strip() for step in instructions if step.strip()
#     ]

#     return {
#         "ingredients": normalized_ingredients,
#         "instructions": normalized_instructions
#     }

# def validate_recipe(recipe):
    

# def main():
#     with open('test.json', 'r', encoding="utf-8") as file:
#         data = json.load(file)

#     author = data["user_posted"]
#     desc = data["description"]

#     cleaned_desc = cleanup_caption(desc)

#     # print(cleaned_desc)

#     sections = find_sections(cleaned_desc)

#     ingredients = extract_ingredients(sections["ingredients_text"])

#     instructions = extract_instructions(sections["instructions_text"])

#     # recipe = normalize_recipe(ingredients, instructions)

#     # fin_recipe = {
#     #     "ingredients": recipe["ingredients"],
#     #     "instructions": recipe["instructions"],
#     #     "raw_caption": cleaned_desc
#     # }

#     print("Ingredients", ingredients)

#     print("Instructions", instructions)

# if __name__ == "__main__":
#     main()