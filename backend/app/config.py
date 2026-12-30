from functools import cached_property
from zoneinfo import ZoneInfo

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The public value in .env.example. Anyone could sign tokens with it.
EXAMPLE_JWT_SECRET = "change-me-to-a-long-random-string"
REMINDER_API_KEY_MIN_CHARACTERS = 32


class Settings(BaseSettings):
    """Application settings, read from environment variables and backend/.env."""

    # Errors hide the input, so a refused JWT_SECRET never ends up in a log.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    app_env: str = "development"
    database_url: str
    test_database_url: str | None = None
    cors_origins: str = "http://localhost:5173"
    jwt_secret: SecretStr = Field(min_length=32)
    jwt_expire_minutes: int = Field(default=60 * 24 * 7, gt=0)
    # Empty turns the reminder endpoint off.
    reminder_api_key: SecretStr = SecretStr("")
    app_timezone: ZoneInfo = ZoneInfo("Europe/Sarajevo")
    # Empty turns only the questions about the journal off.
    anthropic_api_key: SecretStr = SecretStr("")
    anthropic_model: str = "claude-haiku-5-5"
    ask_daily_limit: int = Field(default=20, gt=0)

    @field_validator("cors_origins")
    @classmethod
    def refuse_wildcard_origin(cls, value: str) -> str:
        if "*" in value:
            raise ValueError("CORS_ORIGINS must list explicit origins, never '*'")
        return value

    @field_validator("reminder_api_key")
    @classmethod
    def refuse_short_reminder_key(cls, value: SecretStr) -> SecretStr:
        if 0 < len(value.get_secret_value()) < REMINDER_API_KEY_MIN_CHARACTERS:
            raise ValueError(
                f"REMINDER_API_KEY needs at least {REMINDER_API_KEY_MIN_CHARACTERS} characters, "
                "or leave it empty to turn reminders off"
            )
        return value

    @model_validator(mode="after")
    def refuse_example_secret_in_production(self) -> "Settings":
        if self.app_env == "production" and self.jwt_secret.get_secret_value() == EXAMPLE_JWT_SECRET:
            raise ValueError("JWT_SECRET is still the example value; set a random one in production")
        return self

    @cached_property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
