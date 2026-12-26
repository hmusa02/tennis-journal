from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import Court, Match, Opponent, Tag, match_status
from app.schemas import MatchRequest
from app.services.common import get_owned
from app.services.errors import NotFoundError, UnknownIdError


def list_matches(db: Session, user_id: int) -> Sequence[Match]:
    """Newest first, with everything the response needs in a fixed number of queries."""
    return db.scalars(
        select(Match)
        .where(Match.user_id == user_id)
        .order_by(Match.match_date.desc(), Match.id.desc())
        .options(joinedload(Match.opponent), joinedload(Match.court), selectinload(Match.tags))
    ).all()


def get_match(db: Session, user_id: int, match_id: int) -> Match:
    return get_owned(db, user_id, Match, match_id)


def create_match(db: Session, user_id: int, data: MatchRequest) -> Match:
    match = Match(user_id=user_id)
    replace_match_data(db, user_id, match, data)
    db.add(match)
    db.commit()
    return match


def update_match(db: Session, user_id: int, match_id: int, data: MatchRequest) -> Match:
    """Replace the whole match: what is missing in the request is cleared."""
    match = get_match(db, user_id, match_id)
    replace_match_data(db, user_id, match, data)
    # Set by hand, because a change of tags alone does not touch the matches row.
    match.updated_at = func.now()
    db.commit()
    return match


def delete_match(db: Session, user_id: int, match_id: int) -> None:
    db.delete(get_match(db, user_id, match_id))
    db.commit()


def replace_match_data(db: Session, user_id: int, match: Match, data: MatchRequest) -> None:
    opponent = get_referenced(db, user_id, Opponent, "opponent_id", data.opponent_id)
    court = get_referenced(db, user_id, Court, "court_id", data.court_id)
    tags = get_referenced_tags(db, user_id, data.tag_ids)

    match.opponent = opponent
    match.court = court
    match.tags = tags
    match.match_date = data.match_date
    match.score = data.score
    match.notes = data.notes
    match.status = match_status(data.score)


def get_referenced[Row: (Opponent, Court)](
    db: Session, user_id: int, model: type[Row], field: str, row_id: int
) -> Row:
    try:
        return get_owned(db, user_id, model, row_id)
    except NotFoundError as error:
        raise UnknownIdError(field, str(error)) from error


def get_referenced_tags(db: Session, user_id: int, tag_ids: list[int]) -> list[Tag]:
    unique_ids = set(tag_ids)
    tags = db.scalars(
        select(Tag).where(Tag.id.in_(unique_ids), Tag.user_id == user_id).order_by(Tag.name)
    ).all()
    if len(tags) != len(unique_ids):
        raise UnknownIdError("tag_ids", "Tag not found")
    return list(tags)
