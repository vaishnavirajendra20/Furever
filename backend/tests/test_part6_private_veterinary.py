"""Part 6 private veterinary report, owner summary, and permission contracts."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.models import OwnerAccount, PrivateDog, PrivateDogMember
from app.api.private_veterinarians import (
    add_veterinarian_report,
    grant_veterinarian,
    list_granted_pets,
    login_veterinarian,
    owner_visit_completed,
    revoke_veterinarian,
    veterinarian_pet_records,
)
from app.dogs.security import hash_password, verify_veterinarian_token
from app.veterinarians.models import (
    PrivateDogVeterinarianAccess,
    PrivateDogVeterinaryRecord,
    VeterinarianAccount,
)
from app.veterinarians.private_schemas import (
    OwnerVisitSummaryCreate,
    VeterinarianGrantCreate,
    VeterinarianLogin,
    VeterinarianRegister,
    VeterinarianReportCreate,
)

PASSWORD = "secure-test-password"


def _run_immediate(coroutine):
    """Run a route coroutine with no awaits without starting a Windows event loop."""
    try:
        coroutine.send(None)
    except StopIteration as completed:
        return completed.value
    raise AssertionError("This focused route is expected to complete without awaiting I/O.")


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _owner_pet(client: TestClient, suffix: str) -> tuple[dict, dict]:
    owner = client.post("/owners/register", json={"login_id": f"part6-owner-{suffix}", "password": PASSWORD})
    assert owner.status_code == 201, owner.text
    token = owner.json()["token"]
    pet = client.post("/owners/private-dogs", headers=_auth(token), json={"name": f"Pet {suffix}"})
    assert pet.status_code == 201, pet.text
    return {"token": token, "id": owner.json()["owner"]["id"]}, pet.json()


def _veterinarian(client: TestClient, suffix: str) -> dict:
    response = client.post("/private-veterinarians/register", json={"login_id": f"vet-{suffix}", "password": PASSWORD, "full_name": "Dr. Example", "registration_id": "REG-123"})
    assert response.status_code == 201, response.text
    return response.json()


def test_owner_visit_completed_preserves_text_and_is_not_a_verified_diagnosis(client: TestClient) -> None:
    owner, pet = _owner_pet(client, "summary")
    saved = client.post(
        f"/owners/private-dogs/{pet['id']}/veterinary-records", headers=_auth(owner["token"]),
        json={"visit_at": "2026-11-12T14:20:00+05:30", "original_text": "Vet said to monitor appetite and return if vomiting continues.", "treatment": "Fluids given at clinic.", "follow_up": "Call tomorrow."},
    )
    assert saved.status_code == 201, saved.text
    body = saved.json()
    assert body["original_text"].startswith("Vet said to monitor")
    assert body["record_type"] == "owner_visit_summary"
    assert body["source"] == "owner_entered"
    assert body["verification_status"] == "unverified"
    assert body["author_role"] == "owner"
    timeline = client.get(f"/owners/private-dogs/{pet['id']}/timeline", headers=_auth(owner["token"])).json()["entries"]
    assert any(item["kind"] == "owner_vet_summary" and item["verification_status"] == "unverified" for item in timeline)


def test_granted_veterinarian_can_add_report_only_for_that_pet_and_access_revokes(client: TestClient) -> None:
    owner, pet = _owner_pet(client, "grant")
    vet = _veterinarian(client, "grant")
    grant = client.post(f"/owners/private-dogs/{pet['id']}/veterinarians", headers=_auth(owner["token"]), json={"login_id": vet["login_id"]})
    assert grant.status_code == 201, grant.text
    vet_login = client.post("/private-veterinarians/login", json={"login_id": vet["login_id"], "password": PASSWORD})
    assert vet_login.status_code == 200, vet_login.text
    vet_token = vet_login.json()["token"]
    pets = client.get("/private-veterinarians/me/pets", headers=_auth(vet_token)).json()
    assert [item["id"] for item in pets] == [pet["id"]]
    report = client.post(
        f"/private-veterinarians/me/pets/{pet['id']}/reports", headers=_auth(vet_token),
        json={"visit_at": "2026-11-12T09:00:00Z", "original_text": "Examination findings recorded by veterinarian.", "treatment": "Cleaned wound.", "follow_up": "Recheck in one week."},
    )
    assert report.status_code == 201, report.text
    assert report.json()["record_type"] == "veterinary_report"
    assert report.json()["source"] == "veterinarian_entered"
    assert report.json()["verification_status"] == "unverified"
    assert report.json()["author_name"] == "Dr. Example"
    denied_other = client.get("/private-veterinarians/me/pets/00000000-0000-0000-0000-000000000000/records", headers=_auth(vet_token))
    assert denied_other.status_code == 404
    revoked = client.delete(f"/owners/private-dogs/{pet['id']}/veterinarians/{grant.json()['id']}", headers=_auth(owner["token"]))
    assert revoked.status_code == 204
    assert client.get("/private-veterinarians/me/pets", headers=_auth(vet_token)).json() == []
    assert client.post(f"/private-veterinarians/me/pets/{pet['id']}/reports", headers=_auth(vet_token), json={"visit_at": "2026-11-12T09:00:00Z", "original_text": "Should be blocked."}).status_code == 404


def test_caregiver_can_read_records_but_cannot_grant_access_or_enter_owner_summary(client: TestClient) -> None:
    owner, pet = _owner_pet(client, "caregiver")
    caregiver_register = client.post("/owners/register", json={"login_id": "part6-caregiver", "password": PASSWORD})
    caregiver_token = caregiver_register.json()["token"]
    added = client.post(f"/owners/private-dogs/{pet['id']}/members", headers=_auth(owner["token"]), json={"login_id": "part6-caregiver", "role": "caregiver"})
    assert added.status_code == 201, added.text
    denied_summary = client.post(f"/owners/private-dogs/{pet['id']}/veterinary-records", headers=_auth(caregiver_token), json={"visit_at": "2026-11-12T09:00:00Z", "original_text": "Not owner-entered."})
    assert denied_summary.status_code == 403
    denied_grant = client.post(f"/owners/private-dogs/{pet['id']}/veterinarians", headers=_auth(caregiver_token), json={"login_id": "nobody"})
    assert denied_grant.status_code == 403
    assert client.get(f"/owners/private-dogs/{pet['id']}/veterinary-records", headers=_auth(caregiver_token)).status_code == 200


def test_owner_summary_requires_timezone_and_vet_login_rejects_wrong_password(client: TestClient) -> None:
    owner, pet = _owner_pet(client, "validation")
    invalid = client.post(f"/owners/private-dogs/{pet['id']}/veterinary-records", headers=_auth(owner["token"]), json={"visit_at": "2026-11-12T09:00:00", "original_text": "No offset."})
    assert invalid.status_code == 422
    _veterinarian(client, "wrong-password")
    failed = client.post("/private-veterinarians/login", json={"login_id": "vet-wrong-password", "password": "wrong-password"})
    assert failed.status_code == 401


def test_direct_route_contracts_preserve_owner_and_veterinarian_provenance(db_session: Session) -> None:
    from app.api.private_veterinarians import register_veterinarian

    salt, digest = hash_password(PASSWORD)
    now = datetime.now(UTC).replace(tzinfo=None)
    owner = OwnerAccount(login_id="direct-part6-owner", password_hash=digest, password_salt=salt, created_at=now, updated_at=now)
    db_session.add(owner)
    db_session.flush()
    pet = PrivateDog(owner_account_id=owner.id, name="Direct test pet", sharing_mode="private", created_at=now, updated_at=now)
    db_session.add(pet)
    db_session.commit()

    vet_response = _run_immediate(register_veterinarian(VeterinarianRegister(login_id="direct-vet", password=PASSWORD, full_name="Dr Direct"), db_session))
    vet_id = verify_veterinarian_token(vet_response["token"])
    assert vet_id is not None
    vet = db_session.get(VeterinarianAccount, vet_id)
    assert vet is not None
    logged_in = _run_immediate(login_veterinarian(VeterinarianLogin(login_id="direct-vet", password=PASSWORD), db_session))
    assert verify_veterinarian_token(logged_in["token"]) == vet.id

    with pytest.raises(HTTPException) as ungranted:
        _run_immediate(add_veterinarian_report(pet.id, VeterinarianReportCreate(visit_at=datetime(2026, 11, 12, 8, tzinfo=UTC), original_text="No grant yet."), db_session, vet))
    assert ungranted.value.status_code == 404
    grant = _run_immediate(grant_veterinarian(pet.id, VeterinarianGrantCreate(login_id="direct-vet"), db_session, owner))
    assert grant["login_id"] == "direct-vet"
    with pytest.raises(HTTPException) as duplicate:
        _run_immediate(grant_veterinarian(pet.id, VeterinarianGrantCreate(login_id="direct-vet"), db_session, owner))
    assert duplicate.value.status_code == 409
    report = _run_immediate(add_veterinarian_report(pet.id, VeterinarianReportCreate(visit_at=datetime(2026, 11, 12, 9, tzinfo=UTC), original_text="Exam findings from vet."), db_session, vet))
    assert report["source"] == "veterinarian_entered"
    assert report["verification_status"] == "unverified"
    assert report["record_type"] == "veterinary_report"
    assert [item["id"] for item in _run_immediate(list_granted_pets(db_session, vet))] == [str(pet.id)]
    assert len(_run_immediate(veterinarian_pet_records(pet.id, db_session, vet))) == 1

    summary = _run_immediate(owner_visit_completed(pet.id, OwnerVisitSummaryCreate(visit_at=datetime(2026, 11, 12, 10, tzinfo=UTC), original_text="Owner remembers the vet asked us to monitor appetite."), db_session, owner))
    assert summary["source"] == "owner_entered"
    assert summary["verification_status"] == "unverified"
    rows = db_session.scalars(select(PrivateDogVeterinaryRecord).where(PrivateDogVeterinaryRecord.private_dog_id == pet.id)).all()
    assert {row.record_type for row in rows} == {"owner_visit_summary", "veterinary_report"}
    assert len(db_session.scalars(select(PrivateDogVeterinarianAccess).where(PrivateDogVeterinarianAccess.private_dog_id == pet.id)).all()) == 1
    caregiver_salt, caregiver_hash = hash_password(PASSWORD)
    caregiver = OwnerAccount(login_id="direct-part6-caregiver", password_hash=caregiver_hash, password_salt=caregiver_salt, created_at=now, updated_at=now)
    db_session.add(caregiver)
    db_session.flush()
    db_session.add(PrivateDogMember(private_dog_id=pet.id, owner_account_id=caregiver.id, role="caregiver", created_at=now))
    db_session.commit()
    with pytest.raises(HTTPException) as caregiver_denied:
        _run_immediate(owner_visit_completed(pet.id, OwnerVisitSummaryCreate(visit_at=datetime(2026, 11, 12, 10, tzinfo=UTC), original_text="Should be owner-only."), db_session, caregiver))
    assert caregiver_denied.value.status_code == 403
    _run_immediate(revoke_veterinarian(pet.id, uuid.UUID(grant["id"]), db_session, owner))
    assert _run_immediate(list_granted_pets(db_session, vet)) == []
    with pytest.raises(HTTPException):
        _run_immediate(add_veterinarian_report(pet.id, VeterinarianReportCreate(visit_at=datetime(2026, 11, 12, 11, tzinfo=UTC), original_text="Revoked access."), db_session, vet))
