from collections.abc import Sequence
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import Row
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.schemas import ReminderResponse
from app.security import require_reminder_key
from app.services import reminders

router = APIRouter(
    prefix="/api/reminders", tags=["reminders"], dependencies=[Depends(require_reminder_key)]
)


@router.get("/tomorrow", response_model=list[ReminderResponse])
def list_reminders(db: Session = Depends(get_db)) -> Sequence[Row]:
    return reminders.list_reminders(db, datetime.now(timezone.utc), settings.app_timezone)
