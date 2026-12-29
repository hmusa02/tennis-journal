import httpx2
import pytest
from mcp.server.mcpserver.exceptions import ToolError

from tests.fake_api import API_URL, PASSWORD, FakeApi, failed, ok

pytestmark = pytest.mark.anyio

LOGIN = "POST /auth/login"
OPPONENTS = "GET /opponents"
ADD_MATCH = "POST /matches"
EXPIRED = failed(401, "Invalid or expired token")
ANA = {"id": 1, "name": "Ana"}
MATCH_BODY = {"opponent_id": 1, "court_id": 2, "match_date": "2026-12-30"}


async def error_of(call) -> str:
    """The message of the ToolError, which must never hold a secret."""
    with pytest.raises(ToolError) as error:
        await call
    message = str(error.value)
    assert PASSWORD not in message
    assert "token-" not in message
    return message


async def test_logs_in_on_the_first_call_and_reuses_the_token(fake_api: FakeApi):
    fake_api.answer(OPPONENTS, ok([ANA]))
    api = fake_api.client()
    assert fake_api.requests == []

    assert [opponent.name for opponent in await api.list_opponents()] == ["Ana"]
    await api.list_opponents()

    assert fake_api.logins == 1
    tokens = [request.headers["Authorization"] for request in fake_api.sent(OPPONENTS)]
    assert tokens == ["Bearer token-1", "Bearer token-1"]


async def test_logs_in_again_after_a_401(fake_api: FakeApi):
    fake_api.answer(OPPONENTS, EXPIRED, ok([ANA]))

    assert len(await fake_api.client().list_opponents()) == 1

    tokens = [request.headers["Authorization"] for request in fake_api.sent(OPPONENTS)]
    assert tokens == ["Bearer token-1", "Bearer token-2"]
    assert "Authorization" not in fake_api.sent(LOGIN)[1].headers


async def test_a_second_401_is_an_error(fake_api: FakeApi):
    fake_api.answer(OPPONENTS, EXPIRED)

    message = await error_of(fake_api.client().list_opponents())

    assert "(401): Invalid or expired token" in message
    assert len(fake_api.sent(OPPONENTS)) == 2
    assert fake_api.logins == 2


async def test_a_wrong_password_is_an_error_and_not_repeated(fake_api: FakeApi):
    fake_api.answer(LOGIN, failed(401, "Invalid email or password"))

    message = await error_of(fake_api.client().list_opponents())

    assert "Login failed" in message
    assert "TJ_EMAIL" in message and "TJ_PASSWORD" in message
    assert len(fake_api.requests) == 1


async def test_the_timeout_is_120_seconds(fake_api: FakeApi):
    fake_api.answer(OPPONENTS, ok([]))

    await fake_api.client().list_opponents()

    for request in fake_api.requests:
        assert set(request.extensions["timeout"].values()) == {120}


HTML = httpx2.Response(200, html="<h1>Hello</h1>")
REDIRECT = httpx2.Response(301, headers={"Location": "https://journal.test/api"})
FAILURES = [
    (httpx2.ConnectError("refused"), [API_URL, "Is it running?"]),
    (httpx2.ConnectTimeout("slow"), [API_URL, "Is it running?"]),
    (httpx2.ReadTimeout("slow"), ["did not answer in 120 seconds", "waking up"]),
    (httpx2.ReadError("reset"), [API_URL, "broke"]),
    (httpx2.RemoteProtocolError("closed"), [API_URL, "broke"]),
    (failed(503, "Database unavailable"), ["(503): Database unavailable"]),
    (httpx2.Response(502, html="<h1>Bad gateway</h1>"), ["(502): Bad Gateway"]),
    (failed(404, "Not Found"), ["(404): Not Found"]),
    (HTML, ["Unexpected answer (200)", "TJ_API_URL"]),
    (REDIRECT, ["Unexpected answer (301)", "TJ_API_URL"]),
    (ok({"hello": "world"}), ["Unexpected answer (200)", "TJ_API_URL"]),
]


@pytest.mark.parametrize("route", [LOGIN, OPPONENTS])
@pytest.mark.parametrize("answer, expected", FAILURES)
async def test_every_failure_is_a_readable_error(fake_api: FakeApi, route, answer, expected):
    fake_api.answer(OPPONENTS, ok([ANA]))
    fake_api.answer(route, answer)

    message = await error_of(fake_api.client().list_opponents())

    assert all(part in message for part in expected)
    assert "may have been saved" not in message


async def test_a_422_names_every_field(fake_api: FakeApi):
    errors = [
        {"type": "score_format", "loc": ["body", "score"], "msg": "Score must be one to five sets"},
        {"type": "unknown_id", "loc": ["body", "tag_ids", 0], "msg": "Tag not found"},
    ]
    fake_api.answer(ADD_MATCH, failed(422, errors))

    message = await error_of(fake_api.client().add_match(MATCH_BODY))

    assert "score: Score must be one to five sets; tag_ids.0: Tag not found" in message
    assert "may have been saved" not in message


@pytest.mark.parametrize(
    "answer",
    [
        httpx2.ReadTimeout("slow"),
        httpx2.ReadError("reset"),
        failed(500, "Internal Server Error"),
        httpx2.Response(502, html="<h1>Bad gateway</h1>"),
        httpx2.Response(201, html="<h1>Hello</h1>"),
    ],
)
async def test_an_unclear_write_is_not_repeated(fake_api: FakeApi, answer):
    fake_api.answer(ADD_MATCH, answer)

    message = await error_of(fake_api.client().add_match(MATCH_BODY))

    assert "may have been saved. Check list_matches" in message
    assert len(fake_api.sent(ADD_MATCH)) == 1


@pytest.mark.parametrize("route", [LOGIN, ADD_MATCH])
async def test_a_write_that_never_arrived_does_not_say_it_may_be_saved(fake_api: FakeApi, route):
    fake_api.answer(route, httpx2.ConnectError("refused"))

    message = await error_of(fake_api.client().add_match(MATCH_BODY))

    assert "may have been saved" not in message


async def test_a_write_after_a_failed_login_was_not_sent(fake_api: FakeApi):
    fake_api.answer(LOGIN, httpx2.ReadTimeout("slow"))

    message = await error_of(fake_api.client().add_match(MATCH_BODY))

    assert "may have been saved" not in message
    assert fake_api.sent(ADD_MATCH) == []
