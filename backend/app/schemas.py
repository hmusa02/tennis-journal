import re
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints
from pydantic_core import PydanticCustomError

from app.models import SURFACES

PASSWORD_MIN_CHARACTERS = 8
PASSWORD_MAX_BYTES = 72  # the bcrypt limit
TAG_NAME_MAX_CHARACTERS = 30
NOTES_MAX_CHARACTERS = 2000
QUESTION_MIN_CHARACTERS = 3
QUESTION_MAX_CHARACTERS = 500
# One to five sets like 6-4 or 7-6(5). [0-9], because \d also matches other scripts' digits.
SET_PATTERN = r"[0-9]{1,2}-[0-9]{1,2}(\([0-9]{1,2}\))?"
SCORE_PATTERN = re.compile(rf"{SET_PATTERN}( {SET_PATTERN}){{0,4}}")
MAX_ID = 2**31 - 1  # the PostgreSQL integer limit


def check_password_length(password: str) -> str:
    if len(password) < PASSWORD_MIN_CHARACTERS:
        raise PydanticCustomError(
            "password_too_short", f"Password must be at least {PASSWORD_MIN_CHARACTERS} characters"
        )
    if len(password.encode()) > PASSWORD_MAX_BYTES:
        raise PydanticCustomError(
            "password_too_long",
            f"Password must be at most {PASSWORD_MAX_BYTES} bytes "
            "(letters like č and emoji count as more than one)",
        )
    return password


def refuse_nul(text: str) -> str:
    """PostgreSQL cannot store the NUL character."""
    if "\0" in text:
        raise PydanticCustomError("nul_character", "Text must not contain the NUL character")
    return text


def normalize_tag_name(name: str) -> str:
    """Lowercase first, then check the length, because lowercasing can add characters."""
    name = name.lower()
    if not 1 <= len(name) <= TAG_NAME_MAX_CHARACTERS:
        raise PydanticCustomError(
            "tag_name_length", f"Tag name must have 1 to {TAG_NAME_MAX_CHARACTERS} characters"
        )
    return name


def empty_to_none(text: str) -> str | None:
    return text or None


def check_score_format(score: str | None) -> str | None:
    if score is not None and not SCORE_PATTERN.fullmatch(score):
        raise PydanticCustomError(
            "score_format", "Score must be one to five sets, for example 6-4 3-6 7-6(5)"
        )
    return score


# EmailStr validates and trims; emails are stored and matched in lowercase.
Email = Annotated[EmailStr, AfterValidator(str.lower)]
NewPassword = Annotated[str, AfterValidator(check_password_length)]
RowId = Annotated[int, Field(ge=1, le=MAX_ID)]
Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
    AfterValidator(refuse_nul),
]
TagName = Annotated[
    str,
    StringConstraints(strip_whitespace=True),
    AfterValidator(refuse_nul),
    AfterValidator(normalize_tag_name),
]
Surface = Literal[SURFACES]
Score = Annotated[
    str,
    StringConstraints(strip_whitespace=True),
    AfterValidator(empty_to_none),
    AfterValidator(check_score_format),
]
Notes = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=NOTES_MAX_CHARACTERS),
    AfterValidator(refuse_nul),
    AfterValidator(empty_to_none),
]

Question = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=QUESTION_MIN_CHARACTERS,
        max_length=QUESTION_MAX_CHARACTERS,
    ),
    AfterValidator(refuse_nul),
]


class RegisterRequest(BaseModel):
    email: Email
    password: NewPassword


class LoginRequest(BaseModel):
    email: Email
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class OpponentRequest(BaseModel):
    name: Name


class OpponentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class CourtRequest(BaseModel):
    name: Name
    surface: Surface


class CourtResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    surface: Surface


class TagRequest(BaseModel):
    name: TagName


class TagResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class MatchRequest(BaseModel):
    opponent_id: RowId
    court_id: RowId
    match_date: date
    score: Score | None = None
    notes: Notes | None = None
    tag_ids: list[RowId] = []


class MatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    match_date: date
    score: str | None
    notes: str | None
    status: Literal["planned", "played"]
    opponent: OpponentResponse
    court: CourtResponse
    tags: list[TagResponse]
    created_at: datetime
    updated_at: datetime


class AskRequest(BaseModel):
    question: Question


class AskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    answer: str
    sources: list[MatchResponse]


class ReminderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    email: str
    opponent: str
    court: str
    surface: Surface
    match_date: date
