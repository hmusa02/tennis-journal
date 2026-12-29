"""A stand-in for the REST API behind `httpx2.MockTransport`."""

import json
from collections.abc import Callable
from typing import Any

import httpx2

from api_client import JournalApi
from config import Settings

API_URL = "http://journal.test/api"
EMAIL = "ana@example.com"
PASSWORD = "top-secret-password"

Answer = httpx2.Response | Exception | Callable[[httpx2.Request], httpx2.Response]


class FakeApi:
    """Answers each route with the given answers, in order, and repeats the last one.

    Every login gets a new token: `token-1`, `token-2` and so on.
    """

    def __init__(self) -> None:
        self.requests: list[httpx2.Request] = []
        self.logins = 0
        self._answers: dict[str, list[Answer]] = {"POST /auth/login": [self._log_in]}

    def answer(self, route: str, *answers: Answer) -> None:
        self._answers[route] = list(answers)

    def sent(self, route: str) -> list[httpx2.Request]:
        return [request for request in self.requests if route_of(request) == route]

    def client(self) -> JournalApi:
        settings = Settings(_env_file=None, api_url=API_URL, email=EMAIL, password=PASSWORD)
        return JournalApi(settings, transport=httpx2.MockTransport(self._handle))

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        answers = self._answers[route_of(request)]
        answer = answers.pop(0) if len(answers) > 1 else answers[0]
        if isinstance(answer, Exception):
            raise answer
        return answer(request) if callable(answer) else answer

    def _log_in(self, request: httpx2.Request) -> httpx2.Response:
        assert body_of(request) == {"email": EMAIL, "password": PASSWORD}
        self.logins += 1
        return ok({"access_token": f"token-{self.logins}", "token_type": "bearer"})


def route_of(request: httpx2.Request) -> str:
    return f"{request.method} {str(request.url).removeprefix(API_URL)}"


def body_of(request: httpx2.Request) -> Any:
    return json.loads(request.content)


def ok(body: Any, status: int = 200) -> httpx2.Response:
    return httpx2.Response(status, json=body)


def failed(status: int, detail: Any) -> httpx2.Response:
    return httpx2.Response(status, json={"detail": detail})
