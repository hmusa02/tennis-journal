from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr
from pydantic_core import PydanticCustomError

PASSWORD_MIN_CHARACTERS = 8
PASSWORD_MAX_BYTES = 72  # the bcrypt limit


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


# EmailStr validates and trims; emails are stored and matched in lowercase.
Email = Annotated[EmailStr, AfterValidator(str.lower)]
NewPassword = Annotated[str, AfterValidator(check_password_length)]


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
