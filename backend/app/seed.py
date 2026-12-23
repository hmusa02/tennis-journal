"""Development seed data: run `python -m app.seed` from backend/.

Idempotent (does nothing if the demo user exists) and refuses to run when
APP_ENV=production, so seed data never reaches the production database.
"""

import sys
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.models import Court, Match, Opponent, Tag, User, match_status
from app.security import hash_password

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "tennis-demo"

OPPONENTS = ("Ana", "Marko", "Lejla", "Emir")
COURTS = (
    ("City Clay Court", "clay"),
    ("Club Hard Court", "hard"),
    ("Park Grass Court", "grass"),
    ("Indoor Carpet Hall", "carpet"),
)
TAGS = ("serve", "backhand", "league", "windy", "nerves")


@dataclass(frozen=True)
class DemoMatch:
    days_from_today: int
    opponent: str
    court: str
    score: str | None
    notes: str | None
    tags: tuple[str, ...]


MATCHES = (
    DemoMatch(
        -42, "Ana", "City Clay Court", "4-6 3-6",
        "Struggled to move on clay: I slid late into wide balls and never recovered in time. "
        "My second serve sat up and Ana attacked it with heavy topspin to my backhand.",
        ("serve", "backhand"),
    ),
    DemoMatch(
        -35, "Marko", "Club Hard Court", "6-3 6-4",
        "League match. High first-serve percentage and I came to the net often. "
        "Marko had trouble with my low slices.",
        ("league", "serve"),
    ),
    DemoMatch(
        -28, "Lejla", "City Clay Court", "6-7(4) 4-6",
        "Clay again: long rallies, I got impatient and went for too much too early. "
        "Need to build the point instead of ending it. Two double faults at 5-5.",
        ("nerves", "serve", "backhand"),
    ),
    DemoMatch(
        -17, "Emir", "Park Grass Court", "7-5 6-2",
        "The low bounce suited my slice backhand. Very windy in the second set, "
        "so I shortened my toss and it worked.",
        ("windy", "backhand"),
    ),
    DemoMatch(
        -9, "Ana", "Indoor Carpet Hall", "6-4 5-7 10-8",
        "The fast court helped my serve. Lost focus in the second set but stayed calm "
        "in the match tiebreak.",
        ("serve", "nerves"),
    ),
    DemoMatch(
        -3, "Marko", "City Clay Court", "3-6 6-4 4-6",
        "On clay my movement is still the problem: late recovery after wide balls, and I did "
        "not attack short balls. Lost the deciding set from 4-2 up.",
        ("league", "nerves"),
    ),
    DemoMatch(
        1, "Lejla", "City Clay Court", None,
        "Plan: stay patient, play higher over the net and recover to the middle after wide balls.",
        ("league",),
    ),
    DemoMatch(7, "Emir", "Club Hard Court", None, None, ()),
)


def seed(db: Session, today: date) -> bool:
    """Insert the demo data in one transaction. Returns False if it already exists."""
    if db.scalar(select(User.id).where(User.email == DEMO_EMAIL)) is not None:
        return False

    user = User(email=DEMO_EMAIL, password_hash=hash_password(DEMO_PASSWORD))
    db.add(user)
    db.flush()

    opponents = {name: Opponent(user_id=user.id, name=name) for name in OPPONENTS}
    courts = {name: Court(user_id=user.id, name=name, surface=surface) for name, surface in COURTS}
    tags = {name: Tag(user_id=user.id, name=name) for name in TAGS}
    db.add_all([*opponents.values(), *courts.values(), *tags.values()])
    db.add_all(
        Match(
            user_id=user.id,
            opponent=opponents[demo.opponent],
            court=courts[demo.court],
            match_date=today + timedelta(days=demo.days_from_today),
            score=demo.score,
            notes=demo.notes,
            status=match_status(demo.score),
            tags=[tags[name] for name in demo.tags],
        )
        for demo in MATCHES
    )
    db.commit()
    return True


def main() -> int:
    if settings.app_env == "production":
        print("Refusing to seed: APP_ENV is production.", file=sys.stderr)
        return 1

    with SessionLocal() as db:
        created = seed(db, date.today())

    if created:
        print(f"Seeded demo data. Log in as {DEMO_EMAIL} / {DEMO_PASSWORD}.")
    else:
        print(f"{DEMO_EMAIL} already exists; nothing to do.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
