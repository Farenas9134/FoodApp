import pytest

from datetime import datetime, timedelta, timezone

from app.extensions import db
from app.models import User

PREFIX = "/api"
USER = "test"
EMAIL = "test@test.com"
PASSWORD = "fluffy-bunny"

@pytest.fixture
def client(csrf_test_client):
    """Create a client with a CSRF token to test authorization"""
    return csrf_test_client

# ------- FUNCTIONS THAT ARE CALLED THROUGHOUT TESTS, NOT TESTS -------
def get_csrf(client):
    return client.get(f"{PREFIX}/csrf").json["csrf_token"]

def login(client, password=PASSWORD, remember=False, username=USER):
    return client.post(
        f"{PREFIX}/login",
        json={"username":username, "password": password, "remember": remember},
        headers={"X-CSRF-Token": get_csrf(client)},
    )

def set_cookies(response):
    return response.headers.getlist("Set-Cookie")

# --------- CSRF TESTS ---------
def test_post_with_missing_csrf_is_rejected(client):
    req = client.post(f"{PREFIX}/login", json={"username": "test", "password": "fluffy-bunny"})
    assert req.status_code == 400
    assert req.is_json

def test_login_sets_httponly_session_cookie(client):
    req = login(client)
    assert req.status_code == 200
    session_cookies = [c for c in set_cookies(req) if c.startswith("session=")]
    assert session_cookies and "HttpOnly" in session_cookies[0]

def test_remember_cookies_when_requested(client):
    # When client does not select "Remember Me"
    req = login(client, remember=False)
    assert not any(c.startswith("remember_token=") for c in set_cookies(req))

    # When client selects "Remember Me"
    client2 = client.application.test_client()
    req = login(client2, remember=True)
    assert any(c.startswith("remember_token=") for c in set_cookies(req))

def test_me_requires_login(client):
    assert client.get(f"{PREFIX}/me").status_code == 401
    assert client.get(f"{PREFIX}/me").is_json
    login(client)
    r = client.get(f"{PREFIX}/me")
    assert r.status_code == 200
    assert r.json["user"]["email"] == "test@test.com"


# def test_bad_credentials_look_identical(client):
#     wrong_password = login(client, password="nope")
#     no_user = login(client, username="ghost")
#     assert wrong_password.status_code == no_user.status_code == 401
#     assert wrong_password.json == no_user.json


# def test_login_rejects_non_string_input(client):
#     r = client.post("/login", json={"username": 123, "password": ["x"]},
#                     headers={"X-CSRF-Token": get_csrf(client)})
#     assert r.status_code == 400


# # ---------- LOGOUT TESTS ----------
# def test_logout_requires_post_and_ends_session(client):
#     login_resp = login(client)
#     assert client.get("/logout").status_code == 405

#     r = client.post("/logout", headers={"X-CSRF-Token": login_resp.json["csrf_token"]})
#     assert r.status_code == 200
#     assert client.get("/me").status_code == 401


# # ---------- PASSWORD RESET TESTS ----------
# def start_reset(client, monkeypatch, token="fixed-token"):
#     monkeypatch.setattr("secrets.token_urlsafe", lambda n: token)
#     return client.post("/forgot-password", json={"email": "test@test.com"},
#                        headers={"X-CSRF-Token": get_csrf(client)})


# def reset(client, token, password="new-password-1"):
#     return client.post("/reset-password", json={"token": token, "password": password},
#                        headers={"X-CSRF-Token": get_csrf(client)})


# def test_forgot_password_response_is_generic(client):
#     known = client.post("/forgot-password", json={"email": "test@test.com"},
#                         headers={"X-CSRF-Token": get_csrf(client)})
#     unknown = client.post("/forgot-password", json={"email": "nobody@example.com"},
#                           headers={"X-CSRF-Token": get_csrf(client)})
#     assert known.status_code == unknown.status_code == 200
#     assert known.json == unknown.json


# def test_reset_token_is_stored_hashed(client, monkeypatch):
#     start_reset(client, monkeypatch)
#     user = db.session.scalars(db.select(User).filter_by(name=USER)).first()
#     assert user.reset_token and user.reset_token != "fixed-token"


# def test_full_reset_flow(client, monkeypatch):
#     start_reset(client, monkeypatch)
#     assert reset(client, "wrong-token").status_code == 400
#     assert reset(client, "fixed-token").status_code == 200
#     assert reset(client, "fixed-token").status_code == 400          # single use
#     assert login(client, password="fluffy-bunny").status_code == 401  # old pw dead
#     assert login(client, password="new-password-1").status_code == 200


# def test_missing_token_is_rejected_cleanly(client):
#     r = client.post("/reset-password", json={"password": "new-password-1"},
#                     headers={"X-CSRF-Token": get_csrf(client)})
#     assert r.status_code == 400            # not a 500, not a match on NULL


# def test_expired_token_is_rejected(client, monkeypatch):
#     start_reset(client, monkeypatch)
#     user = db.session.scalars(db.select(User).filter_by(name="alice")).first()
#     user.reset_token_expires = datetime.now(timezone.utc) - timedelta(minutes=1)
#     db.session.commit()
#     assert reset(client, "fixed-token").status_code == 400
    
# def test_sign_up(test_client):
#     """
#     GIVEN data for a new User
#     WHEN a user wants to sign up
#     THEN a new User instance is created
#     """
#     data = {
#         "name": "manualUser",
#         "email": "testing@gmail.com",
#         "password": "passwordsrule"
#     }

#     response = test_client.post('/api/signup', json=data)

#     assert response.status_code == 201
#     assert "User created successfully" in response.json['message']

# # Set of Parametrized tests for no repeated code to test each individually
# @pytest.mark.parametrize("data, expected_status, expected_error", [
#     # Case 1: Missing email
#     ({"name":"test", "password":"pass"}, 400, "Missing required fields"),
#     # Case 2: Missing name
#     ({"email":"test@gmail.com", "password":"pass"}, 400, "Missing required fields"),
#     # Case 3: Missing password
#     ({"name":"test", "email":"pass@gmail.com"}, 400, "Missing required fields"),
#     # Case 4: Empty string values
#     ({"name":"", "password":"pass", "email":"email@gmail.com"}, 400, "Missing required fields"),
#     # Case 5: No data
#     ({}, 400, "Missing required fields"),
#     # Case 6: Empty string data
#     ("", 400, "Request body must be valid JSON"),
#     # Case 7: Wrong data type input
#     (67, 400, "Request body must be valid JSON")
# ])

# def test_sign_up_missing_fields_validation(test_client, data, expected_status, expected_error):
#     """
#     GIVEN missing user data fields
#     WHEN signing up as a user 
#     THEN throw an error for missing data
#     """
#     response = test_client.post('/api/signup', json=data)
    
#     assert response.status_code == expected_status
#     assert expected_error in response.json['error']

# def test_identical_email_on_signup(test_client):
#     """
#     GIVEN previously used email
#     WHEN signing up as a new user
#     THEN throw an error for email used
#     """
#     data = {
#         "name":"myEmail",
#         "email":"email@email.com",
#         "password":"pass"
#     }
#     test_client.post('/api/signup', json=data)
#     response = test_client.post('/api/signup', json=data)

#     assert response.status_code == 400
#     assert "Email attached to existing user" in response.json['error']

# def test_sign_in(test_client, make_user):
#     """
#     GIVEN correct user login info
#     WHEN signing in
#     THEN successfully log user in
#     """
#     # Don't need the 'name=' stuff, but there for explicit showing
#     make_user(name="LogMeIn", email="LogMe@In.com", password="LogMeIn")
#     data = {"email":"LogMe@In.com", "password":"LogMeIn"}

#     response = test_client.post('/api/login', json=data)

#     assert response.status_code == 200
#     assert "Successful login" in response.json['message']

# # Set of Parametrized tests for no repeated code to test each individually
# @pytest.mark.parametrize("data, expected_status, expected_error", [
#     # Case 1: Missing email
#     ({"password":"pass"}, 400, "Missing either email or password"),
#     # Case 2: Missing password
#     ({"email":"pass@gmail.com"}, 400, "Missing either email or password"),
#     # Case 3: Empty JSON
#     ({}, 400,"Missing either email or password"),
#     # Case 4: Non-JSON body
#     (67, 400, "Request body must be valid JSON"),
# ])

# def test_invalid_json_input_login(test_client, data, expected_status, expected_error):
#     """
#     GIVEN missing user data fields
#     WHEN logging in
#     THEN throw an error for missing data
#     """
#     response = test_client.post('/api/login', json=data)

#     assert response.status_code == expected_status
#     assert expected_error in response.json['error']

# def test_invalid_email_login(test_client):
#     """
#     GIVEN invalid user email
#     WHEN logging in
#     THEN throw error
#     """
#     data = {
#         "email":"doesnotexist@gmail.com",
#         "password":"DNE"
#     }

#     response = test_client.post('/api/login', json=data)

#     assert response.status_code == 400
#     assert 'Nonexisting user, please sign up first' in response.json['error']

# def test_invalid_password_login(test_client, make_user):
#     """
#     GIVEN invalid user password
#     WHEN logging in
#     THEN throw incorrect password error
#     """
#     make_user('LogMeIn', 'LogMeIn@gmail.com', 'LogMeIn')
#     data = {
#         "email":"LogMeIn@gmail.com",
#         "password":"WrongPassword"
#     }

#     response = test_client.post('/api/login', json=data)

#     assert response.status_code == 400
#     assert "Incorrect password, please try again" in response.json['error']

# def test_logout(test_client, make_user):
#     """
#     GIVEN logged in user credentials
#     WHEN accessing logout route
#     THEN successfully log user out
#     """
#     make_user()
#     login_info = {
#         "email":"easy@email.com",
#         "password":"easy"
#     }

#     login_response = test_client.post('/api/login', json=login_info)
#     assert login_response.status_code == 200

#     logout_response = test_client.get('/api/logout')

#     assert logout_response.status_code == 200
#     assert "Successful logout" in logout_response.json['message']

# Need Forgot-Password, Reset-Password tests