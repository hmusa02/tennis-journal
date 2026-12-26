from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.models import Opponent
from app.schemas import OpponentRequest
from app.services.common import commit_or_conflict, get_owned, list_by_name

NAME_TAKEN = "You already have an opponent with this name"
HAS_MATCHES = "This opponent has matches and cannot be deleted"


def list_opponents(db: Session, user_id: int) -> Sequence[Opponent]:
    return list_by_name(db, user_id, Opponent)


def get_opponent(db: Session, user_id: int, opponent_id: int) -> Opponent:
    return get_owned(db, user_id, Opponent, opponent_id)


def create_opponent(db: Session, user_id: int, data: OpponentRequest) -> Opponent:
    opponent = Opponent(user_id=user_id, name=data.name)
    db.add(opponent)
    commit_or_conflict(db, NAME_TAKEN)
    return opponent


def update_opponent(
    db: Session, user_id: int, opponent_id: int, data: OpponentRequest
) -> Opponent:
    opponent = get_opponent(db, user_id, opponent_id)
    opponent.name = data.name
    commit_or_conflict(db, NAME_TAKEN)
    return opponent


def delete_opponent(db: Session, user_id: int, opponent_id: int) -> None:
    db.delete(get_opponent(db, user_id, opponent_id))
    commit_or_conflict(db, HAS_MATCHES)
