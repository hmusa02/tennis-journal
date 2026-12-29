from pathlib import Path

import pytest

import config
from config import Settings, load_settings

VALUES = {
    "TJ_API_URL": "http://localhost:8000/api",
    "TJ_EMAIL": "ana@example.com",
    "TJ_PASSWORD": "top-secret-password",
}


@pytest.fixture(autouse=True)
def no_real_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Never read the developer's own .env or environment."""
    for name in VALUES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setitem(Settings.model_config, "env_file", tmp_path / ".env")
    monkeypatch.setattr(config, "ENV_FILE", tmp_path / ".env")


def set_environment(monkeypatch: pytest.MonkeyPatch, **changes: str) -> None:
    for name, value in (VALUES | changes).items():
        monkeypatch.setenv(name, value)


def test_reads_the_environment(monkeypatch):
    set_environment(monkeypatch)

    settings = load_settings()

    assert settings.api_url == "http://localhost:8000/api"
    assert settings.email == "ana@example.com"
    assert settings.password.get_secret_value() == "top-secret-password"


def test_reads_the_env_file_and_the_environment_wins(monkeypatch, tmp_path):
    lines = [f"{name}={value}" for name, value in VALUES.items()]
    (tmp_path / ".env").write_text("\n".join(lines))
    monkeypatch.setenv("TJ_API_URL", "https://journal.example.com/api")

    settings = load_settings()

    assert settings.api_url == "https://journal.example.com/api"
    assert settings.email == "ana@example.com"


def test_the_env_file_is_next_to_the_code():
    assert Path(config.__file__).with_name(".env") == Path(__file__).parents[1] / ".env"


def test_the_example_file_is_valid(monkeypatch):
    example = Path(__file__).parents[1] / ".env.example"
    monkeypatch.setitem(Settings.model_config, "env_file", example)

    assert load_settings().api_url == "http://localhost:8000/api"


@pytest.mark.parametrize("url", ["http://localhost:8000/api", "http://localhost:8000/api/"])
def test_a_slash_at_the_end_does_not_matter(monkeypatch, url):
    set_environment(monkeypatch, TJ_API_URL=url)

    assert load_settings().api_url == "http://localhost:8000/api"


@pytest.mark.parametrize("name", VALUES)
@pytest.mark.parametrize("value", [None, ""])
def test_a_missing_value_stops_the_server_and_is_named(monkeypatch, name, value):
    set_environment(monkeypatch)
    if value is None:
        monkeypatch.delenv(name)
    else:
        monkeypatch.setenv(name, value)

    with pytest.raises(SystemExit) as stop:
        load_settings()

    assert name in str(stop.value)
    assert not [other for other in VALUES if other != name and other in str(stop.value)]
    assert "top-secret-password" not in str(stop.value)


@pytest.mark.parametrize("url", ["localhost:8000/api", "ftp://localhost/api", "not a url"])
def test_a_bad_url_stops_the_server_without_showing_it(monkeypatch, url):
    set_environment(monkeypatch, TJ_API_URL=url)

    with pytest.raises(SystemExit) as stop:
        load_settings()

    assert "TJ_API_URL" in str(stop.value)
    assert url not in str(stop.value)
    assert "top-secret-password" not in str(stop.value)
