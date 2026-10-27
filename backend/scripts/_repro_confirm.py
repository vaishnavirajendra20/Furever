"""Reproduce save_confirmed_extraction against a throwaway DB copy (diagnostic only).

Imports app.main so the ORM metadata is registered exactly as the running server does.
"""
import os
import shutil
import sys
import tempfile
import traceback
import uuid
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
tmp = Path(tempfile.mkdtemp(prefix="repro_confirm_"))

db_copy = tmp / "ivp.db"
shutil.copy(REPO / "ivp.db", db_copy)
docs_copy = tmp / "documents"
shutil.copytree(REPO / "documents", docs_copy)

os.environ["IVP_DATABASE_URL"] = f"sqlite:///{(db_copy.as_posix())}"
os.environ["IVP_DOCUMENTS_DIR"] = str(docs_copy)

sys.path.insert(0, str(REPO / "backend"))

import app.main  # noqa: E402,F401 - registers every model, exactly like the server
from app.db.session import SessionLocal  # noqa: E402
from app.extractions.models import Extraction  # noqa: E402
from app.extractions.schemas import ExtractionData  # noqa: E402
from app.extractions.save import save_confirmed_extraction  # noqa: E402

ids = ["f00378c966d1473ab2f2e36902cfe881", "40dbba14c84047c59dbba3fdc193688d"]
db = SessionLocal()
try:
    for eid in ids:
        print(f"\n=== extraction {eid} ===")
        extraction = db.get(Extraction, uuid.UUID(eid))
        if extraction is None:
            print("  (not found)")
            continue
        data = ExtractionData.model_validate(extraction.data)
        try:
            summary = save_confirmed_extraction(db, extraction, data)
            print("  SUCCESS:", summary)
        except Exception:
            print("  FAILED:")
            traceback.print_exc()
        finally:
            db.rollback()
finally:
    db.close()

print(f"\ntemp dir: {tmp}")
