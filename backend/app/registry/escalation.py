"""Privacy-safe escalation policy for shared street-dog care passports.

Part 12 deliberately keeps escalation deterministic and separate from the AI model. A
visual observation can recommend human attention, but it cannot diagnose a condition or
prescribe treatment. This module turns the controlled health urgency values into clear,
actionable language and a shareable summary that contains no source-photo URL or GPS.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class EscalationPolicy:
    """The complete human-action contract for one urgency level."""

    urgency: str
    label: str
    priority: str
    heading: str
    message: str
    action: str
    show_vet_locator: bool
    show_rescue_guidance: bool


_POLICIES: dict[str, EscalationPolicy] = {
    "urgent": EscalationPolicy(
        urgency="urgent",
        label="Vet attention recommended soon",
        priority="high",
        heading="Please arrange a veterinary assessment within 24 hours",
        message=(
            "A visible concern was recorded. This is an observation, not a diagnosis. "
            "Please contact a veterinarian promptly, especially if the dog is worsening."
        ),
        action="Contact a vet or local animal-welfare team today",
        show_vet_locator=True,
        show_rescue_guidance=True,
    ),
    "soon": EscalationPolicy(
        urgency="soon",
        label="Vet check recommended",
        priority="medium",
        heading="Arrange a veterinary check when practical",
        message=(
            "A possible visible concern was recorded. It may have several explanations and "
            "cannot be confirmed from a photo alone."
        ),
        action="Ask a vet or rescue team for an assessment",
        show_vet_locator=True,
        show_rescue_guidance=True,
    ),
    "routine": EscalationPolicy(
        urgency="routine",
        label="Routine monitoring",
        priority="low",
        heading="Keep this observation in the care history",
        message=(
            "No urgent escalation is indicated by this observation. Recheck the dog when "
            "possible and seek professional advice if it changes or worsens."
        ),
        action="Monitor and arrange routine help if it persists",
        show_vet_locator=False,
        show_rescue_guidance=False,
    ),
    "not_assessed": EscalationPolicy(
        urgency="not_assessed",
        label="Needs human review",
        priority="low",
        heading="This observation is not enough to set urgency",
        message=(
            "The image record does not establish a health urgency. A human reviewer or vet "
            "should assess the dog if there is a concern."
        ),
        action="Ask a vet or experienced rescue team if concerned",
        show_vet_locator=False,
        show_rescue_guidance=True,
    ),
}


def escalation_policy(urgency: str | Any) -> EscalationPolicy:
    """Return a safe policy, treating unknown values as not assessed."""

    value = getattr(urgency, "value", urgency)
    return _POLICIES.get(str(value), _POLICIES["not_assessed"])


def _observation_rank(observation: Any) -> int:
    if not getattr(observation, "present", False):
        return -1
    if getattr(observation, "issue_status", "open") == "resolved":
        return -1
    return {"not_assessed": 0, "routine": 1, "soon": 2, "urgent": 3}.get(
        getattr(observation, "urgency", "not_assessed"), 0
    )


def build_care_summary(
    dog: Any,
    observations: Sequence[Any],
    sightings: Sequence[Any],
) -> dict[str, Any]:
    """Build a shareable, non-diagnostic care summary without precise location data."""

    active = [item for item in observations if _observation_rank(item) >= 0]
    active.sort(key=lambda item: (_observation_rank(item), getattr(item, "observed_at", datetime.min)), reverse=True)
    top_urgency = getattr(active[0], "urgency", "not_assessed") if active else "not_assessed"
    policy = escalation_policy(top_urgency)

    records = [
        {
            "sign": getattr(item, "sign", "unknown"),
            "present": bool(getattr(item, "present", False)),
            "urgency": getattr(item, "urgency", "not_assessed"),
            "confidence": getattr(item, "confidence", None),
            "extent": getattr(item, "extent", "unknown"),
            "verification_status": getattr(item, "verification_status", "unconfirmed"),
            "observed_at": getattr(item, "observed_at", datetime.min).isoformat(),
        }
        for item in active[:10]
    ]

    latest_sighting = max(sightings, key=lambda item: getattr(item, "observed_at", datetime.min), default=None)
    location = None
    if latest_sighting is not None and getattr(latest_sighting, "location_label", None):
        location = {
            "label": latest_sighting.location_label,
            "precision": latest_sighting.location_precision,
        }

    display_name = getattr(dog, "display_name", None) or "Unnamed community dog"
    public_code = getattr(dog, "public_code", "unknown")
    location_line = f"Last reported area: {location['label']} ({location['precision']})" if location else "Last reported area: withheld"
    observation_lines = [
        f"- {str(record['sign']).replace('_', ' ')}: {record['urgency']} ({record['verification_status']})"
        for record in records
        if record["present"]
    ] or ["- No active visible health concern is recorded."]
    shareable_text = "\n".join(
        [
            f"Furever care summary — {display_name} ({public_code})",
            location_line,
            "Visible observations (not a diagnosis):",
            *observation_lines,
            "",
            f"Action: {policy.action}.",
            "Do not use this summary to self-prescribe treatment. Contact a veterinarian or local rescue team.",
        ]
    )

    return {
        "dog": {"id": str(dog.id), "public_code": public_code, "display_name": display_name},
        "urgency": policy.urgency,
        "escalation": asdict(policy),
        "observations": records,
        "last_reported_area": location,
        "shareable_text": shareable_text,
        "disclaimer": (
            "Furever records visible observations only. They are not a diagnosis or a treatment plan. "
            "A veterinarian or qualified rescue professional must assess the dog."
        ),
    }


__all__ = ["EscalationPolicy", "build_care_summary", "escalation_policy"]
