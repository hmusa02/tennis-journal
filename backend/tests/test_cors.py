import pytest
from pydantic import ValidationError

from app.config import Settings

ALLOWED_ORIGIN = "http://localhost:5173"
OTHER_ORIGIN = "http://evil.example"


def preflight(client, origin):
    return client.options(
        "/api/health",
        headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
    )


def test_preflight_from_configured_origin_is_allowed(client):
    response = preflight(client, ALLOWED_ORIGIN)

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN


def test_preflight_from_other_origin_is_refused(client):
    response = preflight(client, OTHER_ORIGIN)

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_simple_request_from_other_origin_gets_no_cors_header(client):
    response = client.get("/api/health", headers={"Origin": OTHER_ORIGIN})

    assert "access-control-allow-origin" not in response.headers


def test_cors_origins_are_split_on_commas():
    settings = Settings(database_url="x", cors_origins=" http://a.test , http://b.test ,")

    assert settings.cors_origin_list == ["http://a.test", "http://b.test"]


@pytest.mark.parametrize("value", ["*", "http://a.test,*"])
def test_wildcard_cors_origin_is_refused(value):
    with pytest.raises(ValidationError, match="never"):
        Settings(database_url="x", cors_origins=value)
