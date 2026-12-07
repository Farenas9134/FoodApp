# Guide
# https://testdriven.io/blog/flask-pytest/

# How to Run
# Use 'python -m pytest' to run all test_* files in BackEnd directory
# Use 'python -m pytest --cov=app' to see the % of code actually ran when running tests

# CHANGES TO HOW APP IS BUILT
# Need to create an app that does not enforce CSRF to test routes that don't need tokens
# as well as an app that does enforce CSRF to test routes/features that need protection given 
# by CSRF

import os
import pytest

from app import create_app
from app.extensions import db
from app.models import User
from werkzeug.security import generate_password_hash
from flask import g

BASE_CONFIG = {
    "TESTING": True,
    "SECRET_KEY": "test-secret-key",
    # Runs purely in RAM
    "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
}

def _build_app(**overrides):
    """Creates a fresh Flask app and isolated in-memory DB for each test"""
    flask_app = create_app({**BASE_CONFIG, **overrides})

    # Tests share one app context, so we need to remove stale cached CSRF token
    if overrides.get("WTF_CSRF_ENABLED"):
        @flask_app.before_request
        def _clear_cached_csrf():
            g.pop("csrf_token", None)
    
    with flask_app.app_context():
        db.create_all()
        # Test user
        db.session.add(User(
            name="test", email="test@test.com",
            password=generate_password_hash("fluffy-bunny")
        ))
        db.session.commit()
        yield flask_app
        db.session.remove()
        db.drop_all()

@pytest.fixture(scope="function")
def app():
    """Creates an app with CSRF tokens off that are used for route testing"""
    yield from _build_app(WTF_CSRF_ENABLED=False)

@pytest.fixture(scope="function")
def csrf_app():
    """Creates an app with CSRF tokens for testing features that need protection"""
    yield from _build_app(WTF_CSRF_ENABLED=True)

@pytest.fixture
def test_client(app):
    """Returns test_client bound to the shared testing app"""
    return app.test_client()

@pytest.fixture
def csrf_test_client(csrf_app):
    """Returns test_client with CSRF token bound to the testing app"""
    return csrf_app.test_client()

@pytest.fixture()
def make_user():
    """Function-scoped factory so users exist for duration of current test"""
    def _make_user(name='user', email='easy@email.com', password = 'easy'):
        user = User(name=name, email=email)
        user.set_password(password)
        # Populates defaults like user_id and is_admin
        db.session.add(user)
        db.session.flush()

        return user
    return _make_user

@pytest.fixture()
def make_recipe(test_client, make_user):
    """Submits a recipe to recipe route and adds to DB"""
    def _make_recipe(
        title='Cookies',
        source_url='test.com',
        source_platform='Test',
        instructions= ['Step 1: Make cookies', 'Step 2: Eat cookies'],
        image_url= 'test.com',
        tags= 'test',
        created_by='Pytest',
        recipe_ingredients= [
            '1 cup salted butter softened',
            '1 cup granulated sugar',
            '1 cup light brown sugar, packed testing the comments functionality',
            '2 teaspoons pure vanilla extract',
            '2 large, eggs',
            '3 cups all-purpose flour',
            '1 teaspoon baking soda',
            '½ teaspoon baking powder',
            '1 teaspoon sea salt optional',
            '2 cups chocolate chips (12 oz)'
        ],
        user_email = "easy2@gmail.com",
        nutrients = {'calories': '850 Calories', 'fatContent': '22 g', 'saturatedFatContent': '7 g',
                      'transFatContent': '0 g', 'cholesterolContent': '50 mg', 'sodiumContent': '70 mg', 
                      'carbohydrateContent': '15 g', 'fiberContent': '7 g', 'sugarContent': '21 g', 'proteinContent': '67 g'},
        description = 'Yummy cookies',
        total_time = 65,
        category = 'Dessert',
        rating = 4.2,
        servings = '3 servings'
    ):
        make_user(email=user_email, password="easy")
        login_info = {"email":user_email, "password":"easy"}
        test_client.post('/api/login', json=login_info)

        recipe_data = {
            'title':title,
            'source_url':source_url,
            'source_platform': source_platform,
            'instructions': instructions,
            'image_url': image_url,
            'tags': tags,
            'created_by': created_by,
            'recipe_ingredients': recipe_ingredients,
            'nutrients': nutrients,
            'description': description,
            'total_time': total_time,
            'category': category,
            'rating': rating,
            'servings': servings
        }

        response = test_client.post('/api/recipes', json=recipe_data)
        return response
    return _make_recipe

@pytest.fixture()
def make_and_add_user_pantry(test_client, make_recipe):
    """Calls make_recipe() and adds first 5 ingredients into pantry. Email is pantry@gmail.com"""
    def _make_and_add_user_pantry():
        make_recipe(user_email='pantry@gmail.com')

        data = {
            'ingredients':[1,2,3,4,5]
        }
        res = test_client.post('/api/pantry', json=data)
        return res
    return _make_and_add_user_pantry
