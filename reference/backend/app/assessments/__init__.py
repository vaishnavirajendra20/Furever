"""Registers the assessment table on Base.metadata."""

from app.assessments import models  # noqa: F401

__all__ = ["models"]
