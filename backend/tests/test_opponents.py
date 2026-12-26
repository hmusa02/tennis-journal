import json
from datetime import date

import pytest
from sqlalchemy import func, select

from app.models import Court, Match, Opponent

URL = "/api/opponents"

NAME_TAKEN = {"detail": "You already have an opponent with this name"}
NOT_FOUND = {"detail": "Opponent not found"}


@pytest.fixture
def opponent(db, user) -> Opponent:
    opponent = Opponent(user_id=user.id, name="Ana")
    db.add(opponent)
    db.commit()
    return opponent


def create(client, headers, name):
    return client.post(URL, json={"name": name}, headers=headers)


def names(client, headers):
    return [opponent["name"] for opponent in client.get(URL, headers=headers).json()]


def test_create_get_update_and_delete(client, auth_headers):
    created = create(client, auth_headers, "Ana")
    assert created.status_code == 201
    assert created.json() == {"id": created.json()["id"], "name": "Ana"}
    url = f"{URL}/{created.json()['id']}"

    fetched = client.get(url, headers=auth_headers)
    assert (fetched.status_code, fetched.json()) == (200, created.json())

    updated = client.put(url, json={"name": "Marko"}, headers=auth_headers)
    assert (updated.status_code, updated.json()) == (200, {**created.json(), "name": "Marko"})
    assert client.get(url, headers=auth_headers).json()["name"] == "Marko"

    deleted = client.delete(url, headers=auth_headers)
    assert (deleted.status_code, deleted.content) == (204, b"")
    assert client.get(url, headers=auth_headers).status_code == 404


def test_list_is_empty_for_a_new_user(client, auth_headers):
    response = client.get(URL, headers=auth_headers)

    assert (response.status_code, response.json()) == (200, [])


def test_list_is_sorted_by_name_ignoring_case(client, auth_headers):
    for name in ("marko", "Zoe", "ana", "Lejla"):
        create(client, auth_headers, name)

    assert names(client, auth_headers) == ["ana", "Lejla", "marko", "Zoe"]


@pytest.mark.parametrize(
    ("name", "stored"), [("  Ana Kovač ", "Ana Kovač"), ("č" * 100, "č" * 100), ("A", "A")]
)
def test_name_is_trimmed_and_has_up_to_100_characters(client, auth_headers, name, stored):
    response = create(client, auth_headers, name)

    assert (response.status_code, response.json()["name"]) == (201, stored)


@pytest.mark.parametrize(
    "body", [{}, *({"name": name} for name in (None, 5, "", "   ", "a" * 101, "a\0b", "a\ud800"))]
)
def test_invalid_name_returns_422(client, db, auth_headers, opponent, body):
    # json= cannot encode the lone surrogate; json.dumps escapes it.
    content = json.dumps(body)
    headers = {**auth_headers, "Content-Type": "application/json"}

    created = client.post(URL, content=content, headers=headers)
    updated = client.put(f"{URL}/{opponent.id}", content=content, headers=headers)

    assert (created.status_code, updated.status_code) == (422, 422)
    assert created.json()["detail"][0]["loc"] == ["body", "name"]
    assert db.scalars(select(Opponent.name)).all() == ["Ana"]


@pytest.mark.parametrize("opponent_id", ["abc", "0", "-1", "2147483648", "9" * 30])
def test_invalid_id_returns_422(client, auth_headers, opponent_id):
    url = f"{URL}/{opponent_id}"

    assert client.get(url, headers=auth_headers).status_code == 422
    assert client.put(url, json={"name": "Ana"}, headers=auth_headers).status_code == 422
    assert client.delete(url, headers=auth_headers).status_code == 422


def test_largest_possible_id_is_just_not_found(client, auth_headers):
    response = client.get(f"{URL}/2147483647", headers=auth_headers)

    assert (response.status_code, response.json()) == (404, NOT_FOUND)


@pytest.mark.parametrize("name", ["Ana", "ANA", " ana "])
def test_duplicate_name_returns_409(client, db, auth_headers, opponent, name):
    other_id = create(client, auth_headers, "Marko").json()["id"]

    created = create(client, auth_headers, name)
    updated = client.put(f"{URL}/{other_id}", json={"name": name}, headers=auth_headers)

    assert (created.status_code, created.json()) == (409, NAME_TAKEN)
    assert (updated.status_code, updated.json()) == (409, NAME_TAKEN)
    assert names(client, auth_headers) == ["Ana", "Marko"]


def test_letter_case_of_its_own_name_can_change(client, auth_headers, opponent):
    response = client.put(f"{URL}/{opponent.id}", json={"name": "ANA"}, headers=auth_headers)

    assert (response.status_code, response.json()["name"]) == (200, "ANA")


def test_opponent_with_a_match_cannot_be_deleted(client, db, user, auth_headers, opponent):
    court = Court(user_id=user.id, name="City", surface="clay")
    db.add(
        Match(
            user_id=user.id,
            opponent=opponent,
            court=court,
            match_date=date(2026, 12, 26),
            status="planned",
        )
    )
    db.commit()

    response = client.delete(f"{URL}/{opponent.id}", headers=auth_headers)

    assert response.status_code == 409
    assert response.json() == {"detail": "This opponent has matches and cannot be deleted"}
    assert names(client, auth_headers) == ["Ana"]
    assert db.scalar(select(func.count()).select_from(Match)) == 1


def test_another_users_opponent_is_not_found(client, auth_headers, other_auth_headers, opponent):
    url = f"{URL}/{opponent.id}"
    responses = [
        client.get(url, headers=other_auth_headers),
        client.put(url, json={"name": "Stolen"}, headers=other_auth_headers),
        client.delete(url, headers=other_auth_headers),
    ]

    assert [(r.status_code, r.json()) for r in responses] == [(404, NOT_FOUND)] * 3
    assert names(client, other_auth_headers) == []
    assert names(client, auth_headers) == ["Ana"]


def test_two_users_can_use_the_same_name(client, auth_headers, other_auth_headers, opponent):
    assert create(client, other_auth_headers, "Ana").status_code == 201
    assert names(client, auth_headers) == names(client, other_auth_headers) == ["Ana"]
