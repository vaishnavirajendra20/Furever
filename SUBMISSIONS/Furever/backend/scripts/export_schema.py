"""Export the Evidence Packet JSON Schema.

The frontend's TypeScript types are generated from this file, so backend and frontend can
never disagree about the packet's shape. Run after any change to ``app/schemas/evidence.py``::

    backend/.venv/Scripts/python.exe backend/scripts/export_schema.py
    cd frontend && npm run generate:types

``scripts/check.ps1`` runs both and fails if the committed schema is stale.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.schemas.evidence import SCHEMA_VERSION, EvidencePacket  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT = REPO_ROOT / "shared" / "evidence_packet.schema.json"


def build() -> dict:
    schema = EvidencePacket.model_json_schema()
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    schema["$id"] = "https://ivp.local/schemas/evidence_packet.json"
    schema["description"] = (
        "The contract between the computer-vision pipeline and the reasoning layer. "
        f"Version {SCHEMA_VERSION}. Contains no image data by design - see "
        "PROJECT_ROADMAP.md section 1.1."
    )
    return schema


def main() -> int:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    new = json.dumps(build(), indent=2, sort_keys=True) + "\n"

    check_only = "--check" in sys.argv
    if check_only:
        if not OUTPUT.exists():
            print(f"{OUTPUT} does not exist - run without --check", file=sys.stderr)
            return 1
        if OUTPUT.read_text(encoding="utf-8") != new:
            print(
                f"{OUTPUT} is stale. Run: python backend/scripts/export_schema.py",
                file=sys.stderr,
            )
            return 1
        print(f"{OUTPUT.name} is up to date (schema v{SCHEMA_VERSION})")
        return 0

    OUTPUT.write_text(new, encoding="utf-8")
    print(f"Wrote {OUTPUT} (schema v{SCHEMA_VERSION})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
