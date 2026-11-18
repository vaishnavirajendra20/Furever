"""Veterinarian identity matching. Master prompt Task 3.5 section B.

Matching an identified veterinarian (from a visit or an extracted document) to an existing
``Veterinarian`` record. The strongest, most reliable signal wins, and name alone is the
weakest, deliberately last resort (requirement B.3: use professional identifier, clinic and
name, *not* name alone where ambiguity exists):

1. professional registration identifier (exact, case-insensitive) - unambiguous;
2. clinic + name together (case-insensitive);
3. name alone (case-insensitive) - returned only as a *candidate* the owner must confirm,
   never auto-linked, because two different veterinarians can share a name (requirement B.6).

Returns the candidates in match-strength order; an empty list means "create a new entry"
(requirement B.4: ask the owner rather than guessing).
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.veterinarians.models import Veterinarian


def _norm(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip().lower()
    return stripped or None


def match_veterinarians(
    db: Session,
    *,
    registration_id: str | None = None,
    name: str | None = None,
    clinic_name: str | None = None,
) -> list[Veterinarian]:
    """Find existing veterinarians that plausibly match the given identity.

    Returns matches in descending confidence order (registration > clinic+name > name). An
    empty result means no confident match - the caller should let the owner select or create.
    """
    reg = _norm(registration_id)
    if reg:
        matches = db.scalars(
            select(Veterinarian).where(func.lower(Veterinarian.registration_id) == reg)
        ).all()
        if matches:
            return list(matches)

    name_n = _norm(name)
    clinic_n = _norm(clinic_name)
    if name_n and clinic_n:
        matches = db.scalars(
            select(Veterinarian).where(
                func.lower(Veterinarian.full_name) == name_n,
                func.lower(Veterinarian.clinic_name) == clinic_n,
            )
        ).all()
        if matches:
            return list(matches)

    if name_n:
        return list(
            db.scalars(
                select(Veterinarian).where(func.lower(Veterinarian.full_name) == name_n)
            ).all()
        )

    return []


__all__ = ["match_veterinarians"]
