"""A local annotation tool for Part 4's ground truth.

Part 4's completion criteria are accuracy figures - 85% on view, on posture, on the colour
vocabulary - and an accuracy figure needs a set of correct answers to compare against. This
script builds that set.

It is a *correction* tool rather than a labelling tool: it runs the pipeline first and
pre-fills every field with what the code predicted, so the human accepts or fixes rather
than typing from scratch. That is much faster, and it is also the only arrangement that
keeps the exercise honest - the labels must come from a person looking at the photograph,
not from the code grading its own homework.

    backend\\.venv\\Scripts\\python.exe backend\\scripts\\annotate_part4.py

Then open http://127.0.0.1:8009 and work through the images. Progress is saved to
``fixtures/part4/annotations.json`` after every image, so it is safe to stop and resume.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

FIXTURE_ROOT = ROOT.parent / "fixtures"
IMAGE_DIRS = [
    FIXTURE_ROOT / "real" / "coco" / "images",
    FIXTURE_ROOT / "part4" / "images",
]
OUTPUT = FIXTURE_ROOT / "part4" / "annotations.json"

#: Part 3's COCO manifest (`fetch_detection_fixtures.py`). That fixture set was built to test
#: the *detector's* precision/recall and deliberately includes non-dog distractors (a cat, a
#: bear, a house, a person) and multi-dog scenes. An annotator here has no way to know which
#: of several dogs the pipeline's single subject box refers to, and there is nothing to
#: describe at all in a photo of a house - so both are excluded rather than served and wasted.
COCO_LABELS = FIXTURE_ROOT / "real" / "labels.json"


def _unambiguous_subjects() -> dict[str, bool]:
    if not COCO_LABELS.exists():
        return {}
    manifest = json.loads(COCO_LABELS.read_text(encoding="utf-8")).get("images", {})
    return {
        name: bool(entry.get("expect_dog")) and entry.get("dog_count") == 1
        for name, entry in manifest.items()
    }

from app.schemas.evidence import (  # noqa: E402
    CoatLength,
    CoatPattern,
    EarShape,
    Posture,
    TailCarriage,
    ViewAngle,
)

#: The vocabulary the annotator picks from. Deliberately the same enums the pipeline emits,
#: so a label can never be a term the code has no way to produce.
FIELDS: dict[str, list[str]] = {
    "view": [m.value for m in ViewAngle],
    "posture": [m.value for m in Posture],
    "coat_length": [m.value for m in CoatLength],
    "coat_pattern": [m.value for m in CoatPattern],
    "ear_shape": [m.value for m in EarShape],
    "tail_carriage": [m.value for m in TailCarriage],
}

#: Colours are multi-select: real dogs are more than one colour, and the accuracy criterion
#: is about the *dominant* colour being present, not about an exact set match.
COLOUR_TERMS = [
    "black", "white", "cream", "fawn", "red", "gold", "tan",
    "chocolate", "liver", "grey", "blue", "silver", "sable", "brindle_base",
]


def _images() -> list[Path]:
    unambiguous = _unambiguous_subjects()
    found: list[Path] = []
    for directory in IMAGE_DIRS:
        if directory.is_dir():
            found.extend(
                p
                for p in sorted(directory.glob("*"))
                if p.suffix.lower() in {".jpg", ".jpeg", ".png"}
                and unambiguous.get(p.name, True)
            )
    return found


def _predict(path: Path) -> dict[str, Any]:
    """Run the real pipeline over one image to pre-fill the form.

    Failures are swallowed into an empty prediction: the point is to save the annotator
    typing, and an image the pipeline cannot handle is exactly one worth labelling by hand.
    """
    from PIL import Image

    from app.config import get_settings
    from app.cv import coat, colour, contour_features, pattern, view_posture
    from app.cv.detector import Detector
    from app.cv.masks import postprocess
    from app.cv.pose import PoseEstimator
    from app.cv.segmenter import Segmenter

    settings = get_settings()
    try:
        with Image.open(path) as handle:
            image = handle.convert("RGB")

        detections = [d for d in _detector(Detector).detect(image) if d.label == "dog"]
        if not detections:
            return {}
        box = max(detections, key=lambda d: d.score).box

        raw_mask, _ = _segmenter(Segmenter).segment(image, box)
        mask_result = postprocess(raw_mask, box)
        pose = _pose(PoseEstimator).estimate(image, box)

        floor = settings.pose_keypoint_confidence_floor
        decision = view_posture.classify(pose, floor, settings.pose_min_confident_keypoints)
        colours = colour.extract(image, mask_result.mask, clusters=settings.colour_clusters)
        coat_result = coat.analyse(image, mask_result.mask)
        contours = contour_features.analyse(mask_result.mask, pose, decision.view, floor)

        return {
            "view": decision.view.value,
            "posture": decision.posture.value,
            "coat_length": coat_result.length.value,
            "coat_pattern": pattern.classify(colours, mask_result.mask).value,
            "ear_shape": contours.ear_shape.value,
            "tail_carriage": contours.tail_carriage.value,
            "colours": [r.name for r in colours.regions if r.name != "unknown"],
        }
    except Exception as error:  # noqa: BLE001 - a prediction is a convenience, not a result
        print(f"  prediction failed for {path.name}: {error}")
        return {}


_CACHE: dict[str, Any] = {}


def _detector(factory: Any) -> Any:
    if "detector" not in _CACHE:
        _CACHE["detector"] = factory().load()
    return _CACHE["detector"]


def _segmenter(factory: Any) -> Any:
    if "segmenter" not in _CACHE:
        _CACHE["segmenter"] = factory().load()
    return _CACHE["segmenter"]


def _pose(factory: Any) -> Any:
    if "pose" not in _CACHE:
        _CACHE["pose"] = factory().load()
    return _CACHE["pose"]


PAGE = """<!doctype html>
<meta charset="utf-8"><title>Part 4 annotation</title>
<style>
 body{font:15px system-ui,sans-serif;margin:0;background:#faf9f7;color:#1a1a1a}
 header{padding:12px 20px;background:#fff;border-bottom:1px solid #e5e2dd;position:sticky;top:0}
 main{display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:24px;padding:20px;align-items:start}
 img{max-width:100%;border-radius:8px;border:1px solid #e5e2dd}
 fieldset{border:1px solid #e5e2dd;border-radius:8px;margin:0 0 12px;padding:10px 12px;background:#fff}
 legend{font-weight:600;font-size:13px;padding:0 4px}
 label{display:inline-block;margin:2px 8px 2px 0;font-size:13px}
 button{font:inherit;padding:8px 16px;border-radius:6px;border:1px solid #c9c4bc;background:#fff;cursor:pointer}
 button.primary{background:#1a1a1a;color:#fff;border-color:#1a1a1a}
 .row{display:flex;gap:8px;margin-top:12px}
 .muted{color:#6b6b6b;font-size:13px}
</style>
<header>
  <strong>Part 4 ground truth</strong>
  <span class="muted" id="progress"></span>
</header>
<main>
  <div><img id="photo" alt="the dog being annotated"></div>
  <div>
    <p class="muted">Fields are pre-filled with what the pipeline predicted. Correct what is
    wrong, then save. Leave anything genuinely ambiguous as <em>unknown</em>.</p>
    <div id="form"></div>
    <div class="row">
      <button class="primary" onclick="save()">Save and next</button>
      <button onclick="skip()">Skip</button>
    </div>
  </div>
</main>
<script>
let state = null;
async function load(){
  const r = await fetch('/api/next'); state = await r.json();
  if(state.done){ document.body.innerHTML = '<header><strong>All images annotated.</strong></header>'; return; }
  document.getElementById('photo').src = '/api/image/' + encodeURIComponent(state.name);
  document.getElementById('progress').textContent =
    ` - ${state.index + 1} of ${state.total} (${state.name})`;
  const f = document.getElementById('form');
  f.innerHTML = '';
  for(const [field, options] of Object.entries(state.fields)){
    const value = (state.prefill||{})[field] || 'unknown';
    f.innerHTML += `<fieldset><legend>${field.replace(/_/g,' ')}</legend>` +
      options.map(o=>`<label><input type="radio" name="${field}" value="${o}"
        ${o===value?'checked':''}> ${o}</label>`).join('') + `</fieldset>`;
  }
  const chosen = new Set((state.prefill||{}).colours || []);
  f.innerHTML += `<fieldset><legend>colours present</legend>` +
    state.colours.map(c=>`<label><input type="checkbox" name="colour" value="${c}"
      ${chosen.has(c)?'checked':''}> ${c}</label>`).join('') + `</fieldset>`;
}
function collect(){
  const out = {};
  for(const field of Object.keys(state.fields)){
    const el = document.querySelector(`input[name="${field}"]:checked`);
    out[field] = el ? el.value : 'unknown';
  }
  out.colours = [...document.querySelectorAll('input[name="colour"]:checked')].map(e=>e.value);
  return out;
}
async function save(){
  await fetch('/api/save', {method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({name: state.name, labels: collect()})});
  load();
}
async function skip(){
  await fetch('/api/skip', {method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({name: state.name})});
  load();
}
load();
</script>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8009)
    parser.add_argument("--no-predict", action="store_true", help="skip pipeline pre-fill")
    args = parser.parse_args()

    images = _images()
    if not images:
        print("no images found. Looked in:", file=sys.stderr)
        for directory in IMAGE_DIRS:
            print(f"  {directory}", file=sys.stderr)
        print("\nRun backend/scripts/fetch_detection_fixtures.py, or drop photos into", file=sys.stderr)
        print(f"  {FIXTURE_ROOT / 'part4' / 'images'}", file=sys.stderr)
        return 1

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    saved: dict[str, Any] = {}
    if OUTPUT.exists():
        saved = json.loads(OUTPUT.read_text(encoding="utf-8"))
    skipped: set[str] = set()

    import uvicorn
    from fastapi import FastAPI
    from fastapi.responses import FileResponse, HTMLResponse

    app = FastAPI()
    by_name = {p.name: p for p in images}

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return PAGE

    @app.get("/api/next")
    def next_image() -> dict[str, Any]:
        remaining = [p for p in images if p.name not in saved and p.name not in skipped]
        if not remaining:
            return {"done": True}
        path = remaining[0]
        prefill = {} if args.no_predict else _predict(path)
        return {
            "done": False,
            "name": path.name,
            "index": len(saved) + len(skipped),
            "total": len(images),
            "fields": FIELDS,
            "colours": COLOUR_TERMS,
            "prefill": prefill,
        }

    @app.get("/api/image/{name}")
    def image(name: str) -> FileResponse:
        return FileResponse(by_name[name])

    @app.post("/api/save")
    def save(payload: dict[str, Any]) -> dict[str, str]:
        saved[payload["name"]] = payload["labels"]
        OUTPUT.write_text(json.dumps(saved, indent=2, sort_keys=True), encoding="utf-8")
        return {"status": "ok"}

    @app.post("/api/skip")
    def skip(payload: dict[str, Any]) -> dict[str, str]:
        skipped.add(payload["name"])
        return {"status": "ok"}

    print(f"{len(images)} images, {len(saved)} already annotated")
    print(f"open http://127.0.0.1:{args.port}  -  saving to {OUTPUT}")
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
