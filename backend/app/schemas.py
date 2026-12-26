from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints
from pydantic_core import PydanticCustomError

from app.models import SURFACES

PASSWORD_MIN_CHARACTERS = 8
PASSWORD_MAX_BYTES = 72  # the bcrypt limit
TAG_NAME_MAX_CHARACTERS = 30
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
