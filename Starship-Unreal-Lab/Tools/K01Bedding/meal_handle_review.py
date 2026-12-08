"""Build a matched Shipping photo detail board for the flush dining cabinet pull."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01BeddingStudy/galley-dining-b"
BEFORE = ROOT / "flush-cabinet/shipping"
AFTER = ROOT / "handle-b/shipping"
OUT = ROOT / "handle-b/review"
VIEWS = {
    "meal-closed.png": ((227, 425, 276, 462), (163, 425, 212, 462)),
    "joint.png": ((472, 462, 530, 515), (392, 462, 450, 515)),
}


def matched(folder, height, name):
    images_dir = folder / str(height)
    ledger = json.loads((images_dir / "captures.json").read_bytes())
    path = images_dir / name
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == ledger["images"][name]
    shot = next(row for row in ledger["samples"] if row["file"] == name)
    image = Image.open(path).convert("RGB")
    assert image.size == (height * 16 // 9, height)
    return image, shot, ledger["clientSha256"], digest


def measure(first, second, box):
    a = np.asarray(first.crop(box), dtype=np.int16)
    b = np.asarray(second.crop(box), dtype=np.int16)
    delta = np.max(np.abs(a-b), axis=2)
    return {"box": box, "pixels": int(delta.size), "changedOver8": int((delta > 8).sum()),
            "changedOver16": int((delta > 16).sum()), "maxChannelDifference": int(delta.max())}


def main(curve=False):
    before_root, after_root, out = BEFORE, AFTER, OUT
    labels = ("改前", "B　石墨灰嵌框")
    if curve:
        before_root = AFTER
        after_root = ROOT / "handle-curve/shipping"
        out = ROOT / "handle-curve/review"
        labels = ("前版 B", "连续弯曲内槽")
    out.mkdir(parents=True, exist_ok=True)
    board = Image.new("RGB", (860, 650), "#272b2b")
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 17)
    for x, label in zip((20, 442), labels):
        draw.text((x, 8), label, fill="#f2f2e9", font=font)
    draw.text((20, 49), "通道 · 720p 实拍，原像素裁切", fill="#dadad3", font=small)
    draw.text((20, 284), "门前斜视 · 1080p 实拍，下方局部等比放大 3 倍", fill="#dadad3", font=small)
    evidence = {}
    for height in (720, 1080):
        for name, (handle, control) in VIEWS.items():
            before, base, client, old_sha = matched(before_root, height, name)
            after, pose, same_client, new_sha = matched(after_root, height, name)
            assert client == same_client and pose == base
            scale = height / 720
            regions = [tuple(round(i*scale) for i in bounds) for bounds in (handle, control)]
            evidence[f"{height}/{name}"] = {"beforeSha256": old_sha, "afterSha256": new_sha,
                                              "pose": pose, "handle": measure(before, after, regions[0]),
                                              "unchangedDoorPatch": measure(before, after, regions[1])}
            if (height, name) == (720, "meal-closed.png"):
                for x, image in ((20, before), (442, after)):
                    board.paste(image.crop((32, 321, 428, 517)), (x, 80))
            if (height, name) == (1080, "joint.png"):
                for x, image in ((20, before), (442, after)):
                    close = image.crop((684, 686, 816, 786))
                    board.paste(close.resize((396, 300), Image.Resampling.NEAREST), (x, 321))
    board.save(out / "pull-before-after.png")
    (out / "matched-detail.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(out / "pull-before-after.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--curve", action="store_true")
    main(parser.parse_args().curve)
