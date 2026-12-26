from datetime import date

import pytest
from sqlalchemy import func, select

from app.models import Court, Match, Opponent, Tag, match_tags

URL = "/api/tags"

NAME_TAKEN = {"detail": "You already have a tag with this name"}
NOT_FOUND = {"detail": "Tag not found"}


@pytest.fixture
def tag(db, user) -> Tag:
    tag = Tag(user_id=user.id, name="serve")
    db.add(tag)
    db.commit()
    return tag


def create(client, headers, name):
    return client.post(URL, json={"name": name}, headers=headers)


def names(client, headers):
    return [tag["name"] for tag in client.get(URL, headers=headers).json()]


def test_create_get_update_and_delete(client, auth_headers):
    created = create(client, auth_headers, "serve")
    assert created.status_code == 201
    assert created.json() == {"id": created.json()["id"], "name": "serve"}
    url = f"{URL}/{created.json()['id']}"

    fetched = client.get(url, headers=auth_headers)
    assert (fetched.status_code, fetched.json()) == (200, created.json())

    updated = client.put(url, json={"name": "windy"}, headers=auth_headers)
    assert (updated.status_code, updated.json()) == (200, {**created.json(), "name": "windy"})
    assert client.get(url, headers=auth_headers).json() == updated.json()

    deleted = client.delete(url, headers=auth_headers)
    assert (deleted.status_code, deleted.content) == (204, b"")
    assert client.get(url, headers=auth_headers).status_code == 404


def test_list_is_empty_for_a_new_user(client, auth_headers):
    response = client.get(URL, headers=auth_headers)

    assert (response.status_code, response.json()) == (200, [])


def test_list_is_sorted_by_name(client, auth_headers):
    for name in ("windy", "Backhand", "serve"):
        create(client, auth_headers, name)

    assert names(client, auth_headers) == ["backhand", "serve", "windy"]


@pytest.mark.parametrize(
    ("name", "stored"),
    [("  Second Serve ", "second serve"), ("ČAČAK", "čačak"), ("A" * 30, "a" * 30), ("İ" * 15, "i̇" * 15)],
)
def test_name_is_stored_trimmed_and_lowercase(client, auth_headers, name, stored):
    response = create(client, auth_headers, name)

    assert (response.status_code, response.json()["name"]) == (201, stored)


@pytest.mark.parametrize("name", ["", "   ", "a" * 31, "İ" * 30])
def test_name_needs_1_to_30_characters_after_lowercasing(client, auth_headers, tag, name):
    created = create(client, auth_headers, name)
    updated = client.put(f"{URL}/{tag.id}", json={"name": name}, headers=auth_headers)

    assert (created.status_code, updated.status_code) == (422, 422)
    assert created.json()["detail"][0]["loc"] == ["body", "name"]
    assert created.json()["detail"][0]["msg"] == "Tag name must have 1 to 30 characters"
    assert names(client, auth_headers) == ["serve"]


@pytest.mark.parametrize("body", [{}, {"name": None}, {"name": 5}, {"name": "a\0b"}])
def test_invalid_body_returns_422(client, auth_headers, tag, body):
    assert client.post(URL, json=body, headers=auth_headers).status_code == 422
    assert client.put(f"{URL}/{tag.id}", json=body, headers=auth_headers).status_code == 422
    assert names(client, auth_headers) == ["serve"]


@pytest.mark.parametrize("tag_id", ["abc", "0", "2147483648"])
def test_invalid_id_returns_422(client, auth_headers, tag_id):
    url = f"{URL}/{tag_id}"

    assert client.get(url, headers=auth_headers).status_code == 422
    assert client.put(url, json={"name": "serve"}, headers=auth_headers).status_code == 422
    assert client.delete(url, headers=auth_headers).status_code == 422


@pytest.mark.parametrize("name", ["serve", "Serve", " SERVE "])
def test_duplicate_name_returns_409(client, auth_headers, tag, name):
    other_id = create(client, auth_headers, "windy").json()["id"]

    created = create(client, auth_headers, name)
    updated = client.put(f"{URL}/{other_id}", json={"name": name}, headers=auth_headers)

    assert (created.status_code, created.json()) == (409, NAME_TAKEN)
    assert (updated.status_code, updated.json()) == (409, NAME_TAKEN)
    assert names(client, auth_headers) == ["serve", "windy"]


def test_deleting_a_tag_removes_it_from_its_matches(client, db, user, auth_headers, tag):
    windy = Tag(user_id=user.id, name="windy")
    match = Match(
        user_id=user.id,
        opponent=Opponent(user_id=user.id, name="Ana"),
        court=Court(user_id=user.id, name="City", surface="clay"),
        match_date=date(2026, 12, 26),
        status="planned",
        tags=[tag, windy],
    )
    db.add(match)
    db.commit()

    response = client.delete(f"{URL}/{tag.id}", headers=auth_headers)

    assert response.status_code == 204
    assert db.scalar(select(func.count()).select_from(Match)) == 1
    assert db.execute(select(match_tags)).all() == [(match.id, windy.id)]


def test_another_users_tag_is_not_found(client, auth_headers, other_auth_headers, tag):
    url = f"{URL}/{tag.id}"
    responses = [
        client.get(url, headers=other_auth_headers),
        client.put(url, json={"name": "stolen"}, headers=other_auth_headers),
        client.delete(url, headers=other_auth_headers),
    ]

    assert [(r.status_code, r.json()) for r in responses] == [(404, NOT_FOUND)] * 3
    assert names(client, other_auth_headers) == []
    assert names(client, auth_headers) == ["serve"]


def test_two_users_can_use_the_same_name(client, auth_headers, other_auth_headers, tag):
    assert create(client, other_auth_headers, "serve").status_code == 201
    assert names(client, auth_headers) == names(client, other_auth_headers) == ["serve"]
