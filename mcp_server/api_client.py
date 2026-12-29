"""A small client of the Tennis Journal REST API for one user.

Every failure is raised as a ToolError, because the SDK shows only the text of a
ToolError to the agent and hides the text of any other exception.
"""

from datetime import date
from typing import Any, Literal

import httpx2
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, TypeAdapter

from config import Settings

# The deployed API sleeps when nobody uses it and needs about a minute to wake up.
TIMEOUT_SECONDS = 120
MAYBE_SAVED = " The match may have been saved. Check list_matches before you try again."

Status = Literal["planned", "played"]


class Opponent(BaseModel):
    id: int
    name: str


class Court(BaseModel):
    id: int
    name: str
    surface: str


class Tag(BaseModel):
    id: int
    name: str


class ApiMatch(BaseModel):
    """A match as the API returns it."""

    id: int
    match_date: date
    status: Status
    opponent: Opponent
    court: Court
    score: str | None
    notes: str | None
    tags: list[Tag]


class Token(BaseModel):
    access_token: str


class JournalApi:
    def __init__(self, settings: Settings, transport: httpx2.AsyncBaseTransport | None = None):
        self._url = settings.api_url
        self._login_body = {
            "email": settings.email,
            "password": settings.password.get_secret_value(),
        }
        self._token: str | None = None
        self._http = httpx2.AsyncClient(
            base_url=self._url, timeout=TIMEOUT_SECONDS, transport=transport
        )

    async def list_matches(self) -> list[ApiMatch]:
        return self._read(await self._request("GET", "/matches"), list[ApiMatch])

    async def list_opponents(self) -> list[Opponent]:
        return self._read(await self._request("GET", "/opponents"), list[Opponent])

    async def list_courts(self) -> list[Court]:
        return self._read(await self._request("GET", "/courts"), list[Court])

    async def list_tags(self) -> list[Tag]:
        return self._read(await self._request("GET", "/tags"), list[Tag])

    async def add_match(self, body: dict[str, Any]) -> ApiMatch:
        response = await self._request("POST", "/matches", body, if_unclear=MAYBE_SAVED)
        return self._read(response, ApiMatch, if_unclear=MAYBE_SAVED)

    async def _request(
        self, method: str, path: str, body: Any = None, if_unclear: str = ""
    ) -> httpx2.Response:
        """Send a request as the user. After a 401, log in again and repeat it once."""
        if self._token is None:
            await self._log_in()
        response = await self._send(method, path, body, if_unclear)
        if response.status_code == httpx2.codes.UNAUTHORIZED:
            await self._log_in()
            response = await self._send(method, path, body, if_unclear)
        return response

    async def _log_in(self) -> None:
        self._token = None
        response = await self._send("POST", "/auth/login", self._login_body)
        if response.status_code == httpx2.codes.UNAUTHORIZED:
            raise ToolError(
                "Login failed: wrong email or password. "
                "Check TJ_EMAIL and TJ_PASSWORD in mcp_server/.env, then restart the MCP server."
            )
        self._token = self._read(response, Token).access_token

    async def _send(
        self, method: str, path: str, body: Any = None, if_unclear: str = ""
    ) -> httpx2.Response:
        """`if_unclear` is added to an error after which the request may still have worked."""
        headers = {"Authorization": f"Bearer {self._token}"} if self._token else {}
        try:
            return await self._http.request(method, path, json=body, headers=headers)
        except (httpx2.ConnectError, httpx2.ConnectTimeout) as error:
            raise ToolError(
                f"Cannot reach the Tennis Journal API at {self._url}. Is it running?"
            ) from error
        except httpx2.TimeoutException as error:
            raise ToolError(
                f"The Tennis Journal API did not answer in {TIMEOUT_SECONDS} seconds. "
                f"It may still be waking up; try again in a minute.{if_unclear}"
            ) from error
        except httpx2.RequestError as error:
            raise ToolError(
                f"The connection to the Tennis Journal API at {self._url} broke.{if_unclear}"
            ) from error

    def _read[Answer](
        self, response: httpx2.Response, answer: type[Answer], if_unclear: str = ""
    ) -> Answer:
        status = response.status_code
        if response.is_error:
            hint = if_unclear if response.is_server_error else ""
            raise ToolError(
                f"The Tennis Journal API refused the request ({status}): "
                f"{error_detail(response)}.{hint}"
            )
        try:
            if not response.is_success:
                raise ValueError("a redirect")
            return TypeAdapter(answer).validate_json(response.content)
        except ValueError as error:  # also not JSON, or JSON of something else
            raise ToolError(
                f"Unexpected answer ({status}) from {self._url}. "
                f"Check TJ_API_URL in mcp_server/.env.{if_unclear}"
            ) from error


def error_detail(response: httpx2.Response) -> str:
    """The API's `detail`: a text, or for a 422 a list with one message per field."""
    try:
        detail = response.json()["detail"]
        if isinstance(detail, list):
            detail = "; ".join(f"{field_name(e['loc'])}: {e['msg']}" for e in detail)
        return str(detail)
    except (ValueError, KeyError, TypeError):
        return response.reason_phrase or "no details"


def field_name(location: list[str | int]) -> str:
    """`["body", "tag_ids", 0]` becomes `tag_ids.0`."""
    return ".".join(str(part) for part in location if part != "body")
