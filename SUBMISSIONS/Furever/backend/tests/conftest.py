"""Shared test fixtures."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.accounts import models as _account_models  # noqa: F401
from app.assessments import models as _assessment_models  # noqa: F401
from app.db.base import Base

# Importing registers every ORM-backed table this project has on Base.metadata, so
# db_session's create_all below actually creates something. A future part adding its own
# models (Part 7's breed database) needs the same import added here.
from app.dogs import models as _dog_models  # noqa: F401
from app.extractions import models as _extraction_models  # noqa: F401
from app.main import app
from app.medications import models as _medication_models  # noqa: F401
from app.moods import models as _mood_models  # noqa: F401
from app.registry import models as _registry_models  # noqa: F401
from app.scans import models as _scan_models  # noqa: F401
from app.vet import models as _vet_models  # noqa: F401
from app.veterinarians import models as _veterinarian_models  # noqa: F401
from app.visits import models as _visit_models  # noqa: F401


@pytest.fixture
def db_session() -> Iterator[Session]:
    """An isolated in-memory database for tests that touch ORM-backed tables.

    Built with ``Base.metadata.create_all`` rather than a real Alembic run - production
    always goes through Alembic (CLAUDE.md: "Migrations go through Alembic, never
    create_all()"), but a disposable per-test schema needs only the current table shape,
    not migration history.
    """
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    """A TestClient with the application lifespan running.

    The context manager matters here rather than being tidiness. Analysis runs as a
    background ``asyncio`` task, and without entering the client's context each request
    gets its own short-lived event loop - the task is scheduled onto a loop that stops
    before it can run, so the analysis never finishes and the test times out.

    Entering the context also runs the lifespan, so the session sweeper starts and the
    startup sweep happens, matching production behaviour.
    """
    with TestClient(app) as test_client:
        yield test_client


class _StubDetector:
    """A detector that always finds one confident, centrally-placed dog.

    The API tests are about the HTTP surface and the job lifecycle, not about RT-DETR.
    Loading the real weights there would make the suite slow, non-deterministic and
    dependent on a 200 MB download - and would still not test anything the fixture
    evaluation (backend/scripts/evaluate_detection.py) does not already measure properly.
    """

    def detect(self, image, threshold=None):  # noqa: ANN001, ANN201 - test double
        from app.cv.detector import DetectedObject
        from app.cv.geometry import Box

        width, height = image.size
        box = Box(width * 0.25, height * 0.25, width * 0.75, height * 0.75)
        return [DetectedObject(label="dog", score=0.93, box=box)]


class _StubSegmenter:
    """Returns an ellipse filling most of the prompted box - a plausible dog shape."""

    def segment(self, image, box):  # noqa: ANN001, ANN201 - test double
        import numpy as np

        width, height = image.size
        yy, xx = np.mgrid[0:height, 0:width]
        cx, cy = box.centre
        radius_x = max(box.width / 2.4, 1.0)
        radius_y = max(box.height / 2.4, 1.0)
        inside = ((xx - cx) / radius_x) ** 2 + ((yy - cy) / radius_y) ** 2 <= 1.0
        return inside, 0.94


class _StubPoseEstimator:
    """A standing dog in left profile, laid out inside the prompted box.

    Positions are derived from the box rather than hard-coded so the stub stays consistent
    with whatever the stub detector produces. The layout is a *measurable* dog on purpose:
    profile view, standing posture, all 17 landmarks confident. Tests that need an
    unmeasurable dog build their own PoseResult rather than fighting this one.
    """

    model_name = "stub-vitpose"

    def estimate(self, image, box):  # noqa: ANN001, ANN201 - test double
        from app.cv.pose import PosePoint, PoseResult

        x1, y1 = box.x1, box.y1
        w, h = box.width, box.height

        # Fractions of the box: nose at the left, tail at the right, legs at the bottom.
        layout = {
            "nose": (0.05, 0.30),
            "left_eye": (0.12, 0.26),
            "right_eye": (0.13, 0.27),
            "neck": (0.28, 0.30),
            "tail_base": (0.88, 0.32),
            "left_shoulder": (0.34, 0.38),
            "right_shoulder": (0.35, 0.39),
            "left_elbow": (0.34, 0.62),
            "right_elbow": (0.35, 0.63),
            "left_front_paw": (0.33, 0.96),
            "right_front_paw": (0.36, 0.97),
            "left_hip": (0.82, 0.40),
            "right_hip": (0.83, 0.41),
            "left_knee": (0.82, 0.64),
            "right_knee": (0.83, 0.65),
            "left_back_paw": (0.81, 0.96),
            "right_back_paw": (0.84, 0.97),
        }
        from app.cv.pose import AP10K_KEYPOINTS

        points = tuple(
            PosePoint(
                name=name,
                x=x1 + layout[name][0] * w,
                y=y1 + layout[name][1] * h,
                confidence=0.9,
            )
            for name in AP10K_KEYPOINTS
        )
        return PoseResult(model_name=self.model_name, points=points)


class _StubBreedClassifier:
    """A confident, in-distribution breed call - reaches `BreedDecision.CONFIDENT` under
    `app.cv.breed_decision.decide()` given the other stubs' quality/mask numbers, so tests
    exercising the full evidence packet see a populated `breed_prediction` by default. A
    test wanting `PROVISIONAL`/`INSUFFICIENT_EVIDENCE` builds its own `ClassifierOutput`.
    """

    version = "stub-breed-v1"
    calibrated = True

    def predict(self, image):  # noqa: ANN001, ANN201 - test double
        from app.cv.breed_decision import ClassifierOutput
        from app.schemas.evidence import BreedCandidate

        return ClassifierOutput(
            top_1=BreedCandidate(breed="labrador_retriever", probability=0.91),
            alternatives=(
                BreedCandidate(breed="golden_retriever", probability=0.04),
                BreedCandidate(breed="chesapeake_bay_retriever", probability=0.02),
            ),
            ood_score=-5.0,
            ood_threshold=-1.0,
        )


class _StubDepthEstimator:
    """A depth map with a gentle left-to-right gradient - a side-on dog.

    Chosen so the stubbed pipeline produces a *low* foreshortening score: the default
    path through the tests should be the well-posed one, and a test wanting the angled
    case constructs its own map.
    """

    def predict(self, image):  # noqa: ANN001, ANN201 - test double
        import numpy as np

        width, height = image.size
        column = np.linspace(0.45, 0.55, width, dtype=np.float32)
        return np.tile(column, (height, 1))


@pytest.fixture(autouse=True)
def stub_cv_models(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """Swap the GPU models for test doubles everywhere.

    Autouse, so no test downloads weights or touches the GPU as a side effect. A test that
    genuinely wants the real models opts out with ``@pytest.mark.real_models`` - an
    explicit marker rather than undoing the patch from another fixture, because fixture
    teardown order made that work in isolation and not in a full run.
    """
    if request.node.get_closest_marker("real_models"):
        return

    from app.pipeline import model_manager as manager_module

    stubs = {
        "detector": _StubDetector(),
        "segmenter": _StubSegmenter(),
        "pose": _StubPoseEstimator(),
        "depth": _StubDepthEstimator(),
        "breed": _StubBreedClassifier(),
    }
    original = manager_module.ModelManager.get

    def get(self: manager_module.ModelManager, key: str):  # noqa: ANN202
        if key in stubs:
            return stubs[key]
        return original(self, key)

    monkeypatch.setattr(manager_module.ModelManager, "get", get)
