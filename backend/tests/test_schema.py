"""The database itself enforces the rules from the phase 2 requirements.

Each test breaks one rule and checks that PostgreSQL refuses it with the
constraint named in specs/2026-12-23-database/requirements.md.
"""

from datetime import date

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Court, Match, Opponent, Tag, User, match_status, match_tags


def add_user(db: Session, email: str = "player@example.com") -> User:
    user = User(email=email, password_hash="not-a-real-hash")
    db.add(user)
    db.flush()
    return user


def add_opponent(db: Session, user: User, name: str = "Ana") -> Opponent:
    opponent = Opponent(user_id=user.id, name=name)
    db.add(opponent)
    db.flush()
    return opponent


def add_court(db: Session, user: User, name: str = "City Clay Court", surface: str = "clay") -> Court:
    court = Court(user_id=user.id, name=name, surface=surface)
    db.add(court)
    db.flush()
    return court


def add_tag(db: Session, user: User, name: str = "serve") -> Tag:
    tag = Tag(user_id=user.id, name=name)
    db.add(tag)
    db.flush()
    return tag


def add_match(
    db: Session,
    user: User,
    opponent: Opponent,
    court: Court,
    score: str | None = None,
    tags: list[Tag] | None = None,
) -> Match:
    match = Match(
        user_id=user.id,
        opponent_id=opponent.id,
        court_id=court.id,
        match_date=date(2026, 12, 1),
        score=score,
        status=match_status(score),
        tags=tags or [],
    )
    db.add(match)
    db.flush()
    return match


def assert_refused(db: Session, constraint: str, statement=None) -> None:
    """Flush (or run `statement`) and expect PostgreSQL to refuse it with `constraint`."""
    with pytest.raises(IntegrityError) as error:
        if statement is None:
            db.flush()
        else:
            db.execute(statement)
    db.rollback()
    assert error.value.orig.diag.constraint_name == constraint


def count(db: Session, table) -> int:
    return db.scalar(select(func.count()).select_from(table))


# users


def test_duplicate_email_is_refused(db):
    add_user(db, "ana@example.com")
    db.add(User(email="ana@example.com", password_hash="h"))

    assert_refused(db, "uq_users_email")


@pytest.mark.parametrize("email", ["Ana@example.com", " ana@example.com", "ana@example.com ", ""])
def test_email_must_be_lowercase_and_trimmed(db, email):
    db.add(User(email=email, password_hash="h"))

    assert_refused(db, "ck_users_email_normalized")


# names


@pytest.mark.parametrize("name", ["", " Ana", "Ana ", "  "])
def test_opponent_name_must_be_trimmed_and_not_empty(db, name):
    user = add_user(db)
    db.add(Opponent(user_id=user.id, name=name))

    assert_refused(db, "ck_opponents_name_trimmed")


@pytest.mark.parametrize("name", ["", " Club", "Club "])
def test_court_name_must_be_trimmed_and_not_empty(db, name):
    user = add_user(db)
    db.add(Court(user_id=user.id, name=name, surface="hard"))

    assert_refused(db, "ck_courts_name_trimmed")


@pytest.mark.parametrize("name", ["", " serve", "serve ", "Serve", "SERVE"])
def test_tag_name_must_be_lowercase_trimmed_and_not_empty(db, name):
    user = add_user(db)
    db.add(Tag(user_id=user.id, name=name))

    assert_refused(db, "ck_tags_name_normalized")


# unique names per user


@pytest.mark.parametrize("second_name", ["Ana", "ana", "ANA"])
def test_opponent_names_are_unique_per_user_ignoring_case(db, second_name):
    user = add_user(db)
    add_opponent(db, user, "Ana")
    db.add(Opponent(user_id=user.id, name=second_name))

    assert_refused(db, "uq_opponents_user_id_lower_name")


@pytest.mark.parametrize("second_name", ["City Clay Court", "city clay court"])
def test_court_names_are_unique_per_user_ignoring_case(db, second_name):
    user = add_user(db)
    add_court(db, user, "City Clay Court")
    db.add(Court(user_id=user.id, name=second_name, surface="hard"))

    assert_refused(db, "uq_courts_user_id_lower_name")


def test_duplicate_tag_name_is_refused(db):
    user = add_user(db)
    add_tag(db, user, "serve")
    db.add(Tag(user_id=user.id, name="serve"))

    assert_refused(db, "uq_tags_user_id_name")


def test_two_users_can_use_the_same_names(db):
    first, second = add_user(db, "a@example.com"), add_user(db, "b@example.com")
    for user in (first, second):
        add_opponent(db, user, "Ana")
        add_court(db, user, "City Clay Court")
        add_tag(db, user, "serve")
    db.commit()

    assert count(db, Opponent) == count(db, Court) == count(db, Tag) == 2


# surface


@pytest.mark.parametrize("surface", ["hard", "clay", "grass", "carpet"])
def test_every_listed_surface_is_accepted(db, surface):
    add_court(db, add_user(db), name=f"{surface} court", surface=surface)
    db.commit()


@pytest.mark.parametrize("surface", ["sand", "Clay", ""])
def test_other_surfaces_are_refused(db, surface):
    user = add_user(db)
    db.add(Court(user_id=user.id, name="Odd court", surface=surface))

    assert_refused(db, "ck_courts_surface")


# score and status


def test_match_status_follows_the_score():
    assert match_status(None) == "planned"
    assert match_status("") == "planned"
    assert match_status("6-4 6-3") == "played"


def test_planned_and_played_matches_are_accepted(db):
    user = add_user(db)
    opponent, court = add_opponent(db, user), add_court(db, user)
    add_match(db, user, opponent, court, score=None)
    add_match(db, user, opponent, court, score="6-4 3-6 7-6(5)")
    db.commit()

    statuses = db.scalars(select(Match.status).order_by(Match.id)).all()
    assert statuses == ["planned", "played"]


def test_empty_string_score_is_refused(db):
    user = add_user(db)
    match = add_match(db, user, add_opponent(db, user), add_court(db, user), score="6-4")
    match.score, match.status = "", "played"

    assert_refused(db, "ck_matches_score_not_empty")


def test_played_without_a_score_is_refused(db):
    user = add_user(db)
    match = add_match(db, user, add_opponent(db, user), add_court(db, user), score=None)
    match.status = "played"

    assert_refused(db, "ck_matches_status_follows_score")


def test_planned_with_a_score_is_refused(db):
    user = add_user(db)
    match = add_match(db, user, add_opponent(db, user), add_court(db, user), score=None)
    match.score = "6-1 6-1"

    assert_refused(db, "ck_matches_status_follows_score")


def test_clearing_the_score_with_the_helper_makes_the_match_planned_again(db):
    user = add_user(db)
    match = add_match(db, user, add_opponent(db, user), add_court(db, user), score="6-4")
    match.score = None
    match.status = match_status(match.score)
    db.commit()

    assert db.scalar(select(Match.status)) == "planned"


# ownership


def test_match_cannot_use_another_users_opponent(db):
    owner, other = add_user(db, "a@example.com"), add_user(db, "b@example.com")
    foreign_opponent = add_opponent(db, other)
    db.add(
        Match(
            user_id=owner.id,
            opponent_id=foreign_opponent.id,
            court_id=add_court(db, owner).id,
            match_date=date(2026, 12, 1),
            status="planned",
        )
    )

    assert_refused(db, "fk_matches_opponent_id_opponents")


def test_match_cannot_use_another_users_court(db):
    owner, other = add_user(db, "a@example.com"), add_user(db, "b@example.com")
    foreign_court = add_court(db, other)
    db.add(
        Match(
            user_id=owner.id,
            opponent_id=add_opponent(db, owner).id,
            court_id=foreign_court.id,
            match_date=date(2026, 12, 1),
            status="planned",
        )
    )

    assert_refused(db, "fk_matches_court_id_courts")


# deleting


def test_opponent_with_matches_cannot_be_deleted(db):
    user = add_user(db)
    opponent = add_opponent(db, user)
    add_match(db, user, opponent, add_court(db, user))
    db.commit()

    assert_refused(db, "fk_matches_opponent_id_opponents", delete(Opponent).where(Opponent.id == opponent.id))


def test_court_with_matches_cannot_be_deleted(db):
    user = add_user(db)
    court = add_court(db, user)
    add_match(db, user, add_opponent(db, user), court)
    db.commit()

    assert_refused(db, "fk_matches_court_id_courts", delete(Court).where(Court.id == court.id))


def test_opponent_and_court_without_matches_can_be_deleted(db):
    user = add_user(db)
    opponent, court = add_opponent(db, user), add_court(db, user)
    db.commit()

    db.execute(delete(Opponent).where(Opponent.id == opponent.id))
    db.execute(delete(Court).where(Court.id == court.id))
    db.commit()

    assert count(db, Opponent) == count(db, Court) == 0


def test_deleting_a_tag_removes_its_links_and_keeps_the_match(db):
    user = add_user(db)
    serve, windy = add_tag(db, user, "serve"), add_tag(db, user, "windy")
    match = add_match(db, user, add_opponent(db, user), add_court(db, user), tags=[serve, windy])
    db.commit()

    db.execute(delete(Tag).where(Tag.id == serve.id))
    db.commit()

    assert count(db, Match) == 1
    assert db.execute(select(match_tags.c.match_id, match_tags.c.tag_id)).all() == [(match.id, windy.id)]


def test_deleting_a_match_removes_its_tag_links(db):
    user = add_user(db)
    match = add_match(db, user, add_opponent(db, user), add_court(db, user), tags=[add_tag(db, user)])
    db.commit()

    db.execute(delete(Match).where(Match.id == match.id))
    db.commit()

    assert count(db, match_tags) == 0
    assert count(db, Tag) == 1


def test_deleting_a_user_removes_only_their_rows(db):
    users = [add_user(db, "a@example.com"), add_user(db, "b@example.com")]
    for user in users:
        tag = add_tag(db, user)
        add_match(db, user, add_opponent(db, user), add_court(db, user), score="6-0", tags=[tag])
    db.commit()

    db.execute(delete(User).where(User.id == users[0].id))
    db.commit()

    for model in (Opponent, Court, Tag, Match):
        assert db.scalars(select(model.user_id)).all() == [users[1].id]
    assert count(db, match_tags) == 1


# timestamps


def test_updated_at_changes_when_a_match_is_updated(db):
    user = add_user(db)
    match = add_match(db, user, add_opponent(db, user), add_court(db, user))
    db.commit()
    db.refresh(match)
    created_at, first_updated_at = match.created_at, match.updated_at

    match.notes = "Served well."
    db.commit()
    db.refresh(match)

    assert match.updated_at > first_updated_at
    assert match.created_at == created_at
