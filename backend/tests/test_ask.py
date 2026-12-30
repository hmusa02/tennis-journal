from datetime import date, datetime

import pytest
from sqlalchemy import select

from app.claude import ClaudeError, build_prompt, get_ask_claude
from app.config import settings
from app.main import app
from app.models import Court, Match, Opponent, Tag, User, match_status

URL = "/api/ask"
QUESTION = "What do I struggle with on clay?"


def add_match(db, owner: User, opponent: str, day=date(2026, 12, 1), **fields) -> Match:
    match = Match(
        user_id=owner.id,
        opponent=Opponent(user_id=owner.id, name=opponent),
        court=Court(user_id=owner.id, name=f"{opponent}'s court", surface="clay"),
        match_date=day,
        status=match_status(fields.get("score")),
        **fields,
    )
    db.add(match)
    db.commit()
    return match


class FakeClaude:
    """Stands in for the Claude API and remembers what it was asked."""

    def __init__(self) -> None:
        self.calls = []
        self.fails = False

    def __call__(self, question, matches, today) -> str:
        self.calls.append((question, matches, today))
        if self.fails:
            raise ClaudeError
        return "You slide late."


@pytest.fixture
def claude(client) -> FakeClaude:
    fake = FakeClaude()
    app.dependency_overrides[get_ask_claude] = lambda: fake
    return fake


@pytest.fixture
def ask(client, auth_headers):
    return lambda question=QUESTION: client.post(
        URL, json={"question": question}, headers=auth_headers
    )


def questions_counted(db, user) -> int:
    return db.scalar(select(User.ask_count).where(User.id == user.id))


def test_answer_with_the_matches_sent_to_claude_as_sources(client, db, user, auth_headers, claude, ask):
    clay = add_match(db, user, "Ana", score="4-6 3-6", tags=[Tag(user_id=user.id, name="serve")])
    best = add_match(db, user, "Lejla", notes="I struggled")

    response = ask(f"  {QUESTION} ")

    assert response.status_code == 200
    body = response.json()
    assert body.keys() == {"answer", "sources"}
    assert body["answer"] == "You slide late."
    assert [source["id"] for source in body["sources"]] == [best.id, clay.id]
    listed = client.get("/api/matches", headers=auth_headers).json()
    assert sorted(body["sources"], key=lambda m: m["id"]) == sorted(listed, key=lambda m: m["id"])

    [(question, matches, today)] = claude.calls
    assert question == QUESTION
    assert [match.id for match in matches] == [best.id, clay.id]
    assert today == datetime.now(settings.app_timezone).date()
    assert questions_counted(db, user) == 1


def test_nothing_of_another_user_reaches_claude_or_the_sources(db, user, other_user, claude, ask):
    own = add_match(db, user, "Ana", notes="My own clay note")
    add_match(
        db,
        other_user,
        "Secretopponent",
        notes="I struggle on clay: secretnote",
        tags=[Tag(user_id=other_user.id, name="secrettag")],
    )

    response = ask()

    assert [source["id"] for source in response.json()["sources"]] == [own.id]
    [(question, matches, today)] = claude.calls
    prompt = build_prompt(question, matches, today)
    assert "My own clay note" in prompt
    for text in (response.text, prompt):
        assert "secret" not in text.lower()
        assert other_user.email not in text
    assert user.email not in prompt


def test_only_another_users_matches_fit(db, user, other_user, claude, ask):
    add_match(db, other_user, "Marko", notes="I struggle on clay")

    assert ask().json()["sources"] == []
    assert claude.calls == []


@pytest.mark.parametrize("has_key", [True, False])
def test_nothing_found_is_answered_without_a_call(db, user, client, request, ask, has_key):
    claude = request.getfixturevalue("claude") if has_key else None
    add_match(db, user, "Ana")

    response = ask("What is the capital of France?")

    assert response.status_code == 200
    assert response.json()["answer"].startswith("I found nothing about this in your journal")
    assert response.json()["sources"] == []
    assert questions_counted(db, user) == 0
    if claude:
        assert claude.calls == []


def test_ask_needs_a_login(client, claude):
    assert client.post(URL, json={"question": QUESTION}).status_code == 401
    assert claude.calls == []


@pytest.mark.parametrize(
    "body",
    [
        pytest.param({}, id="missing"),
        pytest.param({"question": None}, id="null"),
        pytest.param({"question": "     "}, id="blank"),
        pytest.param({"question": " ab "}, id="too-short"),
        pytest.param({"question": "clay" + "x" * 497}, id="too-long"),
        pytest.param({"question": "clay\0"}, id="nul"),
    ],
)
def test_bad_question_is_refused(client, db, user, auth_headers, claude, body):
    add_match(db, user, "Ana")

    response = client.post(URL, json=body, headers=auth_headers)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "question"]
    assert claude.calls == []


def test_a_question_of_500_characters_is_accepted(db, user, claude, ask):
    add_match(db, user, "Ana")

    assert ask("clay " + "x" * 495).status_code == 200


def test_daily_limit(db, user, claude, ask, monkeypatch):
    monkeypatch.setattr(settings, "ask_daily_limit", 2)
    add_match(db, user, "Ana")
    assert [ask().status_code for _ in range(2)] == [200, 200]

    response = ask()

    assert response.status_code == 429
    assert response.json() == {
        "detail": "You have reached the daily limit of questions (2). Try again tomorrow."
    }
    assert len(claude.calls) == 2


def test_a_failing_claude_is_a_502_and_counts(db, user, claude, ask):
    claude.fails = True
    add_match(db, user, "Ana")

    response = ask()

    assert response.status_code == 502
    assert response.json() == {
        "detail": "Your question could not be answered right now. Please try again later."
    }
    assert questions_counted(db, user) == 1


def test_without_a_key_only_asking_fails(client, db, user, auth_headers, ask):
    add_match(db, user, "Ana")

    response = ask()

    assert response.status_code == 503
    assert response.json() == {"detail": "Asking questions is not set up on this server"}
    assert questions_counted(db, user) == 0
    assert len(client.get("/api/matches", headers=auth_headers).json()) == 1


def test_no_database_connection_is_held_during_the_call(db, user, client, ask, test_engine):
    add_match(db, user, "Ana")
    in_use = []

    def slow_claude(question, matches, today) -> str:
        in_use.append(test_engine.pool.checkedout())
        return "Done."

    app.dependency_overrides[get_ask_claude] = lambda: slow_claude

    assert ask().status_code == 200
    assert in_use == [0]
