import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User

JWT_ALGORITHM = "HS256"

# Answers 401 "Not authenticated" itself when there is no bearer token.
bearer_token = HTTPBearer()

reminder_api_key = APIKeyHeader(name="X-API-Key", auto_error=False)


def hash_password(password: str) -> str:
    """Return a salted bcrypt hash of the password (at most 72 bytes, validated by the API)."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    """Check a password against its hash. One that could never be hashed is just wrong."""
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:  # over 72 bytes, or not encodable as UTF-8
        return False


def create_access_token(user_id: int) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    return jwt.encode(
        {"sub": str(user_id), "exp": expires_at},
        settings.jwt_secret.get_secret_value(),
        algorithm=JWT_ALGORITHM,
    )


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"}
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_token),
    db: Session = Depends(get_db),
) -> User:
    """The user the bearer token belongs to, or 401. Every protected endpoint depends on it."""
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret.get_secret_value(),
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        user = db.get(User, int(payload["sub"]))
    except (jwt.InvalidTokenError, ValueError) as error:
        raise unauthorized("Invalid or expired token") from error
    if user is None:
        raise unauthorized("Invalid or expired token")
    return user


def require_reminder_key(api_key: str | None = Depends(reminder_api_key)) -> None:
    """401 unless X-API-Key is REMINDER_API_KEY. Without a key on the server, always 401."""
    expected = settings.reminder_api_key.get_secret_value()
    # Compared as bytes, because compare_digest refuses strings that are not ASCII.
    if not expected or not secrets.compare_digest((api_key or "").encode(), expected.encode()):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Invalid or missing API key",
            headers={"WWW-Authenticate": "APIKey"},
        )
