"""Create a cross-camera Part 4 manifest from the public Sibetan dataset."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

CAMERA = re.compile(r"(?:^|_)C([0-9]+)(?:_|-)", re.IGNORECASE)


def build(root: Path, project_root: Path, output: Path, *, identities: int, new_dogs: int) -> None:
    folders = {path.name: path for path in root.iterdir() if path.is_dir()}
    labels = json.loads((root / "gt_sibetan.json").read_text(encoding="utf-8"))
    eligible = []
    for dog_id, folder_ids in sorted(labels.items(), key=lambda item: int(item[0])):
        by_camera: dict[str, list[Path]] = {}
        for folder_id in folder_ids:
            folder = folders.get(str(folder_id))
            if folder is None:
                continue
            for image in sorted(folder.glob("*.jpg")):
                match = CAMERA.search(image.name)
                if match:
                    by_camera.setdefault(f"sibetan-camera-C{match.group(1)}", []).append(image)
        if len(by_camera) >= 2:
            eligible.append((dog_id, by_camera))
    if len(eligible) < identities + new_dogs:
        raise ValueError("Sibetan does not contain enough identities with two camera sources")

    def row(image: Path, dog_id: str | None, split: str, source: str) -> dict[str, object]:
        return {
            "image": image.relative_to(project_root).as_posix(),
            "dog_id": dog_id,
            "capture_source": source,
            "split": split,
        }

    rows: list[dict[str, object]] = []
    for dog_id, by_camera in eligible[:identities]:
        cameras = sorted(by_camera)
        rows.append(row(by_camera[cameras[0]][0], f"sibetan-{dog_id}", "reference", cameras[0]))
        for camera in cameras[1:]:
            rows.append(row(by_camera[camera][0], f"sibetan-{dog_id}", "query", camera))
    for _dog_id, by_camera in eligible[identities : identities + new_dogs]:
        camera = sorted(by_camera)[0]
        rows.append(row(by_camera[camera][0], None, "query", camera))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(json.dumps(item) for item in rows) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} rows for {identities} known and {new_dogs} new identities")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("project_root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--identities", type=int, default=5)
    parser.add_argument("--new-dogs", type=int, default=1)
    args = parser.parse_args()
    build(args.root, args.project_root, args.output, identities=args.identities, new_dogs=args.new_dogs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
