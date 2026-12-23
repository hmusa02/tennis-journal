import re
from collections import Counter
from datetime import date, timedelta

import bcrypt
import pytest
from sqlalchemy import func, select

from app import seed as seed_module
from app.models import Court, Match, Opponent, Tag, User, match_tags
from app.seed import DEMO_EMAIL, DEMO_PASSWORD, seed

TODAY = date(2026, 12, 23)

# The score format from specs/tech-stack.md, which the API enforces in phase 4.
SCORE_FORMAT = re.compile(r"^\d{1,2}-\d{1,2}(\(\d{1,2}\))?( \d{1,2}-\d{1,2}(\(\d{1,2}\))?){0,4}$")


def counts(db) -> dict[str, int]:
    return {
        model.__tablename__: db.scalar(select(func.count()).select_from(model))
        for model in (User, Opponent, Court, Tag, Match)
    } | {"match_tags": db.scalar(select(func.count()).select_from(match_tags))}


def matches(db) -> list[Match]:
    return db.scalars(select(Match).order_by(Match.match_date)).all()


def test_seed_creates_the_demo_data(db):
    assert seed(db, TODAY) is True

    assert counts(db) == {
        "users": 1, "opponents": 4, "courts": 4, "tags": 5, "matches": 8, "match_tags": 14,
    }


def test_all_seeded_rows_belong_to_the_demo_user(db):
    seed(db, TODAY)
    demo_id = db.scalar(select(User.id).where(User.email == DEMO_EMAIL))

    for model in (Opponent, Court, Tag, Match):
        assert set(db.scalars(select(model.user_id))) == {demo_id}


def test_six_played_and_two_planned_matches_one_tomorrow(db):
    seed(db, TODAY)
    played = [m for m in matches(db) if m.status == "played"]
    planned = [m for m in matches(db) if m.status == "planned"]

    assert len(played) == 6 and all(m.score and m.notes and m.tags for m in played)
    assert all(m.match_date < TODAY for m in played)
    assert len(planned) == 2 and all(m.score is None for m in planned)
    assert sorted(m.match_date for m in planned) == [TODAY + timedelta(days=1), TODAY + timedelta(days=7)]


def test_played_matches_have_one_to_three_tags_and_one_has_exactly_two(db):
    seed(db, TODAY)
    tag_counts = [len(m.tags) for m in matches(db) if m.status == "played"]

    assert all(1 <= n <= 3 for n in tag_counts)
    assert 2 in tag_counts


def test_played_matches_use_every_surface(db):
    seed(db, TODAY)
    surfaces = {m.court.surface for m in matches(db) if m.status == "played"}

    assert surfaces == {"hard", "clay", "grass", "carpet"}


def test_clay_notes_share_a_recurring_problem(db):
    seed(db, TODAY)
    clay_notes = [m.notes for m in matches(db) if m.court.surface == "clay" and m.status == "played"]

    assert len(clay_notes) >= 3
    assert sum("clay" in note.lower() for note in clay_notes) >= 3


def test_seeded_scores_use_the_api_score_format(db):
    seed(db, TODAY)

    for match in matches(db):
        assert match.score is None or SCORE_FORMAT.match(match.score), match.score


def test_demo_password_verifies(db):
    seed(db, TODAY)
    password_hash = db.scalar(select(User.password_hash))

    assert bcrypt.checkpw(DEMO_PASSWORD.encode(), password_hash.encode())


def test_running_the_seed_twice_changes_nothing(db):
    seed(db, TODAY)
    before = counts(db)
    tag_links_before = Counter(db.execute(select(match_tags.c.match_id, match_tags.c.tag_id)).all())

    assert seed(db, TODAY + timedelta(days=5)) is False

    assert counts(db) == before
    assert Counter(db.execute(select(match_tags.c.match_id, match_tags.c.tag_id)).all()) == tag_links_before


def test_main_seeds_once_then_reports_nothing_to_do(monkeypatch, capsys, test_session_factory):
    monkeypatch.setattr(seed_module.settings, "app_env", "development")
    monkeypatch.setattr(seed_module, "SessionLocal", test_session_factory)

    assert seed_module.main() == 0
    assert "Seeded demo data" in capsys.readouterr().out
    assert seed_module.main() == 0
    assert "nothing to do" in capsys.readouterr().out


def test_main_refuses_in_production_without_opening_a_session(monkeypatch, capsys, db):
    def no_session():
        pytest.fail("the seed opened a database session in production")

    monkeypatch.setattr(seed_module.settings, "app_env", "production")
    monkeypatch.setattr(seed_module, "SessionLocal", no_session)

    assert seed_module.main() == 1
    assert "Refusing to seed" in capsys.readouterr().err
    assert db.scalar(select(func.count()).select_from(User)) == 0
