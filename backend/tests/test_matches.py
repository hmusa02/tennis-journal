from datetime import date, timedelta
from types import SimpleNamespace

import pytest
from sqlalchemy import event, func, select

from app.models import Court, Match, Opponent, Tag, User, match_tags

URL = "/api/matches"

NOT_FOUND = {"detail": "Match not found"}


def add_journal(db, user: User) -> SimpleNamespace:
    """Two opponents, two courts and three tags of one user."""
    journal = SimpleNamespace(
        ana=Opponent(user_id=user.id, name="Ana"),
        marko=Opponent(user_id=user.id, name="Marko"),
        city=Court(user_id=user.id, name="City", surface="clay"),
        club=Court(user_id=user.id, name="Club", surface="hard"),
        serve=Tag(user_id=user.id, name="serve"),
        league=Tag(user_id=user.id, name="league"),
        windy=Tag(user_id=user.id, name="windy"),
    )
    db.add_all(vars(journal).values())
    db.commit()
    return journal


@pytest.fixture
def journal(db, user) -> SimpleNamespace:
    return add_journal(db, user)


@pytest.fixture
def other_journal(db, other_user) -> SimpleNamespace:
    return add_journal(db, other_user)


def match_body(journal, **changes) -> dict:
    return {
        "opponent_id": journal.ana.id,
        "court_id": journal.city.id,
        "match_date": "2026-12-20",
        **changes,
    }


def without(body: dict, field: str) -> dict:
    return {key: value for key, value in body.items() if key != field}


@pytest.fixture
def create(client, auth_headers, journal):
    """Create a match of the first user and return its JSON."""

    def create_match(**changes) -> dict:
        response = client.post(URL, json=match_body(journal, **changes), headers=auth_headers)
        assert response.status_code == 201, response.text
        return response.json()

    return create_match


@pytest.fixture
def update(client, auth_headers, journal):
    def update_match(match_id: int, **changes) -> dict:
        response = client.put(
            f"{URL}/{match_id}", json=match_body(journal, **changes), headers=auth_headers
        )
        assert response.status_code == 200, response.text
        return response.json()

    return update_match


def tag_names(match: dict) -> list[str]:
    return [tag["name"] for tag in match["tags"]]


# Create, read, update and delete


def test_create_returns_the_match_with_its_opponent_court_and_tags(create, journal):
    match = create(score="6-4 3-6 7-6(5)", notes="Good serve.", tag_ids=[journal.serve.id])

    assert match == {
        "id": match["id"],
        "match_date": "2026-12-20",
        "score": "6-4 3-6 7-6(5)",
        "notes": "Good serve.",
        "status": "played",
        "opponent": {"id": journal.ana.id, "name": "Ana"},
        "court": {"id": journal.city.id, "name": "City", "surface": "clay"},
        "tags": [{"id": journal.serve.id, "name": "serve"}],
        "created_at": match["created_at"],
        "updated_at": match["updated_at"],
    }


def test_create_with_only_the_required_fields(create):
    match = create()

    assert (match["score"], match["notes"], match["tags"]) == (None, None, [])
    assert match["status"] == "planned"


def test_get_returns_the_same_match(client, auth_headers, create, journal):
    match = create(score="6-4", notes="Windy.", tag_ids=[journal.windy.id, journal.serve.id])

    response = client.get(f"{URL}/{match['id']}", headers=auth_headers)

    assert (response.status_code, response.json()) == (200, match)


def test_update_replaces_every_field(client, auth_headers, create, update, journal):
    match = create(notes="Old", tag_ids=[journal.serve.id])

    updated = update(
        match["id"],
        opponent_id=journal.marko.id,
        court_id=journal.club.id,
        match_date="2026-12-21",
        score="6-0 6-0",
        notes="New",
        tag_ids=[journal.windy.id],
    )

    assert updated["opponent"]["name"] == "Marko"
    assert updated["court"] == {"id": journal.club.id, "name": "Club", "surface": "hard"}
    assert (updated["match_date"], updated["score"]) == ("2026-12-21", "6-0 6-0")
    assert (updated["notes"], tag_names(updated)) == ("New", ["windy"])
    assert client.get(f"{URL}/{match['id']}", headers=auth_headers).json() == updated


def test_delete_keeps_the_opponent_court_and_tags(client, db, auth_headers, create, journal):
    url = f"{URL}/{create(tag_ids=[journal.serve.id])['id']}"

    response = client.delete(url, headers=auth_headers)

    assert (response.status_code, response.content) == (204, b"")
    assert client.get(url, headers=auth_headers).status_code == 404
    assert client.delete(url, headers=auth_headers).status_code == 404
    assert db.execute(select(match_tags)).all() == []
    counts = [db.scalar(select(func.count()).select_from(m)) for m in (Opponent, Court, Tag)]
    assert counts == [2, 2, 3]


# List


def test_list_is_empty_for_a_new_user(client, auth_headers):
    response = client.get(URL, headers=auth_headers)

    assert (response.status_code, response.json()) == (200, [])


def test_list_is_newest_first_and_by_id_on_the_same_day(client, auth_headers, create, journal):
    middle = create(match_date="2026-12-10", score="6-4", tag_ids=[journal.serve.id])
    oldest = create(match_date="2026-12-01")
    newest = create(match_date="2026-12-30")
    same_day = create(match_date="2026-12-10")

    response = client.get(URL, headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == [newest, same_day, middle, oldest]


def test_list_uses_the_same_number_of_queries_for_more_matches(
    client, auth_headers, test_engine, create, journal
):
    def count_queries() -> int:
        queries = []

        def record(connection, cursor, statement, *args) -> None:
            queries.append(statement)

        event.listen(test_engine, "before_cursor_execute", record)
        try:
            client.get(URL, headers=auth_headers)
        finally:
            event.remove(test_engine, "before_cursor_execute", record)
        return len(queries)

    create(tag_ids=[journal.serve.id])
    for_one = count_queries()
    create(opponent_id=journal.marko.id, court_id=journal.club.id, tag_ids=[journal.windy.id])
    create(tag_ids=[journal.league.id, journal.serve.id])

    assert for_one > 0
    assert count_queries() == for_one


# Tags


def test_tags_are_sorted_by_name_and_repeated_ids_count_once(create, journal):
    ids = [journal.windy.id, journal.league.id, journal.serve.id, journal.windy.id]

    assert tag_names(create(tag_ids=ids)) == ["league", "serve", "windy"]


def test_tags_can_be_added_changed_and_removed(create, update, journal):
    match_id = create()["id"]

    assert tag_names(update(match_id, tag_ids=[journal.serve.id])) == ["serve"]
    assert tag_names(update(match_id, tag_ids=[journal.windy.id, journal.serve.id])) == [
        "serve",
        "windy",
    ]
    assert tag_names(update(match_id, tag_ids=[journal.league.id])) == ["league"]
    assert tag_names(update(match_id, tag_ids=[])) == []


# Status rule


@pytest.mark.parametrize("cleared", [{"score": None}, {"score": ""}, {"score": "  "}, {}])
def test_status_follows_the_score(create, update, cleared):
    match = create()
    assert (match["score"], match["status"]) == (None, "planned")

    played = update(match["id"], score="6-4 6-4")
    assert (played["score"], played["status"]) == ("6-4 6-4", "played")

    planned = update(match["id"], **cleared)
    assert (planned["score"], planned["status"]) == (None, "planned")


def test_status_sent_by_the_client_is_ignored(create, update):
    match = create(status="played")
    assert match["status"] == "planned"

    assert update(match["id"], score="6-4", status="planned")["status"] == "played"


def test_score_with_a_future_date_is_accepted(create):
    match = create(match_date=str(date.today() + timedelta(days=30)), score="6-4")

    assert match["status"] == "played"


# PUT replaces everything


def test_update_clears_what_is_left_out(create, update, journal):
    match = create(score="6-4", notes="Keep me?", tag_ids=[journal.serve.id])

    updated = update(match["id"])

    assert (updated["score"], updated["notes"], updated["tags"]) == (None, None, [])


def test_updated_at_changes_also_when_only_the_tags_change(create, update, journal):
    match = create()
    assert match["updated_at"] == match["created_at"]

    tagged = update(match["id"], tag_ids=[journal.serve.id])
    unchanged = update(match["id"], tag_ids=[journal.serve.id])

    assert match["updated_at"] < tagged["updated_at"] < unchanged["updated_at"]
    assert match["created_at"] == tagged["created_at"] == unchanged["created_at"]


# Validation


@pytest.mark.parametrize(
    ("score", "stored"),
    [
        ("6-4", "6-4"),
        ("  6-4 3-6 ", "6-4 3-6"),
        ("6-4 3-6 7-6(5)", "6-4 3-6 7-6(5)"),
        ("7-6(10) 6-7(12) 10-8", "7-6(10) 6-7(12) 10-8"),
        ("10-10(10) " * 5, "10-10(10) 10-10(10) 10-10(10) 10-10(10) 10-10(10)"),
    ],
)
def test_valid_score_is_stored_trimmed(create, score, stored):
    assert create(score=score)["score"] == stored


@pytest.mark.parametrize(
    "score",
    [
        "6-4 " * 6, "6-4  3-6", "6-4\n3-6", "6:4", "6-4,3-6", "won", "6", "6-", "100-4",
        "7-6()", "7-6(5", "7-6 (5)", "٦-٤", "6-4\0", 64,
    ],
)  # fmt: skip
def test_invalid_score_returns_422(client, auth_headers, journal, score):
    response = client.post(URL, json=match_body(journal, score=score), headers=auth_headers)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][:2] == ["body", "score"]


def test_invalid_score_has_a_readable_message(client, auth_headers, journal):
    response = client.post(URL, json=match_body(journal, score="6:4"), headers=auth_headers)

    assert [error["msg"] for error in response.json()["detail"]] == [
        "Score must be one to five sets, for example 6-4 3-6 7-6(5)"
    ]


@pytest.mark.parametrize(
    ("notes", "stored"),
    [("  Line 1\nLine 2 ", "Line 1\nLine 2"), ("č" * 2000, "č" * 2000), ("", None), (" \n ", None)],
)
def test_notes_are_trimmed_and_have_up_to_2000_characters(create, notes, stored):
    assert create(notes=notes)["notes"] == stored


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("notes", "a" * 2001),
        ("notes", "a\0b"),
        ("opponent_id", None),
        ("opponent_id", "ana"),
        ("opponent_id", 0),
        ("opponent_id", 2147483648),
        ("court_id", None),
        ("court_id", 2147483648),
        ("match_date", None),
        ("match_date", ""),
        ("match_date", "2026-02-30"),
        ("match_date", "26.12.2026"),
        ("tag_ids", None),
        ("tag_ids", ["serve"]),
        ("tag_ids", [0]),
        ("tag_ids", [2147483648]),
    ],
)
def test_invalid_field_returns_422(client, db, auth_headers, create, journal, field, value):
    match_id = create()["id"]
    body = match_body(journal, **{field: value})

    created = client.post(URL, json=body, headers=auth_headers)
    updated = client.put(f"{URL}/{match_id}", json=body, headers=auth_headers)

    assert (created.status_code, updated.status_code) == (422, 422)
    assert created.json()["detail"][0]["loc"][:2] == ["body", field]
    assert db.scalar(select(func.count()).select_from(Match)) == 1


@pytest.mark.parametrize("field", ["opponent_id", "court_id", "match_date"])
def test_missing_required_field_returns_422(client, auth_headers, journal, field):
    body = without(match_body(journal), field)

    response = client.post(URL, json=body, headers=auth_headers)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]


@pytest.mark.parametrize("match_id", ["abc", "0", "2147483648"])
def test_invalid_id_returns_422(client, auth_headers, journal, match_id):
    url = f"{URL}/{match_id}"

    assert client.get(url, headers=auth_headers).status_code == 422
    assert client.put(url, json=match_body(journal), headers=auth_headers).status_code == 422
    assert client.delete(url, headers=auth_headers).status_code == 422


# Ownership


@pytest.mark.parametrize("owner", ["nobody", "other user"])
@pytest.mark.parametrize(
    ("field", "message"),
    [
        ("opponent_id", "Opponent not found"),
        ("court_id", "Court not found"),
        ("tag_ids", "Tag not found"),
    ],
)
def test_unknown_or_foreign_id_in_the_body_returns_the_same_422(
    client, auth_headers, create, journal, other_journal, owner, field, message
):
    match = create(notes="Original", tag_ids=[journal.serve.id])
    foreign = {
        "opponent_id": other_journal.ana.id,
        "court_id": other_journal.city.id,
        "tag_ids": other_journal.serve.id,
    }
    bad_id = foreign[field] if owner == "other user" else 999_999
    # One good tag next to the bad one: the whole request is refused.
    value = [journal.windy.id, bad_id] if field == "tag_ids" else bad_id
    body = match_body(journal, notes="Changed", **{field: value})

    created = client.post(URL, json=body, headers=auth_headers)
    updated = client.put(f"{URL}/{match['id']}", json=body, headers=auth_headers)

    expected = {"detail": [{"type": "unknown_id", "loc": ["body", field], "msg": message}]}
    assert (created.status_code, created.json()) == (422, expected)
    assert (updated.status_code, updated.json()) == (422, expected)
    assert client.get(URL, headers=auth_headers).json() == [match]


def test_another_users_match_is_not_found(
    client, auth_headers, other_auth_headers, create, other_journal
):
    match = create(score="6-4", notes="Private")
    url = f"{URL}/{match['id']}"
    responses = [
        client.get(url, headers=other_auth_headers),
        client.put(url, json=match_body(other_journal), headers=other_auth_headers),
        client.delete(url, headers=other_auth_headers),
    ]

    assert [(r.status_code, r.json()) for r in responses] == [(404, NOT_FOUND)] * 3
    assert client.get(URL, headers=other_auth_headers).json() == []
    assert client.get(url, headers=auth_headers).json() == match
