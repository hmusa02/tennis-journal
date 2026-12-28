"""Reminders for the n8n workflow: the only query that reads the matches of all users."""

from collections.abc import Sequence
from datetime import date, datetime, timedelta, tzinfo

from sqlalchemy import Row, select
from sqlalchemy.orm import Session

from app.models import Court, Match, Opponent, User


def tomorrow(now: datetime, timezone: tzinfo) -> date:
    return now.astimezone(timezone).date() + timedelta(days=1)


def list_reminders(db: Session, now: datetime, timezone: tzinfo) -> Sequence[Row]:
    """Tomorrow's planned matches with the player's email, and nothing private like notes."""
    return db.execute(
        select(
            User.email,
            Opponent.name.label("opponent"),
            Court.name.label("court"),
            Court.surface,
            Match.match_date,
        )
        .select_from(Match)
        .join(User, User.id == Match.user_id)
        .join(Match.opponent)
        .join(Match.court)
        .where(Match.status == "planned", Match.match_date == tomorrow(now, timezone))
        .order_by(Match.id)
    ).all()
