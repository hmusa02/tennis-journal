import bcrypt
import pytest

from app.security import hash_password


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
    # 72 characters but 144 bytes in UTF-8; phase 3 must validate the byte length.
    with pytest.raises(ValueError, match="72 bytes"):
        hash_password("č" * 72)
