"""
Script used to include category ids that serve as foreign keys to reference the FoodCategory table
"""

from app.models import Ingredient, FoodCategory
from app import create_app
from app.models import db

category_mapping = {
    1: [],
    2: ['yellow onion', 'red bell pepper', 'garlic', 'green onions'],
    3: [],
    4: ['flour tortilla wraps'],
    5: ['eggs', 'boneless & skinless chicken breast', 'boneless chicken breast', 'egg + 1 egg yolk', 'ground pork'],
    6: ['unsalted butter', 'butter', 'unsweetened heavy whipping cream', 'cream cheese', 'parmesan cheese', 'mozzarella cheese', 'high quality unsalted butter'],
    7: [],
    8: ['sesame seeds'],
    9: ['parsley'],
    10: ['fine sea salt', 'flaky sea salt', 'smoked paprika', 'cayenne pepper', 'black pepper', 'salt', 'garlic powder', 'onion powder', 'paprika powder', 'cumin powder', 'red chili flakes', 'kosher salt', 'fresh ginger', 'chili crisp'],
    11: ['light cooking oil spray', 'oil', 'sesame oil', 'avocado oil'],
    12: ['light mayonnaise', 'low sugar ketchup', 'worcestershire sauce', 'oyster sauce', 'soy sauce', 'rice vinegar'],
    13: ['all-purpose flour', 'bread flour', 'baking soda', 'baking powder', 'vanilla extract', 'semisweet chocolate chips', 'semisweet chocolate baking wafers', 'potato starch', 'plain flour', 'vanilla bean paste', 'cornstarch', 'semi-sweet chocolate chips', 'milk chocolate'],
    14: ['granulated sugar', 'dark brown sugar', 'honey'],
    15: [],
    16: ['sparkling water'],
    17: ['carisma potatoes', 'lemon juice', 'tip', 'dumpling wrappers', 'chicken broth', 'for topping']
}

def main():
    app = create_app()

    with app.app_context():
        for cat_id, ingredient_names in category_mapping.items():

            category = FoodCategory.query.filter_by(
                id=cat_id
            ).first()

            ingredients = Ingredient.query.filter(
                Ingredient.name.in_(ingredient_names)
            ).all()

            for ingredient in ingredients:
                ingredient.category_id = category.id

        db.session.commit()

if __name__ == "__main__":
    main()