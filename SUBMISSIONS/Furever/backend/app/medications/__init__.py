"""Dog medications (master prompt Part 2, Task 2.4)."""

from app.medications import models  # noqa: F401  (registers the medication table on Base.metadata)

__all__ = ["models"]
