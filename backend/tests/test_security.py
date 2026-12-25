from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
import pytest

from app.config import settings
from app.security import create_access_token, hash_password, verify_password


def test_hash_verifies_with_bcrypt():
    hashed = hash_password("tennis-demo")

    assert bcrypt.checkpw(b"tennis-demo", hashed.encode())
    assert not bcrypt.checkpw(b"wrong-password", hashed.encode())


def test_hash_does_not_contain_the_password():
    hashed = hash_password("tennis-demo")

    assert "tennis-demo" not in hashed
    assert hashed.startswith("$2b$")


def test_same_password_gets_a_different_salt_each_time():
    assert hash_password("tennis-demo") != hash_password("tennis-demo")


def test_hash_fits_the_password_hash_column():
    assert len(hash_password("x" * 72)) <= 255


def test_password_over_72_bytes_is_refused_not_truncated():
    # 72 characters but 144 bytes in UTF-8; the register schema validates the byte length.
    with pytest.raises(ValueError, match="72 bytes"):
        hash_password("č" * 72)


def test_verify_password_accepts_only_the_right_password():
    hashed = hash_password("tennis-demo")

    assert verify_password("tennis-demo", hashed) is True
    assert verify_password("Tennis-demo", hashed) is False
    assert verify_password("", hashed) is False


@pytest.mark.parametrize("password", ["x" * 73, "č" * 37, "\ud800abcdefgh"])
def test_verify_password_returns_false_for_a_password_bcrypt_cannot_hash(password):
    assert verify_password(password, hash_password("x" * 72)) is False


def test_access_token_holds_the_user_id_and_the_configured_expiry():
    before = datetime.now(timezone.utc).replace(microsecond=0)

    token = create_access_token(42)

    payload = jwt.decode(token, settings.jwt_secret.get_secret_value(), algorithms=["HS256"])
    lifetime = datetime.fromtimestamp(payload["exp"], timezone.utc) - before
    assert payload.keys() == {"sub", "exp"}
    assert payload["sub"] == "42"
    assert timedelta(0) <= lifetime - timedelta(minutes=settings.jwt_expire_minutes) <= timedelta(seconds=5)
