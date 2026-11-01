"""The Evidence Packet - the single contract between the CV pipeline and the LLM.

This module defines the ONLY interface across the architecture's central boundary.
The computer-vision pipeline produces one of these; the Ollama agent consumes it and
nothing else.

Two rules govern every model in this file:

1.  **No image data, ever.** No bytes, no paths, no URLs, no base64. The LLM must not be
    able to see the photograph. Enforced at runtime by ``app.llm.guard`` and at test time
    by ``tests/test_llm_guard.py``.

2.  **Unmeasured is ``None``, never zero and never a guess.** A missing measurement and a
    measurement of zero mean completely different things to a reasoning agent. Any field
    the pipeline could not compute stays ``None`` and the reason goes in ``warnings``.

See PROJECT_ROADMAP.md section 6 for the specification this implements.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# Bump on any breaking change to the packet's shape. Consumers assert on this.
SCHEMA_VERSION = "1.1"

Probability = Annotated[float, Field(ge=0.0, le=1.0)]
"""A value in [0, 1]. Used for both confidences and calibrated probabilities."""


class StrictModel(BaseModel):
    """Base for every packet model.

    ``extra="forbid"`` is deliberate: a typo'd field name should fail loudly at the
    boundary rather than silently vanishing and leaving the LLM reasoning over
    incomplete evidence.
    """

    model_config = ConfigDict(extra="forbid", use_enum_values=False)


# --------------------------------------------------------------------------------------
# Controlled vocabulary
#
# These enums are the shared language between the Part 4 feature extractor and the
# Part 7 breed database. They MUST stay reconciled - Part 7 ships a test that fails if
# the two drift apart. Do not add a value here without adding it to the breed database
# vocabulary as well.
# --------------------------------------------------------------------------------------


class Exposure(StrEnum):
    OK = "ok"
    UNDEREXPOSED = "underexposed"
    OVEREXPOSED = "overexposed"


class QualityIssue(StrEnum):
    TOO_SMALL = "too_small"
    BLURRY = "blurry"
    MOTION_BLUR = "motion_blur"
    UNDEREXPOSED = "underexposed"
    OVEREXPOSED = "overexposed"
    LOW_CONTRAST = "low_contrast"
    NOISY = "noisy"
    COLOUR_CAST = "colour_cast"
    SUBJECT_TOO_SMALL = "subject_too_small"


class ViewAngle(StrEnum):
    PROFILE_LEFT = "profile_left"
    PROFILE_RIGHT = "profile_right"
    THREE_QUARTER = "three_quarter"
    FRONTAL = "frontal"
    REAR = "rear"
    UNKNOWN = "unknown"


class Posture(StrEnum):
    STANDING = "standing"
    SITTING = "sitting"
    LYING = "lying"
    RUNNING = "running"
    JUMPING = "jumping"
    UNKNOWN = "unknown"


class CoatLength(StrEnum):
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"
    HAIRLESS = "hairless"
    UNKNOWN = "unknown"


class CoatTexture(StrEnum):
    SMOOTH = "smooth"
    WIRY = "wiry"
    SILKY = "silky"
    CURLY = "curly"
    WAVY = "wavy"
    DOUBLE = "double"
    CORDED = "corded"
    UNKNOWN = "unknown"


class CoatPattern(StrEnum):
    SOLID = "solid"
    BICOLOUR = "bicolour"
    TRICOLOUR = "tricolour"
    BRINDLE = "brindle"
    MERLE = "merle"
    TICKED = "ticked"
    SADDLE = "saddle"
    MASKED = "masked"
    PIEBALD = "piebald"
    SABLE = "sable"
    UNKNOWN = "unknown"


class EarShape(StrEnum):
    ERECT = "erect"
    DROP = "drop"
    SEMI_ERECT = "semi_erect"
    ROSE = "rose"
    BUTTON = "button"
    CROPPED = "cropped"
    UNKNOWN = "unknown"


class TailCarriage(StrEnum):
    CURLED_OVER_BACK = "curled_over_back"
    SICKLE = "sickle"
    STRAIGHT_HORIZONTAL = "straight_horizontal"
    LOW_HANGING = "low_hanging"
    UPRIGHT = "upright"
    DOCKED = "docked"
    BOBTAIL = "bobtail"
    PLUMED = "plumed"
    UNKNOWN = "unknown"


class BreedDecision(StrEnum):
    """How much weight the downstream system may place on the prediction."""

    CONFIDENT = "confident"
    PROVISIONAL = "provisional"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


# --------------------------------------------------------------------------------------
# Packet sections
# --------------------------------------------------------------------------------------


class ImageQuality(StrictModel):
    """Stage A output. Populated in Part 2."""

    usable: bool = Field(
        description="False means the pipeline should stop and ask for another photo."
    )
    degraded: bool = Field(
        default=False,
        description="Usable but flawed. Analysis proceeds; results carry a visible warning.",
    )
    width: int | None = None
    height: int | None = None
    blur_score: float | None = Field(
        default=None,
        description=(
            "Edge sharpness: 99th-percentile gradient magnitude normalised by contrast. "
            "Higher is sharper. Below roughly 4 the photo is unusable. Deliberately not "
            "Laplacian variance, which measures texture density and reads low for a sharp "
            "photo of a smooth-coated dog against a plain background."
        ),
    )
    exposure: Exposure | None = None
    contrast: float | None = None
    noise_estimate: float | None = None
    subject_coverage: Probability | None = Field(
        default=None, description="Fraction of the frame occupied by the dog. Requires Stage C."
    )
    issues: list[QualityIssue] = Field(default_factory=list)


class BoundingBox(StrictModel):
    """A box as fractions of the analysis image, origin top-left.

    Normalised rather than pixels so the packet means the same thing regardless of what
    resolution the pipeline happened to work at, and so the frontend can draw it as
    percentages over whatever size the photo is displayed at.
    """

    x: float
    y: float
    width: float
    height: float


class SpeciesGuess(StrictModel):
    label: str
    confidence: Probability


class Detection(StrictModel):
    """Stages B and C output. Populated in Part 3."""

    animal_present: bool
    is_dog: bool
    dog_confidence: Probability | None = None
    competing_species: list[SpeciesGuess] = Field(
        default_factory=list,
        description="What else the detector considered. Populated when is_dog is False.",
    )
    dog_count: int = 0
    bbox: BoundingBox | None = Field(default=None, description="The selected subject dog.")
    dog_boxes: list[BoundingBox] = Field(
        default_factory=list,
        description=(
            "Every dog found, ranked by the subject score. Present so a photo with more "
            "than one dog can show the user which one was analysed, and let them switch."
        ),
    )
    subject_index: int | None = Field(
        default=None, description="Index into dog_boxes of the dog that was analysed."
    )
    truncated: bool = Field(default=False, description="Dog runs off the frame edge.")
    occluded: bool = Field(default=False, description="Dog partly hidden behind something.")


class Segmentation(StrictModel):
    """Stage D output. Populated in Part 3."""

    mask_available: bool = False
    mask_quality: Probability | None = None
    mask_area_px: int | None = None
    edge_contact_fraction: Probability | None = Field(
        default=None, description="Share of the mask boundary touching the frame edge."
    )


class Keypoint(StrictModel):
    name: str
    x: float
    y: float
    confidence: Probability


class Pose(StrictModel):
    """Stage F output. Populated in Part 4."""

    model_name: str | None = None
    view: ViewAngle = ViewAngle.UNKNOWN
    posture: Posture = Posture.UNKNOWN
    keypoints: list[Keypoint] = Field(default_factory=list)
    usable_for_measurement: bool = Field(
        default=False,
        description="False when the view or posture makes proportion measurement meaningless.",
    )
    asymmetry_flags: list[str] = Field(
        default_factory=list,
        description="Observations only - never findings. Feeds triage as context, not diagnosis.",
    )


class Morphometrics(StrictModel):
    """Scale-invariant body proportions. Populated in Part 4.

    Every ratio is ``None`` when it could not be measured. ``confidence`` carries a
    per-field confidence for those that could.
    """

    height_to_length_ratio: float | None = None
    leg_to_body_ratio: float | None = None
    muzzle_to_skull_ratio: float | None = None
    chest_depth_ratio: float | None = None
    ear_to_head_ratio: float | None = None
    tail_to_body_ratio: float | None = None
    confidence: dict[str, Probability] = Field(default_factory=dict)


class ColourRegion(StrictModel):
    name: str = Field(description="A term from the controlled colour vocabulary.")
    coverage: Probability
    lab: list[float] | None = Field(default=None, description="CIELAB centroid [L, a, b].")


class Appearance(StrictModel):
    """Stage E output. Populated in Part 4."""

    coat_colours: list[ColourRegion] = Field(default_factory=list)
    colour_confidence: Probability | None = None
    coat_pattern: CoatPattern = CoatPattern.UNKNOWN
    coat_length: CoatLength = CoatLength.UNKNOWN
    coat_texture: CoatTexture = CoatTexture.UNKNOWN
    ear_shape: EarShape = EarShape.UNKNOWN
    ear_confidence: Probability | None = None
    tail_carriage: TailCarriage = TailCarriage.UNKNOWN


class DepthInfo(StrictModel):
    """Stage G output. GATED - see PROJECT_ROADMAP.md section 5.4.

    Present only if the Part 4 go/no-go experiment justifies keeping depth estimation.
    Its honest use is trust-scoring the proportions, not identifying the breed.
    """

    available: bool = False
    foreshortening_score: float | None = Field(
        default=None, description="Higher means the dog is angled toward the camera."
    )
    measurements_trustworthy: bool | None = None


class BreedCandidate(StrictModel):
    breed: str = Field(description="Canonical snake_case breed ID from the Part 5 taxonomy.")
    probability: Probability


class BreedPrediction(StrictModel):
    """Stage H output. Populated in Part 6."""

    model_version: str | None = None
    top_1: BreedCandidate | None = None
    alternatives: list[BreedCandidate] = Field(default_factory=list)
    calibrated: bool = Field(
        default=False, description="True once temperature scaling has been applied."
    )
    ood_score: float | None = None
    decision: BreedDecision = BreedDecision.INSUFFICIENT_EVIDENCE
    possible_mixed_breed: bool = False


class HealthSign(StrEnum):
    HAIR_LOSS = "hair_loss"
    REDNESS = "redness"
    CRUSTING = "crusting"
    SCALING = "scaling"
    WOUND = "wound"
    SWELLING = "swelling"
    DISCHARGE = "discharge"
    EYE_CHANGE = "eye_change"
    EAR_CHANGE = "ear_change"
    VISIBLE_PARASITE = "visible_parasite"
    BODY_CONDITION_CONCERN = "body_condition_concern"
    MOBILITY_POSTURE = "mobility_posture"


class HealthUrgency(StrEnum):
    NOT_ASSESSED = "not_assessed"
    ROUTINE = "routine"
    SOON = "soon"
    URGENT = "urgent"


class HealthScreeningStatus(StrEnum):
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    UNCERTAIN = "uncertain"
    VISIBLE_SIGN_DETECTED = "visible_sign_detected"


class ObservationExtent(StrEnum):
    SMALL = "small"
    MODERATE = "moderate"
    EXTENSIVE = "extensive"
    UNKNOWN = "unknown"


_PROHIBITED_HEALTH_LANGUAGE = re.compile(
    r"\b(?:diagnos(?:e|ed|is)|prescrib(?:e|ed|ing)|dosage|dose|confirmed|definitely|certainly|"
    r"treat(?:ment|ed|ing)?|medicat(?:e|ed|ion|ing)|antibiotic|administer|apply|give|"
    r"infection|mange|scabies|dermatitis|fracture|cancer|allergy)\b"
    r"|\b\d+(?:\.\d+)?\s*(?:mg|mcg|ml|milligrams?|micrograms?|millilit(?:er|re)s?)\b",
    re.IGNORECASE,
)


class HealthObservation(StrictModel):
    """A bounded visual observation; never a diagnosis or treatment recommendation."""

    sign: HealthSign
    present: bool
    confidence: Probability | None = None
    quality_sufficient: bool = Field(
        default=True,
        description="False means the image is inadequate to support this observation.",
    )
    location: str | None = Field(
        default=None,
        description="Plain anatomical region only; not a disease, diagnosis, or prescription.",
    )
    extent: ObservationExtent = ObservationExtent.UNKNOWN
    evidence_note: str | None = Field(
        default=None,
        description="Neutral description of visible evidence; do not name a disease or treatment.",
    )
    possible_explanations: list[str] = Field(
        default_factory=list,
        description="Non-diagnostic possibilities for triage context, never confirmed causes.",
    )
    urgency: HealthUrgency = Field(
        default=HealthUrgency.NOT_ASSESSED,
        description="Triage urgency only: not_assessed, routine, soon, or urgent.",
    )

    @field_validator("evidence_note")
    @classmethod
    def evidence_must_be_observation_only(cls, value: str | None) -> str | None:
        if value is not None and _PROHIBITED_HEALTH_LANGUAGE.search(value):
            raise ValueError("health evidence must use observation-only, non-prescriptive language")
        return value

    @field_validator("possible_explanations")
    @classmethod
    def explanations_must_be_non_diagnostic(cls, value: list[str]) -> list[str]:
        if any(_PROHIBITED_HEALTH_LANGUAGE.search(item) for item in value):
            raise ValueError("health explanations must not contain diagnosis or prescription language")
        return value

    @model_validator(mode="after")
    def present_requires_sufficient_quality(self) -> HealthObservation:
        if self.present and not self.quality_sufficient:
            raise ValueError("a present health sign requires sufficient image quality")
        return self


class FeatureAgreement(StrictModel):
    """How the observed features compare to what the breed database expects. Part 7."""

    breed: str
    matches: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    unmeasured: list[str] = Field(default_factory=list)
    within_variation: list[str] = Field(default_factory=list)
    agreement_score: Probability | None = None


class EvidencePacket(StrictModel):
    """The complete, versioned evidence bundle handed to the reasoning layer.

    This object crosses the CV/LLM boundary. It contains no pixels.
    """

    schema_version: str = SCHEMA_VERSION
    analysis_id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    image_quality: ImageQuality
    detection: Detection | None = None
    segmentation: Segmentation | None = None
    pose: Pose | None = None
    morphometrics: Morphometrics | None = None
    appearance: Appearance | None = None
    depth: DepthInfo | None = None
    breed_prediction: BreedPrediction | None = None
    health_observations: list[HealthObservation] = Field(
        default_factory=list,
        description="Visible signs only. Empty means no health sign was recorded.",
    )
    health_screening_status: HealthScreeningStatus = Field(
        default=HealthScreeningStatus.INSUFFICIENT_EVIDENCE,
        description="Conservative screening outcome; never a diagnosis.",
    )

    breed_reference: dict[str, object] = Field(
        default_factory=dict,
        description="Expected features for the top-k breeds, joined from the Part 7 database.",
    )
    feature_agreement: list[FeatureAgreement] = Field(default_factory=list)

    warnings: list[str] = Field(
        default_factory=list,
        description="Human-readable notes on what degraded or could not be computed.",
    )
    stages_completed: list[str] = Field(default_factory=list)


__all__ = [
    "SCHEMA_VERSION",
    "Appearance",
    "BoundingBox",
    "BreedCandidate",
    "BreedDecision",
    "BreedPrediction",
    "HealthObservation",
    "HealthScreeningStatus",
    "HealthSign",
    "HealthUrgency",
    "CoatLength",
    "CoatPattern",
    "CoatTexture",
    "ColourRegion",
    "DepthInfo",
    "Detection",
    "EarShape",
    "EvidencePacket",
    "Exposure",
    "FeatureAgreement",
    "ImageQuality",
    "Keypoint",
    "Morphometrics",
    "ObservationExtent",
    "Pose",
    "Posture",
    "QualityIssue",
    "Segmentation",
    "SpeciesGuess",
    "TailCarriage",
    "ViewAngle",
]
