"""Document scanning (master prompt Part 3, Task 3.2).

Photograph or upload veterinary documents, run OCR locally, and preserve the original
document image alongside the extracted text so Task 3.3 can turn it into structured records
for owner review.
"""

from app.scans import models  # noqa: F401  (registers the scan tables on Base.metadata)

__all__ = ["models"]
