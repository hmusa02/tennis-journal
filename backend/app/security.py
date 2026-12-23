import bcrypt


def hash_password(password: str) -> str:
    """Return a salted bcrypt hash of the password (at most 72 bytes, validated by the API)."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
