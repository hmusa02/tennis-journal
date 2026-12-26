from collections.abc import Sequence

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Match, User
from app.schemas import MatchRequest, MatchResponse, RowId
from app.security import get_current_user
from app.services import matches

router = APIRouter(prefix="/api/matches", tags=["matches"])


@router.get("", response_model=list[MatchResponse])
def list_matches(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Sequence[Match]:
    return matches.list_matches(db, current_user.id)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=MatchResponse)
def create_match(
    body: MatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Match:
    return matches.create_match(db, current_user.id, body)


@router.get("/{match_id}", response_model=MatchResponse)
def get_match(
    match_id: RowId,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Match:
    return matches.get_match(db, current_user.id, match_id)


@router.put("/{match_id}", response_model=MatchResponse)
def update_match(
    match_id: RowId,
    body: MatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Match:
    return matches.update_match(db, current_user.id, match_id, body)


@router.delete("/{match_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_match(
    match_id: RowId,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    matches.delete_match(db, current_user.id, match_id)
