from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest

from app.models import User
from app.services.ask import count_question
from app.services.errors import DailyLimitError

TODAY = date(2026, 12, 30)


def count_of(db, user) -> tuple[date | None, int]:
    return db.query(User.ask_date, User.ask_count).filter(User.id == user.id).one()


def test_a_new_user_has_asked_nothing(db, user):
    assert count_of(db, user) == (None, 0)


def test_the_last_allowed_question_passes_and_the_next_is_refused(db, user):
    for _ in range(3):
        count_question(db, user.id, TODAY, daily_limit=3)

    with pytest.raises(DailyLimitError, match=r"daily limit of questions \(3\).*tomorrow"):
        count_question(db, user.id, TODAY, daily_limit=3)
    assert count_of(db, user) == (TODAY, 3)


def test_the_next_day_starts_again(db, user):
    count_question(db, user.id, TODAY, daily_limit=1)
    tomorrow = TODAY + timedelta(days=1)

    count_question(db, user.id, tomorrow, daily_limit=1)

    assert count_of(db, user) == (tomorrow, 1)
    with pytest.raises(DailyLimitError):
        count_question(db, user.id, tomorrow, daily_limit=1)


def test_every_user_has_their_own_count(db, user, other_user):
    count_question(db, user.id, TODAY, daily_limit=1)

    count_question(db, other_user.id, TODAY, daily_limit=1)

    assert count_of(db, user) == count_of(db, other_user) == (TODAY, 1)


def test_parallel_questions_cannot_pass_the_limit(db, user, test_session_factory):
    def ask(_) -> bool:
        with test_session_factory() as session:
            try:
                count_question(session, user.id, TODAY, daily_limit=3)
            except DailyLimitError:
                return False
            return True

    with ThreadPoolExecutor(max_workers=10) as pool:
        allowed = list(pool.map(ask, range(10)))

    assert allowed.count(True) == 3
    assert count_of(db, user) == (TODAY, 3)
