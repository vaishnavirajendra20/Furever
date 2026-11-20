"""Launch the unchanged application with an identity probe for safe process reuse."""

from __future__ import annotations

import os

import uvicorn
from app.main import app


@app.get("/__furever_instance", include_in_schema=False)
def package_instance():
    return {"instance": os.environ["FUREVER_INSTANCE"], "kind": "backend"}


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=int(os.environ.get("FUREVER_BACKEND_PORT", "8000")),
        log_level="info",
    )
