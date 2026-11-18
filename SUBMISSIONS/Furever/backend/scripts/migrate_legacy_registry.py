"""Bridge existing private dog rows into the shared registry.

The default mode is a read-only plan. Pass ``--apply`` only after reviewing the rows;
the migration creates one registry identity and one provenance link per unlinked dog and
does not delete or rewrite any legacy medical-history records.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sqlalchemy import select

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.base import SessionLocal  # noqa: E402
from app.dogs.models import Dog  # noqa: E402
from app.registry.models import RegistryDogLegacyLink  # noqa: E402
from app.registry.repository import create_registry_dog, link_legacy_dog  # noqa: E402


def plan_or_apply(*, apply: bool) -> int:
    with SessionLocal() as db:
        linked = set(db.scalars(select(RegistryDogLegacyLink.legacy_dog_id)).all())
        dogs = [dog for dog in db.scalars(select(Dog).order_by(Dog.created_at, Dog.id)).all() if dog.id not in linked]
        print(f"Unlinked legacy dogs: {len(dogs)}")
        for dog in dogs:
            code = f"FD-LEGACY-{str(dog.id).replace('-', '')[:8].upper()}"
            print(f"{'Would link' if not apply else 'Linking'} {dog.id} -> {code} ({dog.name})")
            if apply:
                registry_dog = create_registry_dog(
                    db,
                    public_code=code,
                    display_name=dog.name,
                    breed_guess=dog.breed,
                    sex=dog.sex,
                )
                link_legacy_dog(
                    db,
                    registry_dog_id=registry_dog.id,
                    legacy_dog_id=dog.id,
                    source="legacy_migration",
                    verification_status="legacy_linked",
                )
        if apply:
            db.commit()
            print("Migration applied. Legacy rows and their medical history were preserved.")
        else:
            print("Dry run only. Re-run with --apply after reviewing the plan.")
    return len(dogs)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write the reviewed bridge rows")
    args = parser.parse_args()
    plan_or_apply(apply=args.apply)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
