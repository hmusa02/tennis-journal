from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.models import Tag
from app.schemas import TagRequest
from app.services.common import commit_or_conflict, get_owned, list_by_name

NAME_TAKEN = "You already have a tag with this name"


def list_tags(db: Session, user_id: int) -> Sequence[Tag]:
    return list_by_name(db, user_id, Tag)


def get_tag(db: Session, user_id: int, tag_id: int) -> Tag:
    return get_owned(db, user_id, Tag, tag_id)


def create_tag(db: Session, user_id: int, data: TagRequest) -> Tag:
    tag = Tag(user_id=user_id, name=data.name)
    db.add(tag)
    commit_or_conflict(db, NAME_TAKEN)
    return tag


def update_tag(db: Session, user_id: int, tag_id: int, data: TagRequest) -> Tag:
    tag = get_tag(db, user_id, tag_id)
    tag.name = data.name
    commit_or_conflict(db, NAME_TAKEN)
    return tag


def delete_tag(db: Session, user_id: int, tag_id: int) -> None:
    """The database removes the tag from its matches (ON DELETE CASCADE)."""
    db.delete(get_tag(db, user_id, tag_id))
    db.commit()
