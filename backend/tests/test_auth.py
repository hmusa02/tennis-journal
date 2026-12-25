from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import func, select

from app.config import settings
from app.main import app
from app.models import User
from app.security import create_access_token, verify_password
from tests.conftest import USER_PASSWORD

PUBLIC_OPERATIONS = {
    ("get", "/api/health"),
    ("post", "/api/auth/register"),
    ("post", "/api/auth/login"),
}


def register(client, email="new@example.com", password="tennis-demo"):
    return client.post("/api/auth/register", json={"email": email, "password": password})


def login(client, email="ana@example.com", password=USER_PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def get_me(client, token):
    return client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})


def sign(payload, secret=None, algorithm="HS256") -> str:
    return jwt.encode(payload, secret or settings.jwt_secret.get_secret_value(), algorithm)


def in_minutes(minutes: int) -> datetime:
    return datetime.now(timezone.utc) + timedelta(minutes=minutes)


def assert_unauthorized(response, detail):
    assert response.status_code == 401
    assert response.json() == {"detail": detail}
    assert response.headers["www-authenticate"] == "Bearer"


# Register


def test_register_returns_the_user_without_the_password(client, db):
    response = register(client)

    user = db.scalar(select(User))
    assert response.status_code == 201
    assert response.json().keys() == {"id", "email", "created_at"}
    assert response.json()["id"] == user.id
    assert response.json()["email"] == "new@example.com"


def test_register_stores_a_bcrypt_hash(client, db):
    register(client, password="tennis-demo")

    password_hash = db.scalar(select(User.password_hash))
    assert password_hash.startswith("$2b$")
    assert verify_password("tennis-demo", password_hash)


def test_register_stores_the_email_trimmed_and_lowercase(client, db):
    response = register(client, email="  New.Player@Example.COM ")

    assert response.json()["email"] == "new.player@example.com"
    assert db.scalar(select(User.email)) == "new.player@example.com"


def test_register_does_not_trim_the_password(client):
    register(client, password="  spaces  ")

    assert login(client, "new@example.com", "  spaces  ").status_code == 200
    assert login(client, "new@example.com", "spaces").status_code == 401


@pytest.mark.parametrize("email", ["ana@example.com", "ANA@Example.com", " ana@example.com "])
def test_register_with_a_taken_email_returns_409(client, db, user, email):
    response = register(client, email=email)

    assert response.status_code == 409
    assert response.json() == {"detail": "Email already registered"}
    assert db.scalar(select(func.count()).select_from(User)) == 1


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"email": "new@example.com"},
        {"password": "tennis-demo"},
        {"email": "not-an-email", "password": "tennis-demo"},
        {"email": "", "password": "tennis-demo"},
        {"email": "new@example.com", "password": None},
    ],
)
def test_register_with_an_invalid_body_returns_422(client, db, body):
    assert client.post("/api/auth/register", json=body).status_code == 422
    assert db.scalar(select(User)) is None


@pytest.mark.parametrize("password", ["a" * 8, "a" * 72, "č" * 8, "č" * 36, "🎾" * 18])
def test_password_of_8_characters_to_72_bytes_is_accepted(client, password):
    assert register(client, password=password).status_code == 201
    assert login(client, "new@example.com", password).status_code == 200


@pytest.mark.parametrize("password", ["", "a" * 7, "č" * 7, "🎾" * 7])
def test_password_under_8_characters_is_refused(client, password):
    response = register(client, password=password)

    assert response.status_code == 422
    assert response.json()["detail"][0]["msg"] == "Password must be at least 8 characters"


@pytest.mark.parametrize("password", ["a" * 73, "č" * 37, "🎾" * 19])
def test_password_over_72_bytes_is_refused(client, password):
    response = register(client, password=password)

    assert response.status_code == 422
    assert response.json()["detail"][0]["msg"].startswith("Password must be at most 72 bytes")


@pytest.mark.parametrize(
    "body",
    [
        {"email": "new@example.com", "password": "s3cret!"},
        {"email": "not-an-email", "password": "s3cret!-long-enough"},
        {"password": "s3cret!-long-enough"},
    ],
)
def test_validation_errors_do_not_repeat_the_password(client, body):
    response = client.post("/api/auth/register", json=body)

    assert response.status_code == 422
    assert "s3cret!" not in response.text


def test_password_that_is_not_valid_unicode(client, user):
    def post(path):
        return client.post(
            path,
            content=b'{"email": "ana@example.com", "password": "\\ud800abcdefgh"}',
            headers={"Content-Type": "application/json"},
        )

    assert post("/api/auth/register").status_code == 422
    assert post("/api/auth/login").status_code == 401


# Login


def test_login_returns_a_token_that_works(client, user):
    response = login(client)

    assert response.status_code == 200
    assert response.json().keys() == {"access_token", "token_type"}
    assert response.json()["token_type"] == "bearer"
    assert get_me(client, response.json()["access_token"]).json()["id"] == user.id


def test_login_ignores_email_case_and_spaces(client, user):
    assert login(client, email=" ANA@Example.com ").status_code == 200


def test_wrong_password_and_unknown_email_give_the_same_401(client, user):
    assert_unauthorized(login(client, password="wrong-password"), "Invalid email or password")
    assert_unauthorized(login(client, email="nobody@example.com"), "Invalid email or password")


@pytest.mark.parametrize("password", ["", "short", "a" * 73, "č" * 37])
def test_login_with_a_password_that_breaks_the_rules_is_just_wrong(client, user, password):
    assert_unauthorized(login(client, password=password), "Invalid email or password")


@pytest.mark.parametrize("body", [{}, {"email": "ana@example.com"}, {"password": "tennis-demo"}])
def test_login_with_a_missing_field_returns_422(client, body):
    assert client.post("/api/auth/login", json=body).status_code == 422


# Protected endpoints


def test_me_returns_the_user_of_the_token(client, db, user, auth_headers):
    db.add(User(email="marko@example.com", password_hash="x"))
    db.commit()

    response = client.get("/api/auth/me", headers=auth_headers)

    assert response.status_code == 200
    assert response.json().keys() == {"id", "email", "created_at"}
    assert response.json()["email"] == "ana@example.com"


@pytest.mark.parametrize("header", [None, "", "Bearer", "Basic YW5hOnB3"])
def test_missing_bearer_token_returns_401(client, header):
    headers = {} if header is None else {"Authorization": header}

    assert_unauthorized(client.get("/api/auth/me", headers=headers), "Not authenticated")


@pytest.mark.parametrize(
    "make_token",
    [
        pytest.param(lambda sub: "not-a-jwt", id="malformed"),
        pytest.param(lambda sub: sign({"sub": sub, "exp": in_minutes(5)}, "x" * 40), id="wrong-secret"),
        pytest.param(lambda sub: sign({"sub": sub, "exp": in_minutes(-1)}), id="expired"),
        pytest.param(
            lambda sub: jwt.encode({"sub": sub, "exp": in_minutes(5)}, None, "none"), id="unsigned"
        ),
        pytest.param(
            lambda sub: sign({"sub": sub, "exp": in_minutes(5)}, algorithm="HS384"),
            id="other-algorithm",
            marks=pytest.mark.filterwarnings("ignore::jwt.InsecureKeyLengthWarning"),
        ),
        pytest.param(lambda sub: sign({"sub": sub}), id="no-exp"),
        pytest.param(lambda sub: sign({"exp": in_minutes(5)}), id="no-sub"),
        pytest.param(lambda sub: sign({"sub": "ana", "exp": in_minutes(5)}), id="sub-not-a-number"),
    ],
)
def test_invalid_token_returns_401(client, user, make_token):
    assert_unauthorized(get_me(client, make_token(str(user.id))), "Invalid or expired token")


def test_token_of_a_deleted_user_returns_401(client, db, user):
    token = create_access_token(user.id)
    db.delete(user)
    db.commit()

    assert_unauthorized(get_me(client, token), "Invalid or expired token")


def test_every_other_endpoint_needs_a_token(client):
    """Also covers endpoints added by later phases, through the OpenAPI schema."""
    operations = {
        (method, path) for path, methods in app.openapi()["paths"].items() for method in methods
    }

    assert PUBLIC_OPERATIONS <= operations
    assert ("get", "/api/auth/me") in operations
    for method, path in operations - PUBLIC_OPERATIONS:
        response = client.request(method, path.replace("{", "").replace("}", ""))
        assert response.status_code == 401, f"{method} {path} is open"
