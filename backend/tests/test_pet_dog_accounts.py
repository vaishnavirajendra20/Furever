"""Part 2 owner-account, profile-creation, and multi-pet isolation contracts."""

from __future__ import annotations

from fastapi.testclient import TestClient

PASSWORD = "a-secure-owner-password"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_owner_can_create_and_list_multiple_complete_pet_profiles(client: TestClient) -> None:
    registered = client.post(
        "/owners/register",
        json={"login_id": "part2-multi-owner", "password": PASSWORD},
    )
    assert registered.status_code == 201, registered.text
    token = registered.json()["token"]

    first = client.post(
        "/owners/private-dogs",
        headers=_auth(token),
        json={
            "name": "Milo",
            "breed": "Mixed",
            "date_of_birth": "2020-05-10",
            "sex": "male",
            "weight_kg": 12.4,
            "allergies": "Chicken",
            "medical_conditions": "Sensitive stomach",
        },
    )
    second = client.post(
        "/owners/private-dogs",
        headers=_auth(token),
        json={"name": "Luna", "date_of_birth": "2022-09-01"},
    )
    assert first.status_code == 201, first.text
    assert second.status_code == 201, second.text
    assert first.json()["breed"] == "Mixed"
    assert first.json()["date_of_birth"] == "2020-05-10"
    assert first.json()["medical_conditions"] == "Sensitive stomach"

    listed = client.get("/owners/private-dogs", headers=_auth(token))
    assert listed.status_code == 200, listed.text
    assert [item["name"] for item in listed.json()] == ["Milo", "Luna"]


def test_owner_update_is_scoped_to_the_selected_pet_and_owner(client: TestClient) -> None:
    owner_a = client.post(
        "/owners/register",
        json={"login_id": "part2-owner-a", "password": PASSWORD},
    ).json()
    owner_b = client.post(
        "/owners/register",
        json={"login_id": "part2-owner-b", "password": PASSWORD},
    ).json()
    pet_a = client.post(
        "/owners/private-dogs",
        headers=_auth(owner_a["token"]),
        json={"name": "Aster", "allergies": "None known"},
    ).json()

    denied = client.patch(
        f"/owners/private-dogs/{pet_a['id']}",
        headers=_auth(owner_b["token"]),
        json={"name": "Stolen update"},
    )
    assert denied.status_code == 404

    updated = client.patch(
        f"/owners/private-dogs/{pet_a['id']}",
        headers=_auth(owner_a["token"]),
        json={"name": "Aster Updated", "medical_conditions": "Follow-up needed"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Aster Updated"
    assert updated.json()["medical_conditions"] == "Follow-up needed"


def test_caregiver_can_read_selected_pet_but_cannot_archive_it(client: TestClient) -> None:
    owner = client.post(
        "/owners/register",
        json={"login_id": "part2-primary-owner", "password": PASSWORD},
    ).json()
    caregiver = client.post(
        "/owners/register",
        json={"login_id": "part2-caregiver", "password": PASSWORD},
    ).json()
    pet = client.post(
        "/owners/private-dogs",
        headers=_auth(owner["token"]),
        json={"name": "Shared Pet", "breed": "Terrier mix"},
    ).json()

    added = client.post(
        f"/owners/private-dogs/{pet['id']}/members",
        headers=_auth(owner["token"]),
        json={"login_id": "part2-caregiver", "role": "caregiver"},
    )
    assert added.status_code == 201, added.text

    visible = client.get("/owners/private-dogs", headers=_auth(caregiver["token"]))
    assert visible.status_code == 200, visible.text
    assert [item["name"] for item in visible.json()] == ["Shared Pet"]

    cannot_archive = client.delete(
        f"/owners/private-dogs/{pet['id']}",
        headers=_auth(caregiver["token"]),
    )
    assert cannot_archive.status_code == 404


def test_archived_pet_is_hidden_from_default_owner_listing(client: TestClient) -> None:
    registered = client.post(
        "/owners/register",
        json={"login_id": "part2-archive-owner", "password": PASSWORD},
    ).json()
    pet = client.post(
        "/owners/private-dogs",
        headers=_auth(registered["token"]),
        json={"name": "Archive Me"},
    ).json()

    archived = client.delete(
        f"/owners/private-dogs/{pet['id']}",
        headers=_auth(registered["token"]),
    )
    assert archived.status_code == 200, archived.text
    assert archived.json()["archived_at"] is not None
    assert client.get("/owners/private-dogs", headers=_auth(registered["token"])).json() == []
