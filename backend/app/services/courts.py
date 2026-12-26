from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.models import Court
from app.schemas import CourtRequest
from app.services.common import commit_or_conflict, get_owned, list_by_name

NAME_TAKEN = "You already have a court with this name"
HAS_MATCHES = "This court has matches and cannot be deleted"


def list_courts(db: Session, user_id: int) -> Sequence[Court]:
    return list_by_name(db, user_id, Court)


def get_court(db: Session, user_id: int, court_id: int) -> Court:
    return get_owned(db, user_id, Court, court_id)


def create_court(db: Session, user_id: int, data: CourtRequest) -> Court:
    court = Court(user_id=user_id, name=data.name, surface=data.surface)
    db.add(court)
    commit_or_conflict(db, NAME_TAKEN)
    return court


def update_court(db: Session, user_id: int, court_id: int, data: CourtRequest) -> Court:
    court = get_court(db, user_id, court_id)
    court.name = data.name
    court.surface = data.surface
    commit_or_conflict(db, NAME_TAKEN)
    return court


def delete_court(db: Session, user_id: int, court_id: int) -> None:
    db.delete(get_court(db, user_id, court_id))
    commit_or_conflict(db, HAS_MATCHES)
