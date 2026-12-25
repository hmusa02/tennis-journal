from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import EXAMPLE_JWT_SECRET, Settings

ENV_EXAMPLE = Path(__file__).resolve().parents[1] / ".env.example"
SECRET = "a-random-looking-secret-of-40-characters"


@pytest.fixture(autouse=True)
def no_jwt_environment(monkeypatch):
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.delenv("JWT_EXPIRE_MINUTES", raising=False)


def make_settings(**values) -> Settings:
    """Settings from the given values only, ignoring backend/.env."""
    return Settings(_env_file=None, database_url="x", **values)


def test_jwt_secret_is_required():
    with pytest.raises(ValidationError, match="jwt_secret"):
        make_settings()


@pytest.mark.parametrize("secret", ["", "x" * 31])
def test_short_jwt_secret_is_refused(secret):
    with pytest.raises(ValidationError, match="at least 32"):
        make_settings(jwt_secret=secret)


def test_refused_jwt_secret_is_not_in_the_error():
    with pytest.raises(ValidationError) as error:
        make_settings(jwt_secret="too-short-secret")

    assert "too-short-secret" not in str(error.value)


def test_32_character_jwt_secret_is_accepted():
    assert make_settings(jwt_secret="x" * 32).jwt_secret.get_secret_value() == "x" * 32


def test_example_jwt_secret_is_refused_in_production_only():
    assert make_settings(jwt_secret=EXAMPLE_JWT_SECRET, app_env="development")
    assert make_settings(jwt_secret=SECRET, app_env="production")
    with pytest.raises(ValidationError, match="example value"):
        make_settings(jwt_secret=EXAMPLE_JWT_SECRET, app_env="production")


def test_env_example_uses_the_value_refused_in_production():
    assert f"JWT_SECRET={EXAMPLE_JWT_SECRET}\n" in ENV_EXAMPLE.read_text()


def test_tokens_last_seven_days_by_default():
    assert make_settings(jwt_secret=SECRET).jwt_expire_minutes == 7 * 24 * 60


@pytest.mark.parametrize("minutes", [0, -1])
def test_expiry_must_be_positive(minutes):
    with pytest.raises(ValidationError, match="greater than 0"):
        make_settings(jwt_secret=SECRET, jwt_expire_minutes=minutes)
