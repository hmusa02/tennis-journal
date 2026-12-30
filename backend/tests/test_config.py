from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import EXAMPLE_JWT_SECRET, Settings

ENV_EXAMPLE = Path(__file__).resolve().parents[1] / ".env.example"
SECRET = "a-random-looking-secret-of-40-characters"


@pytest.fixture(autouse=True)
def no_settings_environment(monkeypatch):
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.delenv("JWT_EXPIRE_MINUTES", raising=False)
    monkeypatch.delenv("REMINDER_API_KEY", raising=False)
    monkeypatch.delenv("APP_TIMEZONE", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    monkeypatch.delenv("ASK_DAILY_LIMIT", raising=False)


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


def test_reminders_are_off_by_default():
    assert make_settings(jwt_secret=SECRET).reminder_api_key.get_secret_value() == ""
    assert "\nREMINDER_API_KEY=\n" in ENV_EXAMPLE.read_text()


@pytest.mark.parametrize("key", ["", "x" * 32])
def test_empty_or_long_reminder_key_is_accepted(key):
    settings = make_settings(jwt_secret=SECRET, reminder_api_key=key)

    assert settings.reminder_api_key.get_secret_value() == key


def test_short_reminder_key_is_refused_without_showing_it():
    key = "too-short-reminder-key-of-31-ch"
    assert len(key) == 31

    with pytest.raises(ValidationError, match="at least 32") as error:
        make_settings(jwt_secret=SECRET, reminder_api_key=key)

    assert key not in str(error.value)


def test_timezone_is_sarajevo_by_default():
    assert make_settings(jwt_secret=SECRET).app_timezone.key == "Europe/Sarajevo"


@pytest.mark.parametrize("timezone", ["", "Europe/Atlantis", "../etc/passwd"])
def test_unknown_timezone_is_refused(timezone):
    with pytest.raises(ValidationError, match="app_timezone"):
        make_settings(jwt_secret=SECRET, app_timezone=timezone)


def test_anthropic_key_is_optional_and_empty_in_the_example():
    settings = make_settings(jwt_secret=SECRET)

    assert settings.anthropic_api_key.get_secret_value() == ""
    assert settings.anthropic_model == "claude-haiku-5-5"
    assert "\nANTHROPIC_API_KEY=\n" in ENV_EXAMPLE.read_text()


def test_anthropic_key_is_hidden_when_printed():
    settings = make_settings(jwt_secret=SECRET, anthropic_api_key="fake-anthropic-key")

    assert "fake-anthropic-key" not in f"{settings} {settings!r}"


def test_daily_question_limit():
    assert make_settings(jwt_secret=SECRET).ask_daily_limit == 20
    with pytest.raises(ValidationError, match="greater than 0"):
        make_settings(jwt_secret=SECRET, ask_daily_limit=0)
