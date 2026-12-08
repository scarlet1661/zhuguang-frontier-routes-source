"""Compare the A-panel ordinary-client captures against the same two B4/r1 views."""
import json
from pathlib import Path

from PIL import Image, ImageChops

from service_wall_review import card, digest


WALL = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01BeddingStudy/living-service-wall-b"
BEFORE = WALL / "b4-continuous-liner/r1-clock-fit/shipping"
CANDIDATE = WALL / "a1-flush-panels"
VIEWS = (
    ("galley", "galley.png", "厨房通道"),
    ("oblique", "bend-oblique.png", "弧段斜侧"),
)


def read_frame(root, view, name):
    directory = root / view / "720"
    meta = json.loads((directory / "captures.json").read_bytes())
    path = directory / name
    sha = digest(path)
    assert meta["testOnly"] and meta["images"][name] == sha
    sample = next(s for s in meta["samples"] if s["file"] == name)
    camera = {k: sample[k] for k in ("cameraLocal", "rotation", "targetLocal", "fov") if k in sample}
    assert {"cameraLocal", "rotation", "fov"} <= camera.keys()
    with Image.open(path) as source:
        assert source.size == (1280, 720)
        frame = source.convert("RGB")
    return frame, {"file": str(path.relative_to(WALL)), "sha256": sha,
                   "client": meta["clientSha256"], "camera": camera}


def main():
    review = CANDIDATE / "review"
    review.mkdir(exist_ok=True)
    result = {}
    for view, name, label in VIEWS:
        old, baseline = read_frame(BEFORE, view, name)
        new, current = read_frame(CANDIDATE / "shipping", view, name)
        assert baseline["client"] == current["client"] and baseline["camera"] == current["camera"]
        diff = ImageChops.difference(old, new)
        assert diff.getbbox(), f"{view} is identical to the baseline"
        card([old, new], [f"改前 B4　｜　{label}", f"齐平分板 A　｜　{label}"],
             1280, 9).save(review / f"{view}-before-after.jpg", quality=95, subsampling=0)
        result[view] = {"before": baseline, "after": current}
    (review / "matched-frames.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                                                encoding="utf-8")


if __name__ == "__main__":
    main()
