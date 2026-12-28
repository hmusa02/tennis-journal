from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from pydantic import SecretStr

from app.config import settings
from app.models import Court, Match, Opponent, User, match_status
from app.services.reminders import list_reminders, tomorrow

URL = "/api/reminders/tomorrow"
KEY = "test-reminder-key-of-at-least-32-characters"
SARAJEVO = ZoneInfo("Europe/Sarajevo")


@pytest.fixture(autouse=True)
def reminder_settings(monkeypatch):
    monkeypatch.setattr(settings, "reminder_api_key", SecretStr(KEY))
    monkeypatch.setattr(settings, "app_timezone", SARAJEVO)


@pytest.fixture
def next_day() -> date:
    return tomorrow(datetime.now(timezone.utc), SARAJEVO)


def add_match(db, user: User, day: date, opponent="Marko", score=None) -> None:
    """A match on its own court, with notes that must never leave the app."""
    rows = Opponent(user_id=user.id, name=opponent), Court(
        user_id=user.id, name=f"Court for {opponent}", surface="clay"
    )
    db.add_all(rows)
    db.flush()
    db.add(
        Match(
            user_id=user.id,
            opponent=rows[0],
            court=rows[1],
            match_date=day,
            score=score,
            status=match_status(score),
            notes="private game plan",
        )
    )
    db.commit()


def get_reminders(client):
    return client.get(URL, headers={"X-API-Key": KEY})


@pytest.mark.parametrize(
    "headers",
    [
        pytest.param({}, id="missing"),
        pytest.param({"X-API-Key": "x" * len(KEY)}, id="wrong"),
        pytest.param({"X-API-Key": ""}, id="empty"),
        pytest.param({"X-API-Key": KEY[:-1]}, id="cut-short"),
        pytest.param({"X-API-Key": "ključ".encode()}, id="not-ascii"),
        pytest.param({"Authorization": f"Bearer {KEY}"}, id="as-bearer-token"),
    ],
)
def test_without_the_right_key_returns_401(client, db, user, next_day, headers):
    add_match(db, user, next_day)

    response = client.get(URL, headers=headers)

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or missing API key"}


def test_a_logged_in_user_gets_401(client, auth_headers):
    assert client.get(URL, headers=auth_headers).status_code == 401


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": ""}, {"X-API-Key": KEY}])
def test_without_a_key_on_the_server_everyone_gets_401(client, monkeypatch, headers):
    monkeypatch.setattr(settings, "reminder_api_key", SecretStr(""))

    assert client.get(URL, headers=headers).status_code == 401


def test_no_matches_returns_an_empty_list(client):
    response = get_reminders(client)

    assert response.status_code == 200
    assert response.json() == []


def test_returns_only_the_facts_of_the_match(client, db, user, next_day):
    add_match(db, user, next_day)

    assert get_reminders(client).json() == [
        {
            "email": "ana@example.com",
            "opponent": "Marko",
            "court": "Court for Marko",
            "surface": "clay",
            "match_date": next_day.isoformat(),
        }
    ]


def test_returns_every_match_with_its_own_players_email(client, db, user, other_user, next_day):
    add_match(db, user, next_day, opponent="Lejla")
    add_match(db, other_user, next_day, opponent="Emir")
    add_match(db, user, next_day, opponent="Ivana")

    reminders = [(item["email"], item["opponent"]) for item in get_reminders(client).json()]

    assert reminders == [
        ("ana@example.com", "Lejla"),
        ("marko@example.com", "Emir"),
        ("ana@example.com", "Ivana"),
    ]


def test_leaves_out_played_matches(client, db, user, next_day):
    add_match(db, user, next_day, score="6-4 6-4")

    assert get_reminders(client).json() == []


@pytest.mark.parametrize("days", [-7, -1, 1, 7])
def test_leaves_out_other_days(client, db, user, next_day, days):
    add_match(db, user, next_day + timedelta(days=days))

    assert get_reminders(client).json() == []


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        pytest.param("2026-12-28T17:00Z", date(2026, 12, 29), id="evening"),
        pytest.param("2026-12-28T22:59Z", date(2026, 12, 29), id="just-before-midnight"),
        pytest.param("2026-12-28T23:00Z", date(2026, 12, 30), id="midnight"),
        pytest.param("2026-12-30T23:30Z", date(2027, 1, 1), id="end-of-the-year"),
        pytest.param("2026-07-10T21:59Z", date(2026, 7, 11), id="summer-before-midnight"),
        pytest.param("2026-07-10T22:00Z", date(2026, 7, 12), id="summer-midnight"),
    ],
)
def test_tomorrow_follows_the_timezone_not_utc(db, user, now, expected):
    add_match(db, user, expected)

    reminders = list_reminders(db, datetime.fromisoformat(now), SARAJEVO)

    assert [reminder.match_date for reminder in reminders] == [expected]


def test_the_endpoint_uses_the_configured_timezone(client, db, user, monkeypatch):
    """Kiritimati and Pago Pago are 25 hours apart, so their dates always differ."""
    kiritimati, pago_pago = ZoneInfo("Pacific/Kiritimati"), ZoneInfo("Pacific/Pago_Pago")
    add_match(db, user, tomorrow(datetime.now(timezone.utc), kiritimati))

    monkeypatch.setattr(settings, "app_timezone", pago_pago)
    assert get_reminders(client).json() == []

    monkeypatch.setattr(settings, "app_timezone", kiritimati)
    assert len(get_reminders(client).json()) == 1
