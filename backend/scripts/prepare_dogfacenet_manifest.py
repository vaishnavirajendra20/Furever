"""Create a reproducible provisional Part 4 manifest from DogFaceNet.

DogFaceNet supplies identity folders and multiple images per identity, but no photographer
metadata. The generated manifest therefore records ``photographer=dogfacenet-public-source``
and is intended only for single-source provisional metrics.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def build(root: Path, output: Path, *, identities: int, new_dogs: int) -> None:
    folders = sorted(
        path for path in root.iterdir() if path.is_dir() and len(list(path.glob("*.jpg"))) >= 2
    )
    if len(folders) < identities + new_dogs:
        raise ValueError("DogFaceNet does not contain enough identities with two images")
    rows: list[dict[str, object]] = []
    for folder in folders[:identities]:
        images = sorted(folder.glob("*.jpg"))
        rows.append(
            {
                "image": str(images[0].relative_to(root.parent.parent)).replace("\\", "/"),
                "dog_id": folder.name,
                "photographer": "dogfacenet-public-source",
                "split": "reference",
            }
        )
        rows.append(
            {
                "image": str(images[1].relative_to(root.parent.parent)).replace("\\", "/"),
                "dog_id": folder.name,
                "photographer": "dogfacenet-public-source",
                "split": "query",
            }
        )
    for folder in folders[identities : identities + new_dogs]:
        image = sorted(folder.glob("*.jpg"))[0]
        rows.append(
            {
                "image": str(image.relative_to(root.parent.parent)).replace("\\", "/"),
                "dog_id": None,
                "photographer": "dogfacenet-public-source",
                "split": "query",
            }
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} rows for {identities} known and {new_dogs} new identities")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--identities", type=int, default=100)
    parser.add_argument("--new-dogs", type=int, default=20)
    args = parser.parse_args()
    build(args.root, args.output, identities=args.identities, new_dogs=args.new_dogs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
