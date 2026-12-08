"""Build comparison sheets from the original Shipping pixels and record photo ownership."""
from pathlib import Path
import hashlib
import json
from PIL import Image, ImageDraw, ImageFont

LAB = Path(__file__).resolve().parents[2]
BASE = LAB / "Automation/Evidence/K01GalleySinkStudy/fixed-a/fit-r2"
OUT = LAB / "Automation/Evidence/K01GalleySinkStudy/lower-cabinets/closed-detail"
FONT = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 22)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sheet(name, old, new, box):
    with Image.open(old) as a, Image.open(new) as b:
        assert a.size == b.size
        w, h = box[2] - box[0], box[3] - box[1]
        result = Image.new("RGB", (2 * w + 6, h + 36), (27, 29, 30))
        draw = ImageDraw.Draw(result)
        for x, label, im in ((0, "改前", a), (w + 6, "改后", b)):
            draw.text((x + 12, 2), label, font=FONT, fill=(238, 239, 240))
            result.paste(im.crop(box).convert("RGB"), (x, 36))
        result.save(OUT / name)


def camera_pair(old, new):
    before = read(old / "captures.json")
    after = read(new / "captures.json")
    assert before["clientSha256"] == after["clientSha256"]
    assert before["images"].keys() == after["images"].keys()
    fields = ("file", "cameraLocal", "rotation", "fov", "seated")
    assert [[s[k] for k in fields] for s in before["samples"]] == [[s[k] for k in fields] for s in after["samples"]]
    for folder, receipt in ((old, before), (new, after)):
        safety = read(folder / "client-safety.json")
        assert safety["exitCode"] == safety["windows"] == safety["endpoints"] == 0
        assert all(digest(folder / n) == sha for n, sha in receipt["images"].items())
    return {"before": str(old.relative_to(LAB)), "after": str(new.relative_to(LAB)),
            "client": before["clientSha256"], "cameras": [{k: s[k] for k in fields} for s in after["samples"]],
            "beforeImages": before["images"], "afterImages": after["images"]}


def main():
    native = read(OUT / "native-reopen.json")
    assert native == read(OUT / "native-import.json")
    sources = read(OUT / "geometry.json")["assets"]
    assert all(sum(native[k]["lods"][0]["counts"]) == v["triangles"] for k, v in sources.items())
    rows = {str(h): camera_pair(BASE / "shipping" / str(h), OUT / "shipping" / str(h)) for h in (720, 1080)}
    before = OUT / "detail-camera/before/1080"
    after = OUT / "detail-camera/after/1080"
    rows["detail1080"] = camera_pair(before, after)
    sink = read(BASE / "geometry.json")["assets"]
    for folder, counts in ((before, {k: sink[k]["triangles"] if k in sink else v["sourceTriangles"] for k,v in sources.items()}),
                           (after, {k: v["triangles"] for k,v in sources.items()})):
        for sample in read(folder / "captures.json")["samples"]:
            assert sample["lockerParts"] == counts
    sheet("aisle-pair.png", BASE / "shipping/720/galley.png", OUT / "shipping/720/galley.png", (300, 238, 970, 706))
    sheet("aisle-1080-pair.png", BASE / "shipping/1080/galley.png", OUT / "shipping/1080/galley.png", (450, 357, 1455, 1059))
    sheet("doors-pair.png", before / "doors-oblique.png", after / "doors-oblique.png", DOORS_BOX)
    sheet("drainboard-pair.png", before / "drainboard.png", after / "drainboard.png", DRAIN_BOX)
    record = {"testOnly": True, "desktopInstalled": False, "nativeReopenedAssets": len(native), "photos": rows,
              "oneToOneCrops": {"aisle-pair.png": [300, 238, 970, 706], "aisle-1080-pair.png": [450, 357, 1455, 1059],
                                 "doors-pair.png": DOORS_BOX, "drainboard-pair.png": DRAIN_BOX},
              "meshes": digest(OUT / "geometry.json"), "clay": digest(OUT / "clay-four-views.jpg")}
    (OUT / "photo-review.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")


DOORS_BOX = (240, 305, 1570, 1020)
DRAIN_BOX = (710, 330, 1675, 705)

if __name__ == "__main__":
    main()
