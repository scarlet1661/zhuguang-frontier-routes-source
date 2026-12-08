"""Assemble four B-wall edits and pair their Shipping evidence against the selected room."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
STUDY = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01BeddingStudy"
BASE = STUDY / "berth-reading-zone-b"
OUT = STUDY / "berth-reading-zone-b-joints"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assemble():
    baseline = read(BASE / "geometry.json")["assets"]
    dest = OUT / "fbx"
    dest.mkdir(exist_ok=True)
    rows = {}
    for group in ("left/final", "right", "backing"):
        assets = read(OUT / group / "geometry.json")["assets"]
        for key, row in assets.items():
            name = Path(row["asset"]).name + ".fbx"
            src = OUT / group / "fbx" / name
            assert key not in rows and row["asset"] == baseline[key]["asset"] and sha(src) == row["sha256"]
            assert row["sha256"] != baseline[key]["sha256"]
            rows[key] = row
            shutil.copyfile(src, dest/name)
    assert rows.keys() == {"part_00153","part_00155","part_00156","part_01301"}
    record = dict(assets=rows, retiredIds=[], baselineMountSha256=sha(BASE/"mounted/files.json"),
                  addCollision=False, desktopInstalled=False, testOnly=True)
    (OUT/"geometry.json").write_text(json.dumps(record, indent=2), encoding="utf8")


def clay():
    import berth_reading_b_grey as renderer
    # The clay renderer takes an entire wall. Assemble the unchanged neighbours in a temporary
    # folder, keeping them out of both the FBX delivery and the Unreal cook.
    with tempfile.TemporaryDirectory(dir=OUT, prefix="clay-") as tmp:
        full = Path(tmp)
        (full / "fbx").mkdir()
        for path in (BASE / "fbx").glob("*.fbx"):
            delta = OUT / "fbx" / path.name
            shutil.copyfile(delta if delta.exists() else path, full / "fbx" / path.name)
        renderer.OUT = full
        renderer.main()
        shutil.copytree(full / "grey", OUT / "grey", dirs_exist_ok=True)


def review():
    from berth_postcard_review import read_view
    import berth_reading_b_review as sheet
    from PIL import Image
    sheet.REVIEW = OUT / "review"
    sheet.REVIEW.mkdir(exist_ok=True)
    checks = {}
    pictures = {}
    for key, subdir, name, height in (
        ("aisle-720", "720", "aisle.png", 720),
        ("aisle-1080", "1080", "aisle.png", 1080),
        ("column", "detail-framed/1080", "reading-column.png", 1080),
        ("niche", "detail-framed/1080", "book-niche.png", 1080),
    ):
        old, a = read_view(BASE / "shipping" / subdir, name, height)
        new, b = read_view(OUT / "shipping" / subdir, name, height)
        assert a["client"] == b["client"] and a["camera"] == b["camera"] and a["sha256"] != b["sha256"]
        checks[key] = [a,b]
        pictures[key] = old, new
    def pair(key, label, box, size):
        old, new = pictures[key]
        if box:
            old, new = old.crop(box), new.crop(box)
        sheet.board(key+".jpg", [("上版 B · "+label, old),("本次 · 同机位实拍", new)], size)
    pair("aisle-1080", "通道", None, (800,450))
    pair("column", "床头立板", (465,65,1715,1000), (650,486))
    pair("niche", "软靠背与书龛", (92,248,1592,920), (750,336))
    foot = (325, 482, 694, 735)
    old, new = pictures["aisle-1080"]
    sheet.board("bed-foot.jpg", [("上版 B · 枕侧折板下端",old.crop(foot)),
                                 ("本次 · 同一张通道实拍的局部",new.crop(foot))],
                (foot[2]-foot[0],foot[3]-foot[1]))
    sheet.board("clay.jpg", [("床头折板 · 斜视灰模",Image.open(OUT/"grey/column.png")),
                             ("书龛 · 斜视灰模",Image.open(OUT/"grey/niche.png"))], (704,384))
    (sheet.REVIEW / "matched.json").write_text(json.dumps(checks,indent=2), encoding="utf8")


if __name__ == "__main__":
    {"assemble": assemble, "clay": clay, "review": review}[sys.argv[-1]]()
