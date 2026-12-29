from pathlib import Path
from typing import Annotated

from pydantic import AfterValidator, Field, HttpUrl, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_PREFIX = "TJ_"
# Next to this file, because the MCP client chooses the working directory.
ENV_FILE = Path(__file__).with_name(".env")


def url_without_slash(url: HttpUrl) -> str:
    return str(url).rstrip("/")


class Settings(BaseSettings):
    """The API and the login, from TJ_* environment variables or mcp_server/.env."""

    # Errors hide the input, so the password never ends up in a log.
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_prefix=ENV_PREFIX, extra="ignore", hide_input_in_errors=True
    )

    api_url: Annotated[HttpUrl, AfterValidator(url_without_slash)]
    email: str = Field(min_length=1)
    password: SecretStr = Field(min_length=1)


def load_settings() -> Settings:
    """The settings, or a stop with the names of the variables that are missing or wrong."""
    try:
        return Settings()
    except ValidationError as error:
        problems = [
            f"  {ENV_PREFIX}{str(e['loc'][0]).upper()}: {e['msg']}" for e in error.errors()
        ]
        raise SystemExit(
            "\n".join([f"Set these in {ENV_FILE} or in the environment:", *problems])
        ) from None
