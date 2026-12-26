from datetime import date

import pytest
from sqlalchemy import func, select

from app.models import SURFACES, Court, Match, Opponent

URL = "/api/courts"

NAME_TAKEN = {"detail": "You already have a court with this name"}
NOT_FOUND = {"detail": "Court not found"}


@pytest.fixture
def court(db, user) -> Court:
    court = Court(user_id=user.id, name="City", surface="clay")
    db.add(court)
    db.commit()
    return court


def create(client, headers, name, surface="clay"):
    return client.post(URL, json={"name": name, "surface": surface}, headers=headers)


def names(client, headers):
    return [court["name"] for court in client.get(URL, headers=headers).json()]


def test_create_get_update_and_delete(client, auth_headers):
    created = create(client, auth_headers, "City", "clay")
    assert created.status_code == 201
    assert created.json() == {"id": created.json()["id"], "name": "City", "surface": "clay"}
    url = f"{URL}/{created.json()['id']}"

    fetched = client.get(url, headers=auth_headers)
    assert (fetched.status_code, fetched.json()) == (200, created.json())

    body = {"name": "Club", "surface": "hard"}
    updated = client.put(url, json=body, headers=auth_headers)
    assert (updated.status_code, updated.json()) == (200, {"id": created.json()["id"], **body})
    assert client.get(url, headers=auth_headers).json() == updated.json()

    deleted = client.delete(url, headers=auth_headers)
    assert (deleted.status_code, deleted.content) == (204, b"")
    assert client.get(url, headers=auth_headers).status_code == 404


def test_list_is_empty_for_a_new_user(client, auth_headers):
    response = client.get(URL, headers=auth_headers)

    assert (response.status_code, response.json()) == (200, [])


def test_list_is_sorted_by_name_ignoring_case(client, auth_headers):
    for name in ("park", "Zoo", "city", "Indoor"):
        create(client, auth_headers, name)

    assert names(client, auth_headers) == ["city", "Indoor", "park", "Zoo"]


@pytest.mark.parametrize(("name", "stored"), [("  City Court ", "City Court"), ("a" * 100, "a" * 100)])
def test_name_is_trimmed_and_has_up_to_100_characters(client, auth_headers, name, stored):
    response = create(client, auth_headers, name)

    assert (response.status_code, response.json()["name"]) == (201, stored)


@pytest.mark.parametrize("surface", SURFACES)
def test_every_surface_is_accepted(client, auth_headers, surface):
    response = create(client, auth_headers, "City", surface)

    assert (response.status_code, response.json()["surface"]) == (201, surface)


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"surface": "hard"}, "name"),
        ({"name": None, "surface": "hard"}, "name"),
        ({"name": "", "surface": "hard"}, "name"),
        ({"name": "   ", "surface": "hard"}, "name"),
        ({"name": "a" * 101, "surface": "hard"}, "name"),
        ({"name": "a\0b", "surface": "hard"}, "name"),
        ({"name": "Club"}, "surface"),
        ({"name": "Club", "surface": None}, "surface"),
        ({"name": "Club", "surface": ""}, "surface"),
        ({"name": "Club", "surface": "sand"}, "surface"),
        ({"name": "Club", "surface": "Hard"}, "surface"),
    ],
)
def test_invalid_body_returns_422(client, auth_headers, court, body, field):
    created = client.post(URL, json=body, headers=auth_headers)
    updated = client.put(f"{URL}/{court.id}", json=body, headers=auth_headers)

    assert (created.status_code, updated.status_code) == (422, 422)
    assert created.json()["detail"][0]["loc"] == ["body", field]
    assert client.get(URL, headers=auth_headers).json() == [
        {"id": court.id, "name": "City", "surface": "clay"}
    ]


@pytest.mark.parametrize("court_id", ["abc", "0", "2147483648"])
def test_invalid_id_returns_422(client, auth_headers, court_id):
    url = f"{URL}/{court_id}"
    body = {"name": "City", "surface": "clay"}

    assert client.get(url, headers=auth_headers).status_code == 422
    assert client.put(url, json=body, headers=auth_headers).status_code == 422
    assert client.delete(url, headers=auth_headers).status_code == 422


@pytest.mark.parametrize("name", ["City", "CITY", " city "])
def test_duplicate_name_returns_409(client, auth_headers, court, name):
    other_id = create(client, auth_headers, "Club").json()["id"]

    # Another surface does not make it another court.
    created = create(client, auth_headers, name, "hard")
    updated = client.put(
        f"{URL}/{other_id}", json={"name": name, "surface": "hard"}, headers=auth_headers
    )

    assert (created.status_code, created.json()) == (409, NAME_TAKEN)
    assert (updated.status_code, updated.json()) == (409, NAME_TAKEN)
    assert names(client, auth_headers) == ["City", "Club"]


def test_surface_can_change_while_the_name_stays(client, auth_headers, court):
    body = {"name": "City", "surface": "hard"}
    response = client.put(f"{URL}/{court.id}", json=body, headers=auth_headers)

    assert (response.status_code, response.json()) == (200, {"id": court.id, **body})


def test_court_with_a_match_cannot_be_deleted(client, db, user, auth_headers, court):
    db.add(
        Match(
            user_id=user.id,
            opponent=Opponent(user_id=user.id, name="Ana"),
            court=court,
            match_date=date(2026, 12, 26),
            status="planned",
        )
    )
    db.commit()

    response = client.delete(f"{URL}/{court.id}", headers=auth_headers)

    assert response.status_code == 409
    assert response.json() == {"detail": "This court has matches and cannot be deleted"}
    assert names(client, auth_headers) == ["City"]
    assert db.scalar(select(func.count()).select_from(Match)) == 1


def test_another_users_court_is_not_found(client, auth_headers, other_auth_headers, court):
    url = f"{URL}/{court.id}"
    body = {"name": "Stolen", "surface": "hard"}
    responses = [
        client.get(url, headers=other_auth_headers),
        client.put(url, json=body, headers=other_auth_headers),
        client.delete(url, headers=other_auth_headers),
    ]

    assert [(r.status_code, r.json()) for r in responses] == [(404, NOT_FOUND)] * 3
    assert names(client, other_auth_headers) == []
    assert client.get(url, headers=auth_headers).json()["name"] == "City"


def test_two_users_can_use_the_same_name(client, auth_headers, other_auth_headers, court):
    assert create(client, other_auth_headers, "City").status_code == 201
    assert names(client, auth_headers) == names(client, other_auth_headers) == ["City"]
