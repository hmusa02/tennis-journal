from collections.abc import Sequence

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Court, User
from app.schemas import CourtRequest, CourtResponse, RowId
from app.security import get_current_user
from app.services import courts

router = APIRouter(prefix="/api/courts", tags=["courts"])


@router.get("", response_model=list[CourtResponse])
def list_courts(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Sequence[Court]:
    return courts.list_courts(db, current_user.id)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=CourtResponse)
def create_court(
    body: CourtRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Court:
    return courts.create_court(db, current_user.id, body)


@router.get("/{court_id}", response_model=CourtResponse)
def get_court(
    court_id: RowId,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Court:
    return courts.get_court(db, current_user.id, court_id)


@router.put("/{court_id}", response_model=CourtResponse)
def update_court(
    court_id: RowId,
    body: CourtRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Court:
    return courts.update_court(db, current_user.id, court_id, body)


@router.delete("/{court_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_court(
    court_id: RowId,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    courts.delete_court(db, current_user.id, court_id)
