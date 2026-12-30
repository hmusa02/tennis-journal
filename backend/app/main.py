from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.claude import ClaudeError
from app.config import settings
from app.routers import ask, auth, courts, health, matches, opponents, reminders, tags
from app.services.errors import (
    AskNotConfiguredError,
    ConflictError,
    DailyLimitError,
    NotFoundError,
    UnknownIdError,
)

app = FastAPI(title="Tennis Journal API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
def validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    """The standard 422 body without `input`, which would repeat a submitted password."""
    errors = [{key: value for key, value in e.items() if key != "input"} for e in error.errors()]
    return JSONResponse({"detail": jsonable_encoder(errors)}, status.HTTP_422_UNPROCESSABLE_CONTENT)


@app.exception_handler(NotFoundError)
def not_found(request: Request, error: NotFoundError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status.HTTP_404_NOT_FOUND)


@app.exception_handler(ConflictError)
def conflict(request: Request, error: ConflictError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status.HTTP_409_CONFLICT)


@app.exception_handler(UnknownIdError)
def unknown_id(request: Request, error: UnknownIdError) -> JSONResponse:
    """The same list shape as a validation error, so clients can find the field."""
    detail = [{"type": "unknown_id", "loc": ["body", error.field], "msg": str(error)}]
    return JSONResponse({"detail": detail}, status.HTTP_422_UNPROCESSABLE_CONTENT)


@app.exception_handler(DailyLimitError)
def daily_limit(request: Request, error: DailyLimitError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status.HTTP_429_TOO_MANY_REQUESTS)


@app.exception_handler(ClaudeError)
def claude_failed(request: Request, error: ClaudeError) -> JSONResponse:
    detail = "Your question could not be answered right now. Please try again later."
    return JSONResponse({"detail": detail}, status.HTTP_502_BAD_GATEWAY)


@app.exception_handler(AskNotConfiguredError)
def ask_not_configured(request: Request, error: AskNotConfiguredError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status.HTTP_503_SERVICE_UNAVAILABLE)


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(opponents.router)
app.include_router(courts.router)
app.include_router(tags.router)
app.include_router(matches.router)
app.include_router(reminders.router)
app.include_router(ask.router)
