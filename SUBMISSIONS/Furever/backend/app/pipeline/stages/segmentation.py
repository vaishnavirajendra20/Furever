"""Stage D - isolate the dog from its background.

SAM 2.1 is prompted with the detection box, its mask is cleaned up and then *measured*
independently of anything the model claims about itself. That independent measurement is
the point: Part 4 derives body proportions from this outline, so a mask that quietly
leaked into the background would corrupt every downstream number while looking fine.

A poor mask does not stop the analysis. It lowers ``mask_quality``, and later stages
refuse to measure from an outline below the configured floor.
"""

from __future__ import annotations

import numpy as np
import structlog

from app.config import get_settings
from app.cv import crops
from app.cv.geometry import Box
from app.cv.masks import postprocess
from app.cv.segmenter import Segmenter
from app.pipeline.base import PipelineStage
from app.pipeline.context import PipelineContext
from app.pipeline.model_manager import model_manager
from app.schemas.evidence import QualityIssue, Segmentation
from app.storage.session_store import session_store

logger = structlog.get_logger(__name__)

MODEL_KEY = "segmenter"


class SegmentationStage(PipelineStage):
    """Produce and measure the dog's mask, and the crops derived from it."""

    name = "segmentation"
    label = "Separating the dog from the background"
    version = "1.0"
    requires = ("subject",)
    provides = ("segmentation", "mask", "dog_crop", "dog_crop_clean")
    needs_gpu = True

    def __init__(self) -> None:
        model_manager.ensure_registered(MODEL_KEY, lambda: Segmenter().load())

    def warmup(self) -> None:
        model_manager.get(MODEL_KEY)

    def release(self) -> None:
        model_manager.release(MODEL_KEY)

    def run(self, context: PipelineContext) -> PipelineContext:
        image = context.artifacts.get("analysis_image")
        box: Box | None = context.artifacts.get("subject_box")
        if image is None or box is None:
            raise RuntimeError("SegmentationStage requires 'analysis_image' and 'subject_box'")

        segmenter: Segmenter = model_manager.get(MODEL_KEY)
        raw_mask, model_iou = segmenter.segment(image, box)
        result = postprocess(raw_mask, box)

        width, height = image.size
        settings = get_settings()

        logger.info(
            "segmentation.complete",
            analysis_id=str(context.analysis_id),
            model_iou=round(model_iou, 3),
            quality=result.quality,
            box_fill=result.box_fill,
            solidity=result.solidity,
            plausible=result.plausible,
        )

        if not result.plausible:
            # The outline is unusable, but the detection is not in doubt - the analysis
            # continues without a mask rather than throwing the photo away.
            context.packet.segmentation = Segmentation(
                mask_available=False,
                mask_quality=0.0,
                mask_area_px=result.area_px or None,
                edge_contact_fraction=round(result.edge_contact, 4),
            )
            context.warn(
                "The dog's outline could not be traced reliably, so measurements based on "
                "its shape are unavailable."
            )
            self._save_overlay(context, image, None, box)
            return context

        context.artifacts["mask"] = result.mask
        context.artifacts["mask_result"] = result
        context.artifacts["dog_crop"], used_box = crops.tight_crop(
            image, box, settings.crop_margin_fraction
        )
        context.artifacts["dog_crop_box"] = used_box
        context.artifacts["dog_crop_clean"] = crops.background_suppressed(
            image, result.mask, box, settings.crop_margin_fraction
        )

        context.packet.segmentation = Segmentation(
            mask_available=True,
            mask_quality=result.quality,
            mask_area_px=result.area_px,
            edge_contact_fraction=round(result.edge_contact, 4),
        )

        # subject_coverage belongs to image quality: it is what turns "sharp photo" into
        # "sharp photo of a dog that is big enough to identify".
        coverage = result.area_px / float(width * height)
        context.packet.image_quality.subject_coverage = round(coverage, 4)

        if context.packet.detection is not None:
            # Detection could only guess at occlusion from the box; the mask knows.
            context.packet.detection.occluded = result.occluded

        if result.quality < settings.min_mask_quality:
            context.warn(
                "The dog's outline is only roughly traced, so shape-based measurements are "
                "less reliable."
            )
        if result.occluded:
            context.warn(
                "Part of the dog appears to be hidden, which limits how much can be measured."
            )
        if coverage < settings.min_subject_coverage:
            if QualityIssue.SUBJECT_TOO_SMALL not in context.packet.image_quality.issues:
                context.packet.image_quality.issues.append(QualityIssue.SUBJECT_TOO_SMALL)
            context.packet.image_quality.degraded = True
            context.warn(
                "The dog occupies only a small part of the frame. A closer photo would give a "
                "more confident result."
            )

        self._save_overlay(context, image, result.mask, box)
        return context

    def _save_overlay(
        self,
        context: PipelineContext,
        image: object,
        mask: np.ndarray | None,
        box: Box,
    ) -> None:
        """Persist the overlay before artifacts are dropped, so the UI can show it.

        It goes into the same session directory as the upload, so the existing TTL sweep
        and the user's delete control remove it along with everything else.
        """
        candidates = context.artifacts.get("dog_candidates") or []
        others = [c.detection.box for c in candidates if c.detection.box is not box]
        try:
            composed = crops.overlay(image, mask, box, others)  # type: ignore[arg-type]
            session_store.save_overlay(context.analysis_id, composed)
        except Exception:
            # An overlay is a nicety. Losing it must not lose the analysis.
            logger.exception("segmentation.overlay_failed", analysis_id=str(context.analysis_id))


__all__ = ["MODEL_KEY", "SegmentationStage"]
