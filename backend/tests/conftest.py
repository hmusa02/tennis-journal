from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.database import get_db
from app.main import app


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


@pytest.fixture(scope="session")
def test_engine() -> Iterator[Engine]:
    engine = create_engine(settings.test_database_url, pool_pre_ping=True)
    yield engine
    engine.dispose()


@pytest.fixture
def client(test_engine: Engine) -> Iterator[TestClient]:
    test_session = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)

    def get_test_db() -> Iterator[Session]:
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = get_test_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
