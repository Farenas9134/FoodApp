from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user, logout_user
from datetime import datetime, timezone, timedelta
import sqlalchemy as sa

from ..models import Recipe, User, SavedRecipes, Relationships
from ..extensions import db
from ..utils.decorators import admin_required

user_bp = Blueprint('user', __name__)

@user_bp.route('/user')
@login_required
def get_user():
    """Greet user. Prob delete"""
    return jsonify({
        'message':f'hello {current_user.name}! Your id is {current_user.user_id}'
    }), 200

@user_bp.route('/user/created-recipes', methods=['GET'])
@login_required
def get_user_created_recipes():
    """
    List the user's created recipes, most recently created first.

    Auth: login required
    Query: page, per_page
    Returns: 200: {saved_recipes, total, pages, current_page, has_next, has_prev}
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    per_page = min(per_page, 100)

    pagination = (
        Recipe.query
        .filter(Recipe.submitted_by == current_user.user_id)
        .order_by(Recipe.created_at.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )

    recipes = [recipe.to_dict() for recipe in pagination.items]

    return jsonify({
        'created_recipes' : recipes,
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': pagination.page,
        'has_next': pagination.has_next,
        'has_prev': pagination.has_prev
    }), 200

@user_bp.route('/user/saved-recipes', methods=['GET'])
@login_required
def get_user_saved_recipes():
    """
    List the user's saved recipes, most recently saved first.

    Auth: login required
    Query: page, per_page
    Returns: 200: {saved_recipes, total, pages, current_page, has_next, has_prev}
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    per_page = min(per_page, 100)

    # Join Recipe and SavedRecipes, filtering by the current logged-in user
    pagination = (
        Recipe.query.join(SavedRecipes, Recipe.recipe_id == SavedRecipes.recipe_id)
        .filter(SavedRecipes.user_id == current_user.user_id)
        .order_by(SavedRecipes.saved_at.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )

    recipes = [recipe.to_dict() for recipe in pagination.items]

    return jsonify({
        'saved_recipes' : recipes,
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': pagination.page,
        'has_next': pagination.has_next,
        'has_prev': pagination.has_prev
    }), 200

@user_bp.route('/user/recipes/<recipe_id>', methods=['POST'])
@login_required
def save_recipe(recipe_id):
    """
    Save a recipe to the user's collection.

    Auth: login required
    Returns: 201: {message, recipe_saved}
    Errors: 404: recipe not found
    """
    recipe = Recipe.query.get_or_404(recipe_id, "error: Recipe does not exist!")

    # Check if already saved
    existing = SavedRecipes.query.filter_by(
        user_id=current_user.user_id, 
        recipe_id=recipe_id
    ).first()

    if existing:
        return jsonify({
            'message': 'Recipe already saved'
        }), 400
    
    saved_recipe = SavedRecipes(user_id=current_user.user_id, recipe_id=recipe_id)
    db.session.add(saved_recipe)
    db.session.commit()

    return jsonify({
        'message': 'success',
        'recipe_saved': f'{recipe.title} successfully saved to users recipes'
    }), 201

@user_bp.route('/user/recipes/<recipe_id>', methods=['DELETE'])
@login_required
def unsave_recipe(recipe_id):
    """
    Remove a recipe from the user's saved list.

    Auth: login required
    Returns: 200: {message}
    Errors: 404: recipe was not saved; 500: unexpected error
    """
    saved_recipe = SavedRecipes.query.filter_by(user_id=current_user.user_id, recipe_id=recipe_id).first()

    if not saved_recipe:
        return jsonify({'error': 'Recipe not previously saved, cannot unsave.', "details":"Refer to documentation for proper usage"}), 404
    
    try:
        db.session.delete(saved_recipe)
        db.session.commit()
        return jsonify({'message': 'Recipe unsaved successfully'}), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e), "details":"Refer to documentation for proper usage"}), 500

@user_bp.route('/user', methods=['DELETE'])
@login_required
def delete_user_profile():
    """
    Delete the account, its saved recipes, and recipes it submitted, then log out.

    Auth: login required
    Returns: 200: {message}
    Errors: 500: unexpected error (rolled back)
    """
    user_id = current_user.user_id

    try:
        # grab and delete attached saved recipes and submitted recipes
        # .delete() bulk deletion
        SavedRecipes.query.filter_by(user_id=user_id).delete(synchronize_session=False)
        Recipe.query.filter_by(submitted_by=user_id).delete(synchronize_session=False)
        
        # delete user
        db.session.delete(current_user)
        db.session.commit()

        # Clear session / logout user
        logout_user()

        return jsonify({
            'message': 'Successfully deleted user and attached recipes!'
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e), "details":"Refer to documentation for proper usage"}), 500

@user_bp.route('/user/follow/<user_id>', methods=['POST'])
@login_required
def follow_user(user_id):
    """
    Follow another user.

    Auth: login required
    Returns: 201: {message}
    Errors: 400: cannot follow yourself; 404: user not found
    """
    user = db.session.scalar(sa.select(User).where(User.user_id == user_id))
    if user is None:
        return jsonify({'error': f'User id {user_id} not found.', "details":"Refer to documentation for proper usage"}), 404

    if user == current_user:
        return jsonify({'error': 'You cannot follow yourself!', "details":"Refer to documentation for proper usage"}), 400

    current_user.follow(user)
    db.session.commit()

    return jsonify({'message': f'You have successfully followed {user.name}'}), 201

@user_bp.route('/user/unfollow/<user_id>', methods=['DELETE'])
@login_required
def unfollow_user(user_id):
    """
    Unfollow a user.

    Auth: login required
    Returns: {message}
    Errors: 400: cannot unfollow yourself; 404: user not found
    """
    user = db.session.scalar(sa.select(User).where(User.user_id == user_id))
    if user is None:
        return jsonify({'error': f'User id {user_id} not found.', "details":"Refer to documentation for proper usage"}), 404

    if user == current_user:
        return jsonify({'error': 'You cannot unfollow yourself!', "details":"Refer to documentation for proper usage"}), 400

    current_user.unfollow(user)
    db.session.commit()

    return jsonify({'message': f'You have successfully unfollowed {user.name}'}), 200

@user_bp.route('/user/followers', methods=['GET'])
@login_required
def get_user_followers():
    """
    List users who follow the current user, newest first.

    Auth: login required
    Query: page, per_page
    Returns: 200: {followers: [{user_id, name, email}], ...pagination}
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    per_page = min(per_page, 100)

    # Generates SQL select construct from the instance relationship
    stmt = current_user.followers.select().order_by(Relationships.followed_at.desc())

    pagination = db.paginate(
        stmt, page=page, per_page=per_page, error_out=False
    )  

    followers_data = []
    for user in pagination.items:
        followers_data.append({
            'user_id': user.user_id,
            'name': user.name,
            'email': user.email
        })
    
    return jsonify({
        'followers' : followers_data,
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': pagination.page,
        'has_next': pagination.has_next,
        'has_prev': pagination.has_prev
    }), 200

@user_bp.route('/user/followings', methods=['GET'])
@login_required
def get_user_followings():
    """
    List users the current user follows, newest first.

    Auth: login required
    Query: page, per_page
    Returns: 200: {following: [{user_id, name, email}], ...pagination stuff}
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    per_page = min(per_page, 100)

    # Generates SQL select construct from the instance relationship
    stmt = current_user.following.select().order_by(Relationships.followed_at.desc())

    pagination = db.paginate(
        stmt, page=page, per_page=per_page, error_out=False
    )  

    following_data = []
    for user in pagination.items:
        following_data.append({
            'user_id': user.user_id,
            'name': user.name,
            'email': user.email
        })
    
    return jsonify({
        'followings' : following_data,
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': pagination.page,
        'has_next': pagination.has_next,
        'has_prev': pagination.has_prev
    }), 200

@user_bp.route('/user/saved-recipe-ids', methods=['GET'])
@login_required
def get_user_saved_recipe_ids():
    """
    Return all recipe_ids saved by the logged-in user.

    Auth: login required
    Returns: 200: {saved_ids: number[]}
    """
    stmt = db.select(SavedRecipes.recipe_id).where(
        SavedRecipes.user_id == current_user.user_id
    )
    saved_ids = db.session.scalars(stmt).all()

    return jsonify({
        'saved_ids': saved_ids
    }), 200

# TESTING ROUTE ONLY
@user_bp.route('/all-users', methods=['GET'])
@login_required
@admin_required
def get_all_users():
    """
    Testing route: list every user with follower/following counts.

    Auth: admin only
    Returns: 200: {count, users}
    """
    all_users = db.session.scalars(sa.select(User)).all()

    user_list = []
    for user in all_users:
        user_list.append({
            'user_id': user.user_id,
            'name': user.name,
            'email': user.email,
            'followers_count': user.followers_count(),
            'following_count': user.following_count()
        })

    return jsonify({
            'count': len(user_list),
            'users': user_list
        }), 200