from collections.abc import Sequence

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Opponent, User
from app.schemas import OpponentRequest, OpponentResponse, RowId
from app.security import get_current_user
from app.services import opponents

router = APIRouter(prefix="/api/opponents", tags=["opponents"])


@router.get("", response_model=list[OpponentResponse])
def list_opponents(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Sequence[Opponent]:
    return opponents.list_opponents(db, current_user.id)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=OpponentResponse)
def create_opponent(
    body: OpponentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Opponent:
    return opponents.create_opponent(db, current_user.id, body)


@router.get("/{opponent_id}", response_model=OpponentResponse)
def get_opponent(
    opponent_id: RowId,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Opponent:
    return opponents.get_opponent(db, current_user.id, opponent_id)


@router.put("/{opponent_id}", response_model=OpponentResponse)
def update_opponent(
    opponent_id: RowId,
    body: OpponentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Opponent:
    return opponents.update_opponent(db, current_user.id, opponent_id, body)


@router.delete("/{opponent_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_opponent(
    opponent_id: RowId,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    opponents.delete_opponent(db, current_user.id, opponent_id)
