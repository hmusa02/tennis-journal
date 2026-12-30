from datetime import date

import pytest

from app.models import Court, Match, Opponent, Tag, User, match_result, match_status
from app.services.ask import find_matches


@pytest.fixture
def add_match(db, user):
    """Adds a match on its own neutral court; the arguments decide what can be found."""
    count = 0

    def add(
        owner: User = user,
        opponent="Zoran",
        court="Arena",
        surface="hard",
        day=date(2026, 12, 1),
        score=None,
        notes=None,
        tags=(),
    ) -> Match:
        nonlocal count
        count += 1
        match = Match(
            user_id=owner.id,
            opponent=Opponent(user_id=owner.id, name=f"{opponent} {count}"),
            court=Court(user_id=owner.id, name=f"{court} {count}", surface=surface),
            match_date=day,
            score=score,
            status=match_status(score),
            notes=notes,
            tags=[Tag(user_id=owner.id, name=name) for name in tags],
        )
        db.add(match)
        db.commit()
        return match

    return add


@pytest.fixture
def search(db, user):
    return lambda question: list(find_matches(db, user.id, question))


@pytest.mark.parametrize(
    ("fields", "question"),
    [
        pytest.param({"notes": "Double faults again"}, "Why so many double faults?", id="notes"),
        pytest.param({"notes": "I struggled"}, "What do I struggle with?", id="word-form"),
        pytest.param({"opponent": "Ana"}, "How do I play against ana?", id="opponent"),
        pytest.param({"court": "Riverside"}, "What happened at Riverside?", id="court"),
        pytest.param({"surface": "clay"}, "What about clay?", id="surface"),
        pytest.param({"tags": ["league", "windy"]}, "What about windy days?", id="tag"),
        pytest.param({"score": "6-4 6-4"}, "Which matches did I win?", id="win"),
        pytest.param({"score": "6-4 6-4"}, "Who have I won against?", id="won"),
        pytest.param({"score": "4-6 4-6"}, "Why did I lose?", id="lose"),
        pytest.param({"score": "4-6 4-6"}, "What have I lost?", id="lost"),
        pytest.param({"score": "4-6 4-6"}, "What was my worst loss?", id="loss"),
    ],
)
def test_every_part_of_a_match_can_be_found(add_match, search, fields, question):
    match = add_match(**fields)
    add_match()  # shares no word with any of the questions

    assert search(question) == [match]


def test_the_result_is_only_found_for_matches_that_have_one(add_match, search):
    won = add_match(score="6-4 6-4")
    lost = add_match(score="4-6 4-6")
    add_match(score="6-4 4-6")
    add_match()

    assert search("win") == [won]
    assert search("lose") == [lost]


@pytest.mark.parametrize(
    ("score", "result"),
    [
        ("6-4 6-4", "won"),
        ("4-6 3-6", "lost"),
        ("6-4 5-7 10-8", "won"),
        ("3-6 6-4 4-6", "lost"),
        ("6-7(4) 4-6", "lost"),
        ("7-6(12)", "won"),
        ("10-8", "won"),
        ("6-4 4-6", None),
        ("6-6", None),
        ("", None),
        (None, None),
    ],
)
def test_match_result(score, result):
    assert match_result(score) == result


def test_more_shared_words_come_first_then_the_newest(add_match, search):
    old = add_match(surface="clay", day=date(2026, 1, 1))
    new = add_match(surface="clay", day=date(2026, 6, 1))
    same_day = add_match(surface="clay", day=date(2026, 6, 1))
    best = add_match(surface="clay", notes="Struggled", day=date(2025, 1, 1))

    assert search("What do I struggle with on clay?") == [best, same_day, new, old]


def test_at_most_five_matches_are_found(add_match, search):
    matches = [add_match(surface="clay", day=date(2026, 1, day)) for day in range(1, 8)]

    assert search("clay") == matches[:1:-1]


def test_another_users_matches_are_never_found(add_match, search, db, other_user):
    add_match(
        owner=other_user,
        opponent="Ana",
        court="Riverside",
        surface="clay",
        score="6-4 6-4",
        notes="Struggled with my serve",
        tags=["windy"],
    )
    question = "Did I struggle and win against Ana at Riverside on clay with a windy serve?"

    assert search(question) == []

    own = add_match(surface="clay")
    assert search(question) == [own]
    assert len(find_matches(db, other_user.id, question)) == 1


@pytest.mark.parametrize("question", ["What is the capital of France?", "what do I", "?!"])
def test_nothing_is_found_without_a_shared_word(add_match, search, question):
    add_match(surface="clay", notes="Struggled", score="6-4 6-4", tags=["serve"])

    assert search(question) == []


def test_nothing_is_found_in_an_empty_journal(search):
    assert search("What do I struggle with on clay?") == []


@pytest.mark.parametrize(
    "question",
    [
        "clay & | ! <-> :*",
        "'clay' \"clay\" \\clay\\",
        "it's clay); DROP TABLE matches; --",
        "clay http://example.com/a?b=1&c=2 %s :name {x}",
        "clay 🎾 šljaka",
    ],
)
def test_special_characters_are_only_text(add_match, search, question):
    match = add_match(surface="clay")

    assert search(question) == [match]
