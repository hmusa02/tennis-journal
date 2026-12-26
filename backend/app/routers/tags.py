from collections.abc import Sequence

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Tag, User
from app.schemas import RowId, TagRequest, TagResponse
from app.security import get_current_user
from app.services import tags

router = APIRouter(prefix="/api/tags", tags=["tags"])


@router.get("", response_model=list[TagResponse])
def list_tags(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Sequence[Tag]:
    return tags.list_tags(db, current_user.id)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=TagResponse)
def create_tag(
    body: TagRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Tag:
    return tags.create_tag(db, current_user.id, body)


@router.get("/{tag_id}", response_model=TagResponse)
def get_tag(
    tag_id: RowId,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Tag:
    return tags.get_tag(db, current_user.id, tag_id)


@router.put("/{tag_id}", response_model=TagResponse)
def update_tag(
    tag_id: RowId,
    body: TagRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Tag:
    return tags.update_tag(db, current_user.id, tag_id, body)


@router.delete("/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tag(
    tag_id: RowId,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    tags.delete_tag(db, current_user.id, tag_id)
