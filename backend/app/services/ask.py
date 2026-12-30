"""Questions about the journal: finds the matches that an answer is based on."""

from collections.abc import Sequence
from datetime import date
from typing import NamedTuple

from sqlalchemy import ColumnElement, Text, case, cast, func, or_, select, update
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.orm import Session, joinedload, selectinload

from app.claude import AskClaude
from app.models import Court, Match, Opponent, Tag, User, match_result, match_tags
from app.services.errors import AskNotConfiguredError, DailyLimitError

MAX_SOURCES = 5
# "english" finds "winning" with "win", but not with "won".
RESULT_WORDS = {"won": "won win", "lost": "lost lose loss"}

NOTHING_FOUND = (
    "I found nothing about this in your journal. Try other words, for example the name of an "
    "opponent or court, a surface or a tag."
)


class Answer(NamedTuple):
    answer: str
    sources: Sequence[Match]


def answer_question(
    db: Session,
    user_id: int,
    question: str,
    ask_claude: AskClaude | None,
    today: date,
    daily_limit: int,
) -> Answer:
    """Answer from the user's own matches. `ask_claude` is None if there is no API key."""
    matches = find_matches(db, user_id, question)
    if not matches:
        return Answer(NOTHING_FOUND, [])
    if ask_claude is None:
        raise AskNotConfiguredError("Asking questions is not set up on this server")
    # Counted before the call, because a failed call can cost money too.
    count_question(db, user_id, today, daily_limit)
    return Answer(ask_claude(question, matches, today), matches)


def find_matches(db: Session, user_id: int, question: str) -> Sequence[Match]:
    """The user's best matches that share at least one word with the question."""
    document = func.to_tsvector(
        "english",
        func.concat_ws(
            " ",
            Match.notes,
            Opponent.name,
            Court.name,
            Court.surface,
            tag_names(),
            result_words(db, user_id),
        ),
    )
    query = any_word(question)
    return db.scalars(
        select(Match)
        .join(Match.opponent)
        .join(Match.court)
        .where(Match.user_id == user_id, document.bool_op("@@")(query))
        .order_by(func.ts_rank(document, query).desc(), Match.match_date.desc(), Match.id.desc())
        .limit(MAX_SOURCES)
        .options(joinedload(Match.opponent), joinedload(Match.court), selectinload(Match.tags))
    ).all()


def any_word(question: str) -> ColumnElement:
    """The words of the question joined with OR. PostgreSQL itself joins them with AND."""
    all_words = cast(func.plainto_tsquery("english", question), Text)
    return cast(func.replace(all_words, " & ", " | "), TSQUERY)


def tag_names() -> ColumnElement:
    return (
        select(func.string_agg(Tag.name, " "))
        .join(match_tags, match_tags.c.tag_id == Tag.id)
        .where(match_tags.c.match_id == Match.id)
        .correlate(Match)
        .scalar_subquery()
    )


def result_words(db: Session, user_id: int) -> ColumnElement:
    """Search words for the result, which is not stored but follows from the score."""
    scores = db.scalars(
        select(Match.score).where(Match.user_id == user_id, Match.score.is_not(None)).distinct()
    ).all()
    return case(
        *(
            (Match.score.in_([score for score in scores if match_result(score) == result]), words)
            for result, words in RESULT_WORDS.items()
        )
    )


def count_question(db: Session, user_id: int, today: date, daily_limit: int) -> None:
    """Count one question, or raise DailyLimitError if the user has none left today.

    A single UPDATE checks and counts, so parallel requests cannot pass the limit.
    """
    counted = db.scalar(
        update(User)
        .where(
            User.id == user_id,
            or_(User.ask_date.is_distinct_from(today), User.ask_count < daily_limit),
        )
        .values(
            ask_date=today,
            ask_count=case((User.ask_date == today, User.ask_count + 1), else_=1),
        )
        .returning(User.id),
        execution_options={"synchronize_session": False},
    )
    db.commit()
    if counted is None:
        raise DailyLimitError(
            f"You have reached the daily limit of questions ({daily_limit}). Try again tomorrow."
        )
