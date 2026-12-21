from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from sqlalchemy import select
from datetime import datetime, timezone, timedelta

from ..models import Recipe, Ingredient, RecipeIngredient
from ..extensions import db, sa
from ingredient_parser import parse_ingredient
from ..utils.decorators import admin_required
from ..utils.recipe_extractor import extract_recipe_from_url, ExtractionError, clean_url

recipes_db = Blueprint('recipes', __name__)

def safe_parse_amounts(raw_quantity):
    """
    Convert a parsed ingredient quantity to a float.
    """
    if raw_quantity is None or raw_quantity == "":
        return 0.0, ""
    try:
        return float(raw_quantity), ""
    except (ValueError, TypeError):
        # Parse_ingredient() likely returned non-numeric string as the amount
        return 1.0, str(raw_quantity)

def get_or_create_ingredient(name, user_id):
     """
     Find an existing ingredient by name, or create an unverified one.

     Checks the entire ingredient table (including unverified or soft-deleted
     rows) to avoid unique constraint collisions on name. A new ingredient is
     flushed, not committed; the caller commits.

     Args: name (str): ingredient name; user_id (int): creator/viewer
     Returns: Ingredient
     """
     name = name.strip().lower()
     stmt = sa.select(Ingredient).where(sa.func.lower(Ingredient.name) == name)
     ing = db.session.scalars(stmt).first()

     if ing:
          if ing.is_deleted:
               ing.is_deleted = False
          return ing

     ing = Ingredient(name=name, created_by=user_id)
     db.session.add(ing)
     db.session.flush()
     return ing

@recipes_db.route('/recipes', methods=["POST"])
@login_required
def submit_recipe():
     """
     Create a recipe and its RecipeIngredient rows in one transaction.

     Auth: login required
     Body: every Recipe column except recipe_id, created_at, last_updated,
          submitted_by; recipe_ingredients is a list of raw strings
          (ex "2 cups flour"), parsed with ingredient_parser.
     Returns: 201: {message, recipe}
     Errors: 400: bad JSON, missing fields, no ingredients, duplicate
          source_url or title, any other failure (rolled back)
     """
     data = request.get_json()

     if not isinstance(data, dict): 
          return jsonify({"error": "Request body must be valid JSON"}), 400

     required_fields = set(Recipe.__table__.columns.keys()) - {
          'recipe_id',
          'created_at',
          'last_updated',
          'submitted_by'
     } | {'recipe_ingredients'}

     missing = []
     for field in required_fields:
          if field not in data:
               missing.append(field)

     if missing:
          return jsonify({"error": "Missing required fields", "Missing": missing}), 400

     user_id = current_user.user_id if current_user.is_authenticated else 1

     # Attempt to add recipe to DB
     try:
          # Insantiate recipe instance
          new_recipe = Recipe(submitted_by=user_id)
          ingredients_parsed = []

          for field,value in data.items():
               # Only work with valid fields
               if field not in required_fields: continue
               # Check each ingredient to see if Ingredient record needs to be made
               if field == 'recipe_ingredients':
                    # For each ingredient in the list of ingredients
                    for item in value:
                         ingredient_info = parse_ingredient(item)
                         ingredients_parsed.append(ingredient_info)

               # Not a field that requires special handling, just add to Recipe (title, source_url, etc.)
               else:
                    setattr(new_recipe, field, value)

          # If no ingredients parsed, recipe cannot be created
          if len(ingredients_parsed) == 0:
               raise ValueError("Recipe must have at least one ingredient.")

          db.session.add(new_recipe)
          db.session.flush()

          # Local ingredient cache to prevent Ingredient duplicates due to temp. flushes
          local_ingredient_cache = {}

          # If successful, then run through each ingredient
          for ing in ingredients_parsed:
               # Ingredient parser did not assign a name
               if not ing.name: continue
               # Grab ing info based on parse_ingredient output format
               if ing.amount:
                    primary_amount = ing.amount[0]
                    ing_raw_qty = primary_amount.quantity
                    ing_unit = str(primary_amount.unit)
                    # Save any secondary measurement (e.g., "250 grams") as a note
                    extra_amounts = ", ".join(a.text for a in ing.amount[1:])
               else:
                    ing_raw_qty = 0
                    ing_unit = ""
                    extra_amounts = ""

               ing_amount, ing_notes = safe_parse_amounts(ing_raw_qty)
               ing_base_comment = ing.comment.text if ing.comment else ""
               ing_name = ing.name[0].text.lower()

               # Merge comments and any notes if any
               ing_comment = " ".join(
                    part for part in [ing_notes, extra_amounts, ing_base_comment] if part
               ).strip()

               # Check local cache first
               new_ing = local_ingredient_cache.get(ing_name)

               # Then check if existing ingredient record exists first
               if not new_ing:
                    new_ing = get_or_create_ingredient(ing_name, user_id)

               local_ingredient_cache[ing_name] = new_ing

               # Add RecipeIngredient record to link ing to recipe
               recipe_ingredient = RecipeIngredient(
                    recipe_id = new_recipe.recipe_id,
                    ingredient_id = new_ing.id,
                    amount = ing_amount,
                    unit = ing_unit,
                    notes = ing_comment
               )
               db.session.add(recipe_ingredient)

          # If all runs smooth, full commit it all
          db.session.commit()

     except Exception as e:
          db.session.rollback()
          return jsonify({
               "error":"Failed to create recipe. Duplicate entry or invalid data.",
               "details":str(e)
          }), 400

     # Everything went well, return success message
     return jsonify({
          "message":"Recipe created successfully",
          "recipe": new_recipe.to_dict()
     }), 201

@recipes_db.route('/recipes/extract', methods=['POST'])
@login_required
def extract_recipe():
     """
          Extracts recipe fields from a supported URL and returns pre-filled recipe form

          Auth: login required
          Body: { "url": "https://..."}
          Returns: 
               200: {'message':'Success/Recipe Exists'}
               400 / 404 / 422 / 500: {"error": str, "recipe": dict}
     """
     data = request.get_json()
     if not isinstance(data, dict):
          return jsonify({
               "error": "Request body must be valid JSON",
               "details": "Expected JSON object with a 'url' field."
          }), 400

     raw_url = data.get('url', '').strip()
     if not raw_url:
          return jsonify({
               "error": "URL is required",
               "details": "Provide a non-empty 'url' string"
          }), 400

     try:
          # Check DB if url exists in recipe record
          recipe_url = clean_url(raw_url)
          existing_recipe = Recipe.query.filter_by(source_url=recipe_url).first()

          if existing_recipe:
               return jsonify({
                    "already_exists": True,
                    "recipe_id": existing_recipe.recipe_id,
                    "message": "This recipe already exists!"
               }), 200

          # If not run Apify actor
          extracted_recipe_template = extract_recipe_from_url(recipe_url)

          return jsonify({
               "message": "Successfully created recipe template!",
               "recipe": extracted_recipe_template
          }), 200

     except ExtractionError as e:
          return jsonify({
               "error": e.message,
               "details": e.details
          }), e.status_code

     except Exception as e:
          return jsonify({
               "error": "Unexpected error while extracting recipe",
               "details": str(e)
          }), 500

@recipes_db.route('/recipes', methods=["GET"])
def get_recipes():
    """
    List recipes, newest first (should change based on popularity, but that's a whole thing).

    Auth: public
    Query: page (int), per_page (int, max 100)
    Returns: 200: {recipes, total, pages, current_page, has_next, has_prev}
    """
    # Get pagination parameters from query string
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    # limit per_page to prevent excessive data retrieval
    per_page = min(per_page, 100)

    pagination = Recipe.query.order_by(Recipe.created_at.desc()).paginate(
        page = page,
        per_page = per_page,
        error_out=False
        )

    return jsonify({
         'recipes': [recipe.to_dict() for recipe in pagination.items],
         'total': pagination.total,
         'pages': pagination.pages,
         'current_page': page,
         'has_next': pagination.has_next,
         'has_prev': pagination.has_prev
    }), 200

@recipes_db.route('/recipes/<int:recipe_id>', methods=["GET"])
def get_recipe_by_id(recipe_id):
     """
     Get specific recipe by id.

     Auth: public
     Returns: 200: {recipe, ingredients}
     Errors: 404: recipe not found
     """
     # get_or_404 automatically returns 404 error if recipe not found
     recipe = Recipe.query.get_or_404(recipe_id, "error: Recipe does not exist!")
               
     return jsonify({
          'recipe': recipe.to_dict(),
          'ingredients': recipe.get_ingredients_print()
     }), 200

@recipes_db.route('/recipes/search', methods=['GET'])
def search_recipes():
    """
    Filter recipes by field values (case-insensitive).

    Auth: public
    Query: any searchable Recipe field, repeatable; page, per_page
    Returns: 200: paginated {recipes, ...}; {recipes: []} if no params
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    per_page = min(per_page, 100)

    query = request.args.to_dict(flat=False)

    if not query:
         return jsonify({'recipes':[]}), 200

    # Only search by: title, source platform, ingredients, 
    #                 tags, submitted by?, created by
    valid_fields = set(Recipe.__table__.columns.keys()) - {'recipe_id', 'created_at', 'last_updated', 'instructions', 'image_url', 'created_at', 'last_updated'}

    conditions = []

    for field, value in query.items():
         if field in valid_fields:
              # returns the entire column for that field
              # Recipe.title -> entire column of titles
              column = getattr(Recipe, field)
              for val in value:
                   if val.strip():
                        # With that column, search for items
                        conditions.append(column.ilike(f'%{val.strip()}%'))
                # and_ -> merges all passed args into a single SQL WHERE clause joined by AND
                # * -> unpacks items in list into seperate arguments
    
    pagination = Recipe.query.filter(db.and_(*conditions)).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
             'recipes': [recipe.to_dict() for recipe in pagination.items],
             'total': pagination.total,
             'pages': pagination.pages,
             'current_page': page,
             'has_next': pagination.has_next,
             'has_prev': pagination.has_prev
    
        }), 200

@recipes_db.route('/recipes/<int:recipe_id>', methods=['PUT'])
@login_required
def update_recipe(recipe_id):
     """
     Update any subset of a recipe's fields. Owner only.

     Auth: login required
     Body: recipe fields; recipe_ingredients (if sent) is a list of
          {name, amount, unit} and REPLACES the full set (missing ones are removed)
     Returns: 200: {message, recipe, ingredients}
     Errors: 400: bad JSON, wrong field type, duplicate title/source_url
               403: not the owner; 404: not found; 500: unexpected error
     """
     user_id = current_user.user_id
     data = request.get_json()

     if not isinstance(data, dict):
          return jsonify({'error':'Request body must be valid JSON', "details":"Refer to documentation for proper usage"}), 400

     recipe = Recipe.query.get_or_404(recipe_id, "error: recipe does not exist!")

     if recipe.submitted_by != user_id:
          return jsonify({'error': 'User did not create recipe.', "details":"Refer to documentation for proper usage"}), 403

     mutable_recipe_fields = set(Recipe.__table__.columns.keys()) - {'recipe_id', 'created_at', 'last_updated'} | {'recipe_ingredients'}

     try:
          for field, value in data.items():
               if field in mutable_recipe_fields:
                    # If updating ingredients, then handle differently
                    # Update recipeIngredients only, not Ingredient records
                    """
                    Will assume format is as follows:
                    'recipe_ingredients:
                         [
                         {'name':'chicken', 'unit': value, 'amount': value},
                         {'new_ing':...}
                         ]
                    '"""
                    if field == 'recipe_ingredients':
                         # fetch current recipeIngredients for this recipe
                         current_ris = RecipeIngredient.query.filter_by(recipe_id=recipe.recipe_id).all()
                         # Create dict to easily grab existing ings. by name
                         current_ri_map = {}
                         for ri in current_ris:
                              if ri.ingredient:
                                   current_ri_map[ri.ingredient.name] = ri
                         # Keep track of what we've processed so we know what to delete later
                         seen_ingredient_names = set()

                         # Go through each ing
                         for ing in value:
                              # Grab info
                              ing_name = ing.get('name')
                              amount = ing.get('amount')
                              unit = ing.get('unit')

                              # If no name provided, can't do anything
                              if not ing_name: continue

                              # standardize name for matching
                              ing_name = ing_name.strip().lower()
                              seen_ingredient_names.add(ing_name)

                              # Check if base ing exists in DB
                              base_ing = get_or_create_ingredient(ing_name, user_id)

                              # Update or Create RecipeIngredient Links
                              if ing_name in current_ri_map:
                                   exisiting_ri = current_ri_map[ing_name]
                                   exisiting_ri.ingredient_id = base_ing.id
                                   if amount is not None:
                                        exisiting_ri.amount = amount
                                   if unit is not None:
                                        exisiting_ri.unit = unit

                              else:
                                   new_ri = RecipeIngredient(
                                        recipe_id = recipe.recipe_id,
                                        ingredient_id = base_ing.id,
                                        amount = amount or 0.0,
                                        unit = unit or ''
                                   )
                                   db.session.add(new_ri)

                         # Remove recipeIngredient records that were removed
                         # AKA ingredients NOT included in list of given ings
                         for old_name, old_ri in current_ri_map.items():
                              if old_name not in seen_ingredient_names:
                                   db.session.delete(old_ri)
                         continue
               
                    # Check if given update value is appropriate
                    if value is not None:
                         # If the column is a JSON column, allow both dict and list (for tags tbh)
                         if isinstance(Recipe.__table__.columns[field].type, db.JSON):
                              if not isinstance(value, (dict, list)):
                                   return jsonify({
                                        "error": f"Invalid data type for '{field}'. Expected dict or list, got {type(value).__name__} instead."
                                   }), 400
                         else:
                              expected_type = Recipe.__table__.columns[field].type.python_type
                              if not isinstance(value, expected_type):
                                   return jsonify({
                                        "error": f"Invalid data type for '{field}'. Expected {expected_type.__name__}, got {type(value).__name__} instead."
                                   }), 400

                    # Check for duplicates on prev. unique fields in Recipe class
                    if field in ('title', 'source_url'):
                         stmt = select(Recipe).where(
                              getattr(Recipe, field) == value,
                              Recipe.recipe_id != recipe_id
                         )
                         existing = db.session.scalars(stmt).first()
                         if existing:
                              return jsonify({'error':f'{field.replace("_"," ").title()} already taken', "details":"Refer to documentation for proper usage"}), 400

                    # Else, just set field attribute to recipe
                    setattr(recipe, field, value)

          # Update timestamp
          setattr(recipe, 'last_updated', datetime.now(timezone.utc))

          db.session.commit()
          return jsonify(
               {'message': 'Successfully changed the recipe!',
                'recipe': recipe.to_dict(),
                'ingredients': recipe.get_ingredients_print()
                }), 200

     except Exception as e:
          db.session.rollback()
          return jsonify({'error':str(e), "details":"Refer to documentation for proper usage"}), 500

@recipes_db.route('/recipes/<int:recipe_id>', methods=['DELETE'])
@login_required
def delete_recipe(recipe_id):
     """
     Delete a recipe and its RecipeIngredient rows. Owner only.

     Auth: login required
     Returns: 200: {message}
     Errors: 403: not the owner; 404: not found; 500: unexpected error
     """
     recipe = Recipe.query.get_or_404(recipe_id, "error: recipe does not exist!")
     user_id = current_user.user_id

     if user_id != recipe.submitted_by:
          return jsonify({'error': 'User did not submit this recipe. Cannot delete it.', "details":"Refer to documentation for proper usage"}), 403

     try:
          db.session.delete(recipe)
          db.session.commit()

          return jsonify({'message': 'Recipe deleted successfully'}), 200
     except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e), "details":"Refer to documentation for proper usage"}), 500

@recipes_db.route('/recipes/recent', methods=["GET"])
def get_recent_recipes():
    """
    List recipes created in the last 7 days, newest first.

    Auth: public
    Query: page, per_page
    Returns: 200: {recipes, total, pages, current_page, has_next, has_prev}
    """
    # Get pagination parameters from query string
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    per_page = min(per_page, 100)

    # Recipes posted from the last 7 days
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=7)

    pagination = Recipe.query.filter(
         Recipe.created_at >= cutoff_date,
    ).order_by(Recipe.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
         'recipes': [recipe.to_dict() for recipe in pagination.items],
         'total': pagination.total,
         'pages': pagination.pages,
         'current_page': page,
         'has_next': pagination.has_next,
         'has_prev': pagination.has_prev

    }), 200

@recipes_db.route('/recipes/suggest', methods=["GET"])
def get_recipe_suggestions():
     """
     Filter recipes by title only & PRE-FIX ONLY (case-insensitive).
     ['cookies' would not return 'Sugar Cookies']
     ['sugar' would return 'Sugar Cookies']

     Auth: public
     Query: Title recipe field
     Returns: 200: {recipes:[...]} title & id only
     """
     searchTerm = request.args.get('title')
     if not searchTerm: return jsonify({'recipes':[]}), 200
     n_recipes = 6

     stmt = db.select(Recipe.recipe_id, Recipe.title).filter(Recipe.title.ilike(f'{searchTerm.strip()}%')).limit(n_recipes)
     recipe_suggestions = db.session.execute(stmt).all()

     return jsonify({
          "recipes": [recipe._asdict() for recipe in recipe_suggestions]
     }), 200

### Just quick way to check RecipeIngredients was deleted alongside a recipe
@recipes_db.route('/recipeIng', methods=['GET'])
@login_required
def get_recipe_ing():
     # Get pagination parameters from query string
     page = request.args.get('page', 1, type=int)
     per_page = request.args.get('per_page', 10, type=int)

     # limit per_page to prevent excessive data retrieval
     per_page = min(per_page, 100)

     pagination = RecipeIngredient.query.order_by(RecipeIngredient.recipe_ingredient_id.desc()).paginate(
          page = page,
          per_page = per_page,
          error_out=False
          )

     return jsonify({
          'recipe_ingredients': [ing.to_dict() for ing in pagination.items],
          'total': pagination.total,
          'pages': pagination.pages,
          'current_page': page,
          'has_next': pagination.has_next,
          'has_prev': pagination.has_prev
     }), 200