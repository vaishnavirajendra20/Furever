"""COCO label vocabulary, and what each label means to this application.

RT-DETR is a general COCO detector. It knows 80 things, four of which matter to us: is
there an animal, is that animal a dog, is there a person confusing the frame, and is the
"dog" actually a soft toy.

The lists below are keyed by *label text*, not class index. Different COCO checkpoints
number and spell their classes differently (``motorbike`` vs ``motorcycle``), and the
model carries its own ``id2label`` map - so reading the text the model itself emits is
the only stable option.
"""

from __future__ import annotations

DOG = "dog"
PERSON = "person"

#: Every COCO class that is a live animal. Presence of any of these answers Stage B.
ANIMAL_LABELS: frozenset[str] = frozenset(
    {
        "bird",
        "cat",
        "dog",
        "horse",
        "sheep",
        "cow",
        "elephant",
        "bear",
        "zebra",
        "giraffe",
    }
)

#: COCO has a ``teddy bear`` class, which is the closest thing to a plush-toy detector we
#: get for free. A plush dog frequently fires both ``dog`` and ``teddy bear``; when it
#: does, we warn rather than reject - a real dog next to a teddy bear is an ordinary photo.
PLUSH_LABEL = "teddy bear"

#: What to call each animal in a message to the user. Only animals we might have to
#: report instead of a dog need an entry.
_ARTICLED: dict[str, str] = {
    "bird": "a bird",
    "cat": "a cat",
    "horse": "a horse",
    "sheep": "a sheep",
    "cow": "a cow",
    "elephant": "an elephant",
    "bear": "a bear",
    "zebra": "a zebra",
    "giraffe": "a giraffe",
    "dog": "a dog",
    PLUSH_LABEL: "a soft toy",
}


def describe(label: str) -> str:
    """Turn a COCO label into a phrase that reads naturally mid-sentence."""
    return _ARTICLED.get(label, f"a {label}")


def is_animal(label: str) -> bool:
    return label in ANIMAL_LABELS


__all__ = ["ANIMAL_LABELS", "DOG", "PERSON", "PLUSH_LABEL", "describe", "is_animal"]
