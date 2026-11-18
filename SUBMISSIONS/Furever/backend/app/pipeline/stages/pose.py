"""Stage F - locate the dog's landmarks, then decide what they permit.

The stage does three things in order: run ViTPose, classify view and posture from the
landmarks, and measure the proportions those two permit. The ordering is the point - view
and posture are gates, and computing ratios before knowing them would produce numbers that
look measured and are not.

A failed or low-confidence pose is not an error. It leaves ``pose.usable_for_measurement``
false and every ratio ``None``, and the analysis carries on: the classifier in Part 6 does
not depend on pose, so a dog in an awkward posture still gets identified. It gets fewer
features, not wrong ones.
"""

from __future__ import annotations

import structlog

from app.config import get_settings
from app.cv import contour_features, morphometrics, view_posture
from app.cv.geometry import Box
from app.cv.pose import PoseEstimator, PoseResult
from app.pipeline.base import PipelineStage
from app.pipeline.context import PipelineContext
from app.pipeline.model_manager import model_manager
from app.schemas.evidence import Keypoint, Pose

logger = structlog.get_logger(__name__)

MODEL_KEY = "pose"


class PoseStage(PipelineStage):
    """Produce keypoints, view, posture and the morphometrics they allow."""

    name = "pose"
    label = "Measuring the dog's build"
    version = "1.0"
    requires = ("segmentation",)
    provides = ("pose", "morphometrics", "pose_result")
    needs_gpu = True

    def __init__(self) -> None:
        model_manager.ensure_registered(MODEL_KEY, lambda: PoseEstimator().load())

    def warmup(self) -> None:
        model_manager.get(MODEL_KEY)

    def release(self) -> None:
        model_manager.release(MODEL_KEY)

    def run(self, context: PipelineContext) -> PipelineContext:
        image = context.artifacts.get("analysis_image")
        box: Box | None = context.artifacts.get("subject_box")
        if image is None or box is None:
            raise RuntimeError("PoseStage requires 'analysis_image' and 'subject_box'")

        settings = get_settings()
        floor = settings.pose_keypoint_confidence_floor

        estimator: PoseEstimator = model_manager.get(MODEL_KEY)
        pose_result: PoseResult = estimator.estimate(image, box)
        context.artifacts["pose_result"] = pose_result

        decision = view_posture.classify(
            pose_result, floor=floor, min_points=settings.pose_min_confident_keypoints
        )

        mask = context.artifacts.get("mask")
        mask_usable = self._mask_usable(context)

        measured = morphometrics.measure(
            pose_result,
            decision,
            floor=floor,
            mask=mask,
            mask_usable=mask_usable,
            asymmetry_threshold=settings.asymmetry_threshold,
        )

        # Ear and tail ratios come from the contour, because AP-10K has neither landmark.
        contours = contour_features.analyse(
            mask, pose_result, decision.view, floor, mask_usable
        ) if mask is not None else contour_features.ContourFeatures()
        context.artifacts["contour_features"] = contours

        if contours.ear_to_head_ratio is not None:
            measured.ratios["ear_to_head_ratio"] = contours.ear_to_head_ratio
            measured.confidence["ear_to_head_ratio"] = contours.ear_confidence or 0.3
            measured.refusals.pop("ear_to_head_ratio", None)
        if contours.tail_to_body_ratio is not None:
            measured.ratios["tail_to_body_ratio"] = contours.tail_to_body_ratio
            measured.confidence["tail_to_body_ratio"] = 0.4
            measured.refusals.pop("tail_to_body_ratio", None)

        context.packet.pose = Pose(
            model_name=pose_result.model_name,
            view=decision.view,
            posture=decision.posture,
            keypoints=self._to_packet_keypoints(pose_result, image, floor),
            usable_for_measurement=decision.usable_for_measurement,
            asymmetry_flags=measured.asymmetry_flags,
        )
        context.packet.morphometrics = measured.to_packet()

        logger.info(
            "pose.complete",
            analysis_id=str(context.analysis_id),
            view=decision.view.value,
            posture=decision.posture.value,
            usable=decision.usable_for_measurement,
            confident_keypoints=pose_result.count_above(floor),
            measured=sorted(measured.ratios),
            refused=measured.refusals,
        )

        if not decision.usable_for_measurement:
            context.warn(
                "The dog's position in this photo means its body proportions could not be "
                "measured. A side-on photo of the dog standing would allow more."
            )
        return context

    def _mask_usable(self, context: PipelineContext) -> bool:
        """Whether the outline is good enough to measure against.

        Part 3 measures mask quality independently of what SAM claims; below the
        configured floor the outline is shown to the user but never measured from.
        """
        segmentation = context.packet.segmentation
        if segmentation is None or not segmentation.mask_available:
            return False
        if segmentation.mask_quality is None:
            # A mask reported as available but unscored is not one to measure against.
            # Treating a missing score as "good enough" is exactly the guess this project
            # refuses to make.
            return False
        return segmentation.mask_quality >= get_settings().min_mask_quality

    def _to_packet_keypoints(
        self, pose_result: PoseResult, image: object, floor: float
    ) -> list[Keypoint]:
        """Normalise keypoints to fractions of the image, like every other packet box.

        Only confident landmarks cross into the packet. A low-confidence point is not
        evidence, and including it would invite the Part 8 agent to reason from a position
        the pipeline does not actually believe.
        """
        width, height = image.size  # type: ignore[attr-defined]
        if width <= 0 or height <= 0:
            return []
        return [
            Keypoint(
                name=point.name,
                x=round(min(max(point.x / width, 0.0), 1.0), 4),
                y=round(min(max(point.y / height, 0.0), 1.0), 4),
                confidence=round(point.confidence, 3),
            )
            for point in pose_result.points
            if point.confidence >= floor
        ]


__all__ = ["MODEL_KEY", "PoseStage"]
