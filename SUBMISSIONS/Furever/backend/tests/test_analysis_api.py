"""End-to-end tests for the analysis endpoints.

Covers the distinction the API makes deliberately: a file that cannot be decoded is a 422,
while a photo that decodes fine but fails the quality gate is a 200 whose state is
``rejected``. The second is a successful analysis with a negative result, not an error.
"""

from __future__ import annotations

import time
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.storage.session_store import session_store

FORMATS = Path(__file__).parent / "fixtures" / "formats"
GENERATED = Path(__file__).parent / "fixtures" / "generated"


def _upload(client: TestClient, path: Path, filename: str | None = None):
    return client.post(
        "/analysis",
        files={"file": (filename or path.name, path.read_bytes(), "image/jpeg")},
    )


def _await_result(client: TestClient, analysis_id: str, timeout: float = 10.0) -> dict:
    """Poll until the background pipeline finishes."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        body = client.get(f"/analysis/{analysis_id}").json()
        if body["state"] != "running":
            return body
        time.sleep(0.05)
    raise AssertionError("analysis did not finish within the timeout")


# -- the happy path ----------------------------------------------------------------------


def test_good_photo_completes(client: TestClient) -> None:
    response = _upload(client, GENERATED / "good_00.png")
    assert response.status_code == 202

    analysis_id = response.json()["analysis_id"]
    result = _await_result(client, analysis_id)

    assert result["state"] == "complete"
    assert result["packet"] is not None
    assert result["packet"]["image_quality"]["usable"] is True
    assert "quality" in result["packet"]["stages_completed"]

    client.delete(f"/analysis/{analysis_id}")


def test_breed_prediction_present_for_a_good_photo(client: TestClient) -> None:
    """Part 6 task 12: BreedStage populates `breed_prediction` end-to-end.

    Uses the stub classifier (conftest.py's `stub_cv_models`), not a real checkpoint - this
    is about the stage being wired into the pipeline and the packet, not about accuracy.
    """
    analysis_id = _upload(client, GENERATED / "good_03.png").json()["analysis_id"]
    packet = _await_result(client, analysis_id)["packet"]

    breed = packet["breed_prediction"]
    assert breed["decision"] == "confident"
    assert breed["top_1"]["breed"] == "labrador_retriever"
    assert breed["calibrated"] is True
    assert "breed" in packet["stages_completed"]
    client.delete(f"/analysis/{analysis_id}")


def test_packet_records_original_dimensions(client: TestClient) -> None:
    analysis_id = _upload(client, GENERATED / "good_01.png").json()["analysis_id"]
    packet = _await_result(client, analysis_id)["packet"]
    assert packet["image_quality"]["width"] == 1400
    assert packet["image_quality"]["height"] == 1050
    client.delete(f"/analysis/{analysis_id}")


def test_packet_contains_no_image_data(client: TestClient) -> None:
    """The architectural rule, checked at the API boundary as well as in the LLM guard."""
    analysis_id = _upload(client, GENERATED / "good_02.png").json()["analysis_id"]
    packet = _await_result(client, analysis_id)["packet"]

    serialised = str(packet)
    assert "data:image" not in serialised
    assert ".png" not in serialised
    assert "uploads" not in serialised
    client.delete(f"/analysis/{analysis_id}")


# -- quality rejection (a result, not an error) -------------------------------------------


def test_unusable_photo_is_rejected_with_a_reason(client: TestClient) -> None:
    analysis_id = _upload(client, GENERATED / "exposure_near_black.png").json()["analysis_id"]
    result = _await_result(client, analysis_id)

    assert result["state"] == "rejected"
    assert result["message"]
    assert "too dark" in result["message"]
    # Still a 200 with a full packet - the pipeline did its job.
    assert result["packet"]["image_quality"]["usable"] is False
    client.delete(f"/analysis/{analysis_id}")


def test_rejection_message_includes_guidance(client: TestClient) -> None:
    analysis_id = _upload(client, GENERATED / "blur_defocus_r9.png").json()["analysis_id"]
    result = _await_result(client, analysis_id)
    assert result["state"] == "rejected"
    assert "Try again" in result["message"]
    client.delete(f"/analysis/{analysis_id}")


def test_degraded_photo_still_completes_with_a_warning(client: TestClient) -> None:
    analysis_id = _upload(client, GENERATED / "blur_defocus_r2.png").json()["analysis_id"]
    result = _await_result(client, analysis_id)

    assert result["state"] == "complete"
    assert result["packet"]["image_quality"]["degraded"] is True
    assert result["packet"]["warnings"]
    client.delete(f"/analysis/{analysis_id}")


# -- upload rejection (an error) ----------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("not_an_image.jpg", "unknown_format"),
        ("corrupt_truncated.jpg", "corrupt"),
        ("animated.gif", "animated"),
        ("decode_bomb.png", "too_many_pixels"),
    ],
)
def test_unusable_files_return_422_with_a_specific_code(
    client: TestClient, name: str, code: str
) -> None:
    response = _upload(client, FORMATS / name)
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail["code"] == code
    assert detail["message"]


def test_empty_upload_is_rejected(client: TestClient) -> None:
    response = client.post("/analysis", files={"file": ("empty.jpg", b"", "image/jpeg")})
    assert response.status_code == 422


def test_oversized_upload_is_rejected(client: TestClient) -> None:
    payload = b"\xff\xd8\xff" + b"\x00" * (16 * 1024 * 1024)
    response = client.post("/analysis", files={"file": ("big.jpg", payload, "image/jpeg")})
    assert response.status_code == 413


# -- lifecycle ---------------------------------------------------------------------------


def test_unknown_analysis_returns_404(client: TestClient) -> None:
    response = client.get(f"/analysis/{uuid4()}")
    assert response.status_code == 404
    assert response.json()["detail"]["message"]


def test_delete_removes_the_stored_images(client: TestClient) -> None:
    """Backs the user's 'delete my data now' control."""
    analysis_id = _upload(client, GENERATED / "good_03.png").json()["analysis_id"]
    _await_result(client, analysis_id)

    from uuid import UUID

    assert session_store.exists(UUID(analysis_id))

    assert client.delete(f"/analysis/{analysis_id}").status_code == 204
    assert not session_store.exists(UUID(analysis_id))
    assert client.get(f"/analysis/{analysis_id}").status_code == 404


def test_heic_upload_works(client: TestClient) -> None:
    """iPhone default format - a large share of real uploads."""
    response = client.post(
        "/analysis",
        files={"file": ("photo.heic", (FORMATS / "photo.heic").read_bytes(), "image/heic")},
    )
    assert response.status_code == 202
    result = _await_result(client, response.json()["analysis_id"])
    assert result["state"] in {"complete", "rejected"}
    client.delete(f"/analysis/{response.json()['analysis_id']}")


# -- progress stream ----------------------------------------------------------------------


def test_progress_stream_reports_stages_and_completes(client: TestClient) -> None:
    analysis_id = _upload(client, GENERATED / "good_04.png").json()["analysis_id"]

    with client.stream("GET", f"/analysis/{analysis_id}/progress") as stream:
        body = "".join(chunk for chunk in stream.iter_text())

    assert "quality" in body
    assert "complete" in body
    client.delete(f"/analysis/{analysis_id}")


def test_progress_for_unknown_analysis_is_404(client: TestClient) -> None:
    assert client.get(f"/analysis/{uuid4()}/progress").status_code == 404


def test_stage_list_reflects_what_is_built(client: TestClient) -> None:
    """Only stages that actually exist are advertised.

    The list includes the conservative Part 9 health-screening stage, which abstains until
    an approved measured checkpoint is installed.
    """
    stages = client.get("/pipeline/stages").json()
    assert [s["name"] for s in stages] == [
        "quality",
        "detection",
        "segmentation",
        "subject_quality",
        "pose",
        "appearance",
        "breed",
        "health_screening",
        "depth",
    ]
    assert stages[0]["label"] == "Checking photo quality"


# -- detection results and the subject switch (Part 3) -----------------------------------


def test_a_completed_analysis_serves_an_overlay(client: TestClient) -> None:
    """The overlay is the trust feature: it shows what the pipeline actually looked at."""
    analysis_id = _upload(client, GENERATED / "good_00.png").json()["analysis_id"]
    _await_result(client, analysis_id)

    response = client.get(f"/analysis/{analysis_id}/overlay")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    # A photograph of someone's dog must not linger in a cache after they delete it.
    assert response.headers["cache-control"] == "no-store"

    client.delete(f"/analysis/{analysis_id}")


def test_the_overlay_disappears_with_the_session(client: TestClient) -> None:
    analysis_id = _upload(client, GENERATED / "good_01.png").json()["analysis_id"]
    _await_result(client, analysis_id)
    client.delete(f"/analysis/{analysis_id}")

    assert client.get(f"/analysis/{analysis_id}/overlay").status_code == 404


def test_the_packet_carries_the_detection_and_the_outline(client: TestClient) -> None:
    analysis_id = _upload(client, GENERATED / "good_00.png").json()["analysis_id"]
    packet = _await_result(client, analysis_id)["packet"]

    assert packet["detection"]["is_dog"] is True
    assert packet["detection"]["bbox"] is not None
    # Normalised, so the frontend can draw it at any displayed size.
    assert 0.0 <= packet["detection"]["bbox"]["x"] <= 1.0
    assert packet["segmentation"]["mask_available"] is True
    assert packet["image_quality"]["subject_coverage"] is not None
    assert "segmentation" in packet["stages_completed"]

    client.delete(f"/analysis/{analysis_id}")


def test_choosing_a_different_subject_re_runs_the_analysis(client: TestClient) -> None:
    analysis_id = _upload(client, GENERATED / "good_00.png").json()["analysis_id"]
    _await_result(client, analysis_id)

    response = client.post(f"/analysis/{analysis_id}/subject", json={"subject_index": 0})
    assert response.status_code == 202

    packet = _await_result(client, analysis_id)["packet"]
    assert packet["detection"]["subject_index"] == 0

    client.delete(f"/analysis/{analysis_id}")


def test_choosing_a_subject_on_a_deleted_analysis_is_404(client: TestClient) -> None:
    assert client.post(f"/analysis/{uuid4()}/subject", json={"subject_index": 0}).status_code == 404


# -- error shape -------------------------------------------------------------------------
#
# Every failure must leave this application as {"detail": {"code", "message"}}. The
# frontend renders that message verbatim, so a response without one becomes generic copy
# on the user's screen - which is what "Request to /analysis failed." was.


def test_a_malformed_upload_still_returns_a_sentence(client: TestClient) -> None:
    """FastAPI reports validation errors as a list of field errors, which is not copy."""
    response = client.post("/analysis")

    assert response.status_code == 422
    detail = response.json()["detail"]
    assert isinstance(detail, dict)
    assert detail["code"] == "bad_request"
    assert detail["message"].endswith(".")


def test_an_unknown_route_returns_a_sentence(client: TestClient) -> None:
    """Starlette's own 404 detail is the bare string 'Not Found'."""
    response = client.get("/analysis/not-a-uuid/nonsense")

    assert response.status_code in (404, 422)
    detail = response.json()["detail"]
    assert isinstance(detail, dict)
    assert "message" in detail


def test_an_unhandled_error_returns_a_sentence(monkeypatch: pytest.MonkeyPatch) -> None:
    """A bug is not a user problem, but the user still needs to be told something true.

    Its own client, with ``raise_server_exceptions=False``: Starlette's error middleware
    sends the response and *then* re-raises so the server logs the traceback, and the
    default TestClient turns that re-raise into a test failure. A real HTTP client
    receives the response, which is what this asserts.
    """
    from app.main import app as fastapi_app
    from app.services import analysis_service as service_module

    async def explode(data: bytes):  # noqa: ANN202
        raise RuntimeError("simulated bug")

    monkeypatch.setattr(service_module.analysis_service, "submit", explode)

    with TestClient(fastapi_app, raise_server_exceptions=False) as isolated:
        response = isolated.post(
            "/analysis",
            files={"file": ("a.png", (GENERATED / "good_00.png").read_bytes(), "image/png")},
        )

    assert response.status_code == 500
    detail = response.json()["detail"]
    assert detail["code"] == "internal_error"
    assert "went wrong" in detail["message"]


@pytest.mark.parametrize("fmt", ["WEBP", "PNG"])
def test_animated_uploads_are_refused_with_a_specific_message(client: TestClient, fmt: str) -> None:
    import io

    from PIL import Image

    frames = [Image.new("RGB", (120, 90), (30, 40, 90 + i * 20)) for i in range(3)]
    buffer = io.BytesIO()
    frames[0].save(buffer, format=fmt, save_all=True, append_images=frames[1:], duration=100)

    response = client.post(
        "/analysis", files={"file": (f"a.{fmt.lower()}", buffer.getvalue(), "image/png")}
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "animated"


# -- concurrency -------------------------------------------------------------------------


def test_deleting_during_analysis_leaves_nothing_behind(client: TestClient) -> None:
    """The delete control promises "gone now", and a background run must not undo it.

    Found by deleting mid-pipeline: the segmentation stage wrote its overlay afterwards,
    and because that write created its own directory, a picture of the user's dog
    reappeared on disk moments after the deletion returned 204. The TTL sweeper would
    have removed it eventually, which is not what the button says.
    """
    analysis_id = _upload(client, GENERATED / "good_00.png").json()["analysis_id"]
    client.delete(f"/analysis/{analysis_id}")

    # Let whatever was in flight finish and try to write.
    _await_deleted(client, analysis_id)

    assert not session_store.paths_for(UUID(analysis_id)).root.exists()


def _await_deleted(client: TestClient, analysis_id: str, timeout: float = 15.0) -> None:
    """Give the background run time to finish after a delete."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if client.get(f"/analysis/{analysis_id}").status_code == 404:
            time.sleep(1.0)  # the run may still be mid-stage; let it try to write
            return
        time.sleep(0.05)


def test_a_superseded_run_does_not_end_the_new_run_early(client: TestClient) -> None:
    """Two subject switches in quick succession must not report the first one's ending.

    Both runs share one analysis id and therefore one progress stream. Without a run
    token, whichever finished first closed that stream and the client - told "finished" -
    then read state "running" and showed an error for a healthy analysis.
    """
    analysis_id = _upload(client, GENERATED / "good_00.png").json()["analysis_id"]
    _await_result(client, analysis_id)

    client.post(f"/analysis/{analysis_id}/subject", json={"subject_index": 0})
    client.post(f"/analysis/{analysis_id}/subject", json={"subject_index": 0})

    result = _await_result(client, analysis_id, timeout=20.0)
    assert result["state"] == "complete"
    assert result["packet"]["detection"]["is_dog"] is True

    client.delete(f"/analysis/{analysis_id}")


def test_switching_subject_keeps_the_original_dimensions(client: TestClient) -> None:
    """The resolution shown to the user must not change when they switch dog.

    The working copy has already had its EXIF rotation applied, so re-deriving the
    dimensions on a re-run reported 800x1200 for a photo the user uploaded as 1200x800.
    """
    analysis_id = _upload(client, GENERATED / "good_00.png").json()["analysis_id"]
    before = _await_result(client, analysis_id)["packet"]["image_quality"]

    client.post(f"/analysis/{analysis_id}/subject", json={"subject_index": 0})
    after = _await_result(client, analysis_id)["packet"]["image_quality"]

    assert (after["width"], after["height"]) == (before["width"], before["height"])

    client.delete(f"/analysis/{analysis_id}")
