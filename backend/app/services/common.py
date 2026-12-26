"""What opponents, courts and tags share. Every query is limited to one user."""

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Court, Match, Opponent, Tag
from app.services.errors import ConflictError, NotFoundError


def get_owned[Row: (Opponent, Court, Tag, Match)](
    db: Session, user_id: int, model: type[Row], row_id: int
) -> Row:
    row = db.scalar(select(model).where(model.id == row_id, model.user_id == user_id))
    if row is None:
        raise NotFoundError(f"{model.__name__} not found")
    return row


def list_by_name[Row: (Opponent, Court, Tag)](
    db: Session, user_id: int, model: type[Row]
) -> Sequence[Row]:
    return db.scalars(
        select(model).where(model.user_id == user_id).order_by(func.lower(model.name), model.id)
    ).all()


def commit_or_conflict(db: Session, message: str) -> None:
    """Commit, and report a refusal by a database constraint as a conflict."""
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise ConflictError(message) from error
