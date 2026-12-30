from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.database import get_db
from app.main import app
from app.models import User
from app.security import create_access_token, hash_password

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"

USER_PASSWORD = "forehand-winner"

APPLICATION_TABLES = ("match_tags", "matches", "tags", "courts", "opponents", "users")


def check_test_database_url(database_url: str, test_database_url: str | None) -> str:
    """Return the test database URL, or fail if it could touch the dev database."""
    if not test_database_url:
        raise ValueError("TEST_DATABASE_URL is not set; refusing to run tests.")
    if test_database_url == database_url:
        raise ValueError("TEST_DATABASE_URL equals DATABASE_URL; refusing to run tests.")
    return test_database_url


def pytest_configure(config: pytest.Config) -> None:
    try:
        check_test_database_url(settings.database_url, settings.test_database_url)
    except ValueError as error:
        raise pytest.UsageError(str(error)) from error


def alembic_config() -> Config:
    """Alembic config pointed at the test database instead of DATABASE_URL."""
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", settings.test_database_url.replace("%", "%%"))
    return config


@pytest.fixture(autouse=True)
def no_anthropic_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """No test can call the real Claude API, even with a real key in backend/.env."""
    monkeypatch.setattr(settings, "anthropic_api_key", SecretStr(""))


@pytest.fixture(scope="session")
def test_engine() -> Iterator[Engine]:
    engine = create_engine(settings.test_database_url, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def migrated_test_database(test_engine: Engine) -> None:
    command.upgrade(alembic_config(), "head")


@pytest.fixture(autouse=True)
def empty_tables(test_engine: Engine, migrated_test_database: None) -> None:
    """Every test starts with empty application tables."""
    with test_engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {', '.join(APPLICATION_TABLES)} RESTART IDENTITY CASCADE"))


@pytest.fixture(scope="session")
def test_session_factory(test_engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)


@pytest.fixture
def db(test_session_factory: sessionmaker[Session]) -> Iterator[Session]:
    session = test_session_factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def client(test_session_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    def get_test_db() -> Iterator[Session]:
        session = test_session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = get_test_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def user_password_hash() -> str:
    """Hashed once per session, because bcrypt is slow on purpose."""
    return hash_password(USER_PASSWORD)


@pytest.fixture
def user(db: Session, user_password_hash: str) -> User:
    user = User(email="ana@example.com", password_hash=user_password_hash)
    db.add(user)
    db.commit()
    return user


@pytest.fixture
def other_user(db: Session, user_password_hash: str) -> User:
    """A second user, for checking that nobody sees another user's data."""
    other_user = User(email="marko@example.com", password_hash=user_password_hash)
    db.add(other_user)
    db.commit()
    return other_user


def bearer_headers(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
def auth_headers(user: User) -> dict[str, str]:
    return bearer_headers(user)


@pytest.fixture
def other_auth_headers(other_user: User) -> dict[str, str]:
    return bearer_headers(other_user)
