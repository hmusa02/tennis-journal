from typing import Any

import httpx2
import pytest
from mcp import Client

from server import create_server
from tests.fake_api import FakeApi, body_of, failed, ok

pytestmark = pytest.mark.anyio

ANA = {"id": 1, "name": "Ana"}
DJORDJE = {"id": 7, "name": "Đorđe Čolić"}
CLAY = {"id": 2, "name": "City Clay Court", "surface": "clay"}
SERVE = {"id": 5, "name": "serve"}
WINDY = {"id": 6, "name": "windy"}


def api_match(match_id: int, **changes: Any) -> dict[str, Any]:
    """A match as the API returns it, planned unless it gets a score."""
    match = {
        "id": match_id,
        "match_date": "2026-12-30",
        "score": None,
        "notes": None,
        "opponent": ANA,
        "court": CLAY,
        "tags": [],
        "created_at": "2026-12-29T10:00:00Z",
        "updated_at": "2026-12-29T10:00:00Z",
    } | changes
    return match | {"status": "played" if match["score"] else "planned"}


@pytest.fixture
def journal(fake_api: FakeApi) -> FakeApi:
    """The API with a few saved names. Adding a match works."""
    fake_api.answer("GET /opponents", ok([ANA, DJORDJE]))
    fake_api.answer("GET /courts", ok([CLAY]))
    fake_api.answer("GET /tags", ok([SERVE, WINDY]))
    fake_api.answer("POST /matches", ok(api_match(10), 201))
    return fake_api


async def call(fake_api: FakeApi, tool: str, **arguments: Any) -> Any:
    """What the tool returns to the client."""
    async with Client(create_server(fake_api.client())) as client:
        result = await client.call_tool(tool, arguments)
    assert not result.is_error, result.content
    return result.structured_content


async def error_of(fake_api: FakeApi, tool: str, **arguments: Any) -> str:
    async with Client(create_server(fake_api.client())) as client:
        result = await client.call_tool(tool, arguments)
    assert result.is_error
    assert result.structured_content is None
    return result.content[0].text


async def test_the_four_tools_are_described(fake_api: FakeApi):
    async with Client(create_server(fake_api.client())) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert set(tools) == {"list_matches", "list_opponents", "list_courts", "add_match"}
    for tool in tools.values():
        assert tool.title
        assert len(tool.description) > 50
        for argument in tool.input_schema["properties"].values():
            assert argument["description"]


async def test_only_add_match_is_a_write(fake_api: FakeApi):
    async with Client(create_server(fake_api.client())) as client:
        hints = {tool.name: tool.annotations for tool in (await client.list_tools()).tools}

    assert [name for name, hint in hints.items() if not hint.read_only_hint] == ["add_match"]
    assert hints["add_match"].destructive_hint is False
    assert hints["add_match"].idempotent_hint is False


async def test_add_match_requires_only_opponent_court_and_date(fake_api: FakeApi):
    async with Client(create_server(fake_api.client())) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert tools["add_match"].input_schema["required"] == ["opponent", "court", "match_date"]


async def test_list_matches_returns_names_and_notes(journal: FakeApi):
    played = api_match(3, score="6-4 6-2", notes="Good serve", tags=[SERVE, WINDY])
    journal.answer("GET /matches", ok([played]))

    assert await call(journal, "list_matches") == {
        "total": 1,
        "matches": [
            {
                "id": 3,
                "match_date": "2026-12-30",
                "status": "played",
                "opponent": "Ana",
                "court": "City Clay Court",
                "surface": "clay",
                "score": "6-4 6-2",
                "notes": "Good serve",
                "tags": ["serve", "windy"],
            }
        ],
    }


@pytest.mark.parametrize(
    "arguments, ids",
    [({}, [4, 3, 2]), ({"status": "planned"}, [4, 2]), ({"status": "played"}, [3])],
)
async def test_list_matches_filters_by_status(journal: FakeApi, arguments, ids):
    journal.answer("GET /matches", ok([api_match(4), api_match(3, score="6-0"), api_match(2)]))

    result = await call(journal, "list_matches", **arguments)

    assert [match["id"] for match in result["matches"]] == ids
    assert result["total"] == len(ids)


@pytest.mark.parametrize("arguments, count", [({}, 20), ({"limit": 1}, 1), ({"limit": 100}, 100)])
async def test_list_matches_cuts_the_list_and_reports_the_total(journal: FakeApi, arguments, count):
    journal.answer("GET /matches", ok([api_match(i) for i in range(150, 0, -1)]))

    result = await call(journal, "list_matches", **arguments)

    assert [match["id"] for match in result["matches"]] == list(range(150, 150 - count, -1))
    assert result["total"] == 150


async def test_list_matches_of_an_empty_journal(journal: FakeApi):
    journal.answer("GET /matches", ok([]))

    assert await call(journal, "list_matches") == {"total": 0, "matches": []}


@pytest.mark.parametrize("arguments", [{"limit": 0}, {"limit": 101}, {"status": "cancelled"}])
async def test_list_matches_refuses_bad_arguments(journal: FakeApi, arguments):
    assert list(arguments)[0] in await error_of(journal, "list_matches", **arguments)
    assert journal.requests == []


async def test_list_opponents_and_courts(journal: FakeApi):
    assert await call(journal, "list_opponents") == {"result": [ANA, DJORDJE]}
    assert await call(journal, "list_courts") == {"result": [CLAY]}


async def test_empty_opponents_and_courts(journal: FakeApi):
    journal.answer("GET /opponents", ok([]))
    journal.answer("GET /courts", ok([]))

    assert await call(journal, "list_opponents") == {"result": []}
    assert await call(journal, "list_courts") == {"result": []}


async def test_add_match_with_only_the_required_arguments(journal: FakeApi):
    result = await call(
        journal, "add_match", opponent="Ana", court="City Clay Court", match_date="2026-12-30"
    )

    [request] = journal.sent("POST /matches")
    assert body_of(request) == {
        "opponent_id": 1,
        "court_id": 2,
        "match_date": "2026-12-30",
        "score": None,
        "notes": None,
        "tag_ids": [],
    }
    assert request.headers["Authorization"] == "Bearer token-1"
    assert (result["id"], result["status"]) == (10, "planned")


async def test_add_match_with_everything(journal: FakeApi):
    saved = api_match(11, score="6-4 6-2", notes='["not", "a list"]', tags=[SERVE, WINDY])
    journal.answer("POST /matches", ok(saved, 201))

    result = await call(
        journal,
        "add_match",
        opponent="  đorđe čolić ",
        court="CITY clay court",
        match_date="2026-12-01",
        score="6-4 6-2",
        notes='["not", "a list"]',
        tags=["Windy", "serve"],
    )

    assert body_of(journal.sent("POST /matches")[0]) == {
        "opponent_id": 7,
        "court_id": 2,
        "match_date": "2026-12-01",
        "score": "6-4 6-2",
        "notes": '["not", "a list"]',
        "tag_ids": [6, 5],
    }
    assert (result["status"], result["tags"]) == ("played", ["serve", "windy"])


MATCH = {"opponent": "Ana", "court": "City Clay Court", "match_date": "2026-12-30"}


@pytest.mark.parametrize(
    "change, expected",
    [
        ({"opponent": "Zoran"}, ['no opponent "Zoran"', "Saved opponents: Ana, Đorđe Čolić."]),
        ({"opponent": "An"}, ['no opponent "An"']),
        ({"opponent": ""}, ['no opponent ""']),
        ({"court": "Wimbledon"}, ['no court "Wimbledon"', "Saved courts: City Clay Court."]),
        ({"tags": ["serve", "rain"]}, ['no tag "rain"', "Saved tags: serve, windy."]),
    ],
)
async def test_an_unknown_name_saves_nothing(journal: FakeApi, change, expected):
    message = await error_of(journal, "add_match", **MATCH | change)

    assert all(part in message for part in [*expected, "nothing was saved"])
    assert journal.sent("POST /matches") == []


async def test_a_player_without_opponents(journal: FakeApi):
    journal.answer("GET /opponents", ok([]))

    assert "Saved opponents: none yet." in await error_of(journal, "add_match", **MATCH)
    assert journal.sent("POST /matches") == []


async def test_a_date_that_is_not_a_date(journal: FakeApi):
    message = await error_of(journal, "add_match", **MATCH | {"match_date": "tomorrow"})

    assert "match_date" in message
    assert journal.requests == []


async def test_a_422_of_the_api_reaches_the_client(journal: FakeApi):
    error = {"type": "score_format", "loc": ["body", "score"], "msg": "Score must be valid"}
    journal.answer("POST /matches", failed(422, [error]))

    message = await error_of(journal, "add_match", **MATCH | {"score": "I won"})

    assert "score: Score must be valid" in message


@pytest.mark.parametrize(
    "tool, arguments",
    [("list_matches", {}), ("list_opponents", {}), ("list_courts", {}), ("add_match", MATCH)],
)
@pytest.mark.parametrize(
    "answer, expected",
    [
        (failed(401, "Invalid email or password"), "Login failed"),
        (httpx2.ConnectError("refused"), "Cannot reach the Tennis Journal API"),
    ],
)
async def test_no_tool_hides_a_failure(journal: FakeApi, tool, arguments, answer, expected):
    journal.answer("POST /auth/login", answer)

    assert expected in await error_of(journal, tool, **arguments)
