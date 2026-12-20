import os
import re
from dotenv import load_dotenv
from apify_client import ApifyClient
from apify_client._models import Run
import json
from pathlib import Path

from ..utils.recipe_cleanup import *

# Loads variables from .env into the system environment
load_dotenv()
API_KEY = os.getenv("APIFY_API_TOKEN")
# Points to the exact directory containing this extractor file
BASE_DIR = Path(__file__).resolve().parent
cache_path = BASE_DIR / "cache_list.json"
client = ApifyClient(API_KEY)

# Got from FrontEnd RecipeForm UI component
VALID_RECIPE_TAGS = ['vegetarian', 'vegan', 'gluten-free', 'high-protein', 'low-calorie', 'halaal']

# ERROR STUFF
class ExtractionError(Exception):
    """Base exception for recipe extraction failures"""
    def __init__(self, message: str, details: str = "", status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.details = details
        self.status_code = status_code

class InvalidUrlError(ExtractionError):
    """Raised when the URL is malformed or from an unsupported platform"""
    def __init__(self, details: str = "Provide a valid Instagram or TikTok post URL"):
        super().__init__("Invalid recipe URL", details=details, status_code=400)

class CaptionNotFoundError(ExtractionError):
    """Raised when the post is private, deleted, or has no caption."""
    def __init__(self, details: str = "Post may be private, deleted, or missing a caption"):
        super().__init__("Unable to extract caption", details=details, status_code=404)

class RecipeParseError(ExtractionError):
    """Raised when a caption was fetched, but no ingredients/instructions could be parsed"""
    def __init__(self, details: str = "Could not detect ingredients or instructions in caption."):
        super().__init__("Unable to parse recipe from caption", details=details, status_code=422)

def get_cache():
    """Grabs current cached data"""
    # Load existing cache list
    if cache_path.exists():
        with open(cache_path, "r", encoding="utf-8") as file:
            cache_list = json.load(file)
    else:
        cache_list = {}

    return cache_list

def get_platform(url: str):
    """Assigns recipe platform according to url identifiers. Returns None, if no valif platform."""
    platform = None
    if bool(re.search(r"(?:^|//|\.)instagram\.com/", url)):
        platform = 'Instagram'
    elif bool(re.search(r"(?:^|//|\.)tiktok\.com/", url)):
        platform = 'TikTok'
    # Extend to other platforms if we plan to make them available
    return platform

def clean_url(raw_url: str):
    """Removes tracking parameters from urls"""
    clean_url = re.sub(r"\s*/?\?.*$", "", raw_url)
    return clean_url.strip()

def fetch_recipe_data(url: str, platform: str):
    """Calls appropriate actor according to url platform and returns run data"""
    if platform == 'Instagram':
        run = fetch_apify_instagram(url)
    elif platform == 'TikTok':
        return {'data':'need tiktok actor'}
    else:
        raise InvalidUrlError(f"Received: {url!r}, {platform!r}")

    items = list(client.dataset(run.default_dataset_id).iterate_items())

    # In case apify returns nothing
    if not items:
        raise CaptionNotFoundError()
    
    recipe_run = items[-1]

    # In case caption doesn't exist
    if not recipe_run.get('caption'):
        raise CaptionNotFoundError()
    
    return recipe_run

def fetch_apify_instagram(url: str):
    """Call Apify Instagram Post Scraper on valid url."""
    actor_id = "apify/instagram-post-scraper"
    run_input = {
        "username": [url],
        "resultsLimit": 1,
        "dataDetailLevel": "basicData",
    }

    run = client.actor(actor_id).call(
        run_input=run_input,
        memory_mbytes=512
    )

    if not run or run.status != "SUCCEEDED":
        if run:
            client.run(run.id).abort()
        raise CaptionNotFoundError("Scraper timed out or failed to fetch post.")

    return run

def extract_caption_data(recipe_data: Run):
    """Cleans caption and extracts recipe data. Returns instructions, ingredients, etc."""
    caption = recipe_data.get('caption')
    clean_caption = cleanup_caption(caption)

    recipe_sections = find_sections(clean_caption)
    instructions = extract_instructions(recipe_sections.get('instructions_text'))
    ingredients = extract_ingredients(recipe_sections.get('ingredients_text'))
    servings = extract_servings(clean_caption)
    total_time = extract_total_time(clean_caption)


    title = extract_recipe_title(clean_caption)

    if not instructions or not ingredients:
        raise RecipeParseError(f"Parsed: Ingredients: {ingredients!r}, Instructions: {instructions!r}")

    return instructions, ingredients, title, servings, total_time

def get_valid_tags(hashtags: list[str]):
    """Matches valid recipe tag substring matches in hashtags"""
    if not hashtags:
        return []

    matches = set()
    for tag in hashtags:
        clean_tag = tag.lower().lstrip("#")
        normalized_tag = clean_tag.replace("-", " ").replace("_", " ")
        for valid_tag in VALID_RECIPE_TAGS:
            if normalized_tag in valid_tag.replace("-", " "):
                matches.add(valid_tag)

    return list(matches)


def extract_recipe_from_url(raw_url: str) -> dict:
    """Extracts a recipe ready form for submission if url and resulting post are valid"""
    # Is url even at all valid
    if not raw_url or not raw_url.startswith(("http://", "https://")):
        raise InvalidUrlError(f"Received: {raw_url!r}")
    
    # Standardize url
    recipe_url = clean_url(raw_url)

    # Check if url works with our website
    recipe_platform = get_platform(recipe_url)

    # If not a valid platform return with error
    if not recipe_platform:
        raise InvalidUrlError(f"Received: {raw_url!r}")

    # Check cache (UPDATE LATER WHEN FILE FINDS A HOME. NEED TO QUERY DB INSTEAD OF THIS MAKESHIFT CACHE)
    # Grab recipe data, in form of json
    cache_list = get_cache()
    if recipe_url in cache_list:
        # If recipe exists, aleady exist error/completion thrown, but here in form of apify json return
        recipe_fetched_data = cache_list[recipe_url]
    else:
        recipe_fetched_data = fetch_recipe_data(recipe_url, recipe_platform)
        # temporary save to cache, when connected saves are in DB
        cache_list[recipe_url] = recipe_fetched_data
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(cache_list, f, indent=4)

    # Extract necessary data from dict
    recipe_instructions, recipe_ingredients, recipe_title, recipe_servings, recipe_total_time = extract_caption_data(recipe_fetched_data)
    recipe_author = recipe_fetched_data.get('ownerUsername')
    display_url = recipe_fetched_data.get('displayUrl')
    recipe_tags = get_valid_tags(recipe_fetched_data.get('hashtags'))

    return {
        "title": recipe_title,
        "source_url": recipe_url,
        "source_platform": recipe_platform,
        "created_by": recipe_author,
        "description": f"Imported {recipe_platform} recipe by @{recipe_author}!",
        "category": "", # WIP
        "servings": recipe_servings,
        "total_time": recipe_total_time,
        "rating": 0, #WIP
        "image_url": display_url,
        "instructions": recipe_instructions,
        "nutrients": [], #WIP
        "tags": recipe_tags,
        "recipe_ingredients": recipe_ingredients
    }

"""
- User passes a url
    - Is it a string? Is it a proper url? Is it pointing to a proper website?
- Check to see if url already in database
    - Does a recipe record with this url exist? If so don't continue
    - (Temp cache here for testing. No seperate db needed, recipe db exists.)
        - How do we quickly check? Indexing on title, but need fast url search. Look into later
- (DEMO) If yes, hit cache and return api output
- If no match, run actor
    - Call Apify Instagram Scraper actor
        - Catch any errors, etc.
- Store Data
    - username, caption, dates
- Pass caption to recipe_cleanup functions
    - Parse sections
    - Parse instructions & ingredients (lists)
- Have username, title, ingredients, and instructions ready to return as a dict
- NEED TO THINK ABOUT FLOW
- Option 1 -> pass onto rest of backend (create recipe)
- Option 2 -> Somehow pause here, and let user check info?

- 
(need also recipe author (profile username), tags (hashtags?, manual?), )
"""

# Links find in spreadsheet or temp. cache list
if __name__ == "__main__":
    try:
        data = extract_recipe_from_url("https://www.instagram.com/reel/DLuTjeMTX28/")
        for field, value in data.items():
            print(f"{field}: {value}\n")
    except ExtractionError as e:
        print(f"Status {e.status_code} | Error: {e.message}")
        if e.details:
            print(f"Details: {e.details}")
    except Exception as e:
        print(f"Unexpected Error ({type(e).__name__}): {e}")