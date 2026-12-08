"""Make matched review plates from the isolated K-01 upper-locker captures."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from service_wall_review import card, digest


STUDY = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01BeddingStudy"
OUT = STUDY / "galley-upper-locker-a"
BEFORE = STUDY / "living-service-wall-b/a1-flush-panels/shipping/galley/720"


def frame(directory, name):
    meta = json.loads((directory / "captures.json").read_bytes())
    path = directory / name
    assert meta["testOnly"] and digest(path) == meta["images"][name]
    sample = next(s for s in meta["samples"] if s["file"] == name)
    camera = {k: sample[k] for k in ("cameraLocal", "targetLocal", "rotation", "fov") if k in sample}
    assert {"cameraLocal", "rotation", "fov"} <= camera.keys()
    with Image.open(path) as src:
        assert src.size == (1280, 720)
        im = src.convert("RGB")
    return im, {"file": path.relative_to(STUDY).as_posix(), "sha256": meta["images"][name],
                "binary": meta["clientSha256"], "camera": camera}


def face_pixels(image):
    rgb = np.asarray(image, dtype=np.int16)
    left = rgb[105:131, 454:554]
    right = rgb[78:137, 722:843]
    red, green, blue = right.transpose(2, 0, 1)
    return {"oldPlaqueDark": int((left.max(2) < 70).sum()),
            "oldDisplayTeal": int(((green-red > 18) & (blue-red > 15)).sum()),
            "workLightBright": int((rgb[223:240, 450:825].min(2) > 200).sum())}


def main():
    review = OUT / "review"
    review.mkdir(exist_ok=True)
    sheet = Image.new("RGB", (1416, 745), "#202426")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 22)
    for name, caption, xy, size in (
        ("front", "正面  ·  双门与外框的齐平关系", (16, 12), (685, 329)),
        ("underside-oblique", "右下斜视  ·  柜壳转角与柜底灯槽", (715, 12), (685, 329)),
        ("left-finger-pull", "左侧指窝近景  ·  内侧可扣住的回边", (16, 379), (685, 329)),
    ):
        draw.text(xy, caption, fill="#e2e4e2", font=font)
        with Image.open(OUT / "clay" / (name + ".png")) as source:
            sheet.paste(source.convert("RGB").resize(size, Image.Resampling.LANCZOS), (xy[0], xy[1] + 32))
    with Image.open(OUT / "clay/front.png") as front:
        crop = front.crop((557, 85, 846, 225)).resize((685, 329), Image.Resampling.LANCZOS)
        draw.text((715, 379), "正面局部  ·  中缝与上口折边", fill="#e2e4e2", font=font)
        sheet.paste(crop, (715, 411))
    sheet.save(review / "model-views.jpg", quality=94, subsampling=0)
    evidence = {}
    for key, label, before, name in (
        ("galley", "厨房通道", BEFORE, "galley.png"),
        ("oblique", "门面与抓手近景", OUT / "shipping/oblique/before/720", "upper-locker.png"),
    ):
        a, original = frame(before, name)
        b, candidate = frame(OUT / "shipping" / key / "after/720", name)
        assert original["camera"] == candidate["camera"] and original["binary"] == candidate["binary"]
        assert original["sha256"] != candidate["sha256"]
        card([a, b], [f"改前　｜　{label}", f"A 齐平折板　｜　{label}"],
             1280, 9).save(review / f"{key}-before-after.jpg", quality=95, subsampling=0)
        evidence[key] = {"before": original, "after": candidate}
        if key == "galley":
            evidence[key]["sameRegionPixels"] = {"before": face_pixels(a), "after": face_pixels(b)}
    (review / "matched-frames.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n",
                                                encoding="utf8")


if __name__ == "__main__":
    main()
