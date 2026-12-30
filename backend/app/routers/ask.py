from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.claude import AskClaude, get_ask_claude
from app.config import settings
from app.database import get_db
from app.models import User
from app.schemas import AskRequest, AskResponse
from app.security import get_current_user
from app.services import ask

router = APIRouter(prefix="/api/ask", tags=["ask"])


@router.post("", response_model=AskResponse)
def ask_question(
    body: AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    ask_claude: AskClaude | None = Depends(get_ask_claude),
) -> ask.Answer:
    return ask.answer_question(
        db,
        current_user.id,
        body.question,
        ask_claude,
        today=datetime.now(settings.app_timezone).date(),
        daily_limit=settings.ask_daily_limit,
    )
