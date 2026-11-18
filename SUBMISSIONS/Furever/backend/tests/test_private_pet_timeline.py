"""Part 5 private timeline and explicit PetDog mood contracts."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _owner_and_pet(client: TestClient, login_id: str) -> tuple[str, str]:
    owner = client.post(
        "/owners/register", json={"login_id": login_id, "password": "secure-pass-123"}
    )
    assert owner.status_code == 201, owner.text
    token = owner.json()["token"]
    pet = client.post(
        "/owners/private-dogs", headers=_auth(token), json={"name": "Milo"}
    )
    assert pet.status_code == 201, pet.text
    return token, pet.json()["id"]


def test_private_moods_are_explicit_profile_scoped_and_in_timeline(client: TestClient) -> None:
    token, pet_id = _owner_and_pet(client, "part5-mood-owner")
    saved = client.post(
        f"/owners/private-dogs/{pet_id}/moods",
        headers=_auth(token),
        json={"entry_at": "2026-11-12T10:30:00+05:30", "mood": "calm", "note": "Relaxed after a walk."},
    )
    assert saved.status_code == 201, saved.text
    assert saved.json()["entry_at"] == "2026-11-12T05:00:00+00:00"
    assert saved.json()["source"] == "owner_entered"

    moods = client.get(f"/owners/private-dogs/{pet_id}/moods", headers=_auth(token))
    assert moods.status_code == 200, moods.text
    assert moods.json()["entries"][0]["mood"] == "calm"
    timeline = client.get(f"/owners/private-dogs/{pet_id}/timeline", headers=_auth(token))
    assert timeline.status_code == 200, timeline.text
    assert timeline.json()["entries"][0]["kind"] == "mood"
    assert timeline.json()["entries"][0]["verification_status"] == "owner_entered"


def test_private_mood_rejects_unknown_value_or_missing_timezone(client: TestClient) -> None:
    token, pet_id = _owner_and_pet(client, "part5-invalid-mood")
    endpoint = f"/owners/private-dogs/{pet_id}/moods"
    assert client.post(endpoint, headers=_auth(token), json={"entry_at": "2026-11-12T10:30:00+00:00", "mood": "ecstatic"}).status_code == 422
    assert client.post(endpoint, headers=_auth(token), json={"entry_at": "2026-11-12T10:30:00", "mood": "calm"}).status_code == 422


def test_private_mood_and_timeline_enforce_pet_authorization(client: TestClient) -> None:
    owner_token, pet_id = _owner_and_pet(client, "part5-authorized-owner")
    outsider, _ = _owner_and_pet(client, "part5-outsider")
    endpoint = f"/owners/private-dogs/{pet_id}"
    assert client.get(f"{endpoint}/moods", headers=_auth(outsider)).status_code == 404
    assert client.get(f"{endpoint}/timeline", headers=_auth(outsider)).status_code == 404
    assert client.get(f"{endpoint}/timeline", headers=_auth(owner_token)).status_code == 200


def test_private_timeline_is_bounded_and_paginates(client: TestClient) -> None:
    token, pet_id = _owner_and_pet(client, "part5-paging-owner")
    for day in range(1, 4):
        response = client.post(
            f"/owners/private-dogs/{pet_id}/moods",
            headers=_auth(token),
            json={"entry_at": f"2026-11-{day:02d}T10:00:00+00:00", "mood": "normal"},
        )
        assert response.status_code == 201, response.text
    first = client.get(f"/owners/private-dogs/{pet_id}/timeline?limit=2", headers=_auth(token)).json()
    second = client.get(f"/owners/private-dogs/{pet_id}/timeline?offset=2&limit=2", headers=_auth(token)).json()
    assert len(first["entries"]) == 2 and first["has_more"] is True
    assert len(second["entries"]) == 1 and second["has_more"] is False
    assert {item["id"] for item in first["entries"]}.isdisjoint({item["id"] for item in second["entries"]})
