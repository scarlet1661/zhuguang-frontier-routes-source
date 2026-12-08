"""Compare the parked right-front landing shoe at the two established cameras."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Boarding843 import review as plate
from K01NoseCheek883.review import capture, digest

BASE = "K01RailFace892"
OUT = plate.EVIDENCE / HERE.name


def main(case=HERE, baseline=BASE, numbers=(892, 893)):
    out = plate.EVIDENCE / case.name
    before, after = capture(baseline), capture(case.name)
    plate.OUT = out / "review"
    mounted = Path(plate.read(out / "selected-assets.json")["directory"])
    recipe = plate.read(mounted / "recipe.json")["rows"]
    reopened = plate.read(mounted / "reopen.json")
    assert digest(mounted / "mounted/files.json") == plate.read(out / "playable.json")["bundleSha256"]
    exported = plate.read(case / "model/manifest.json")["parts"]
    for part in ("SM_K01_ForwardShell829", "part_02218"):
        assert recipe[part]["sha256"] == digest(case / "model" / (part + ".fbx"))
        assert reopened[part]["triangles"] == exported[part]["triangles"]
    audit = {}
    crop = (1058, 607, 1317, 768)
    for h in ["720", "1080"]:
        a, b = [plate.read(folder / h / "captures.json") for folder in [before, after]]
        session = plate.read(after / h / "phase-110.json")
        assert a["clientSha256"] == b["clientSha256"] and session["passed"] and session["actualPackagedClient"]
        assert not session["personalSaveAccessed"]
        assert plate.read(before / h / "inputs.json")["seedSHA256"] == plate.read(after / h / "inputs.json")["seedSHA256"]
        for view in ["haven-glass", "stern-whole"]:
            file = view + ".png"
            shots = [next(s for s in series["samples"] if s["file"] == file) for series in (a, b)]
            assert all(shots[0][field] == shots[1][field] for field in ["camera", "rotation", "exposure", "fov"])
            paths = [folder / h / file for folder in (before, after)]
            assert [digest(p) for p in paths] == [series["images"][file] for series in (a, b)]
            old, new = [np.asarray(plate.original(p), dtype=int) for p in paths]
            delta = np.max(np.abs(new - old), axis=2) > 12
            result = {"over12RGB": int(delta.sum()), "before": str(paths[0]), "after": str(paths[1])}
            if view == "haven-glass":
                x0, y0, x1, y1 = [round(value * int(h) / 1080) for value in crop]
                result["footCropOver12RGB"] = int(delta[y0:y1, x0:x1].sum())
                assert result["footCropOver12RGB"] > 0
            audit[h + "/" + view] = result
    originals = [plate.original(folder / "1080/haven-glass.png") for folder in (before, after)]
    plate.board("reference-and-foot.jpg", [
        ("选定原图 · 设计参考", plate.original(plate.REFERENCE).crop((930, 531, 1156, 671))),
        (f"MAIN{numbers[0]} · 改前实拍", originals[0].crop(crop)),
        (f"MAIN{numbers[1]} · 改后实拍", originals[1].crop(crop)),
    ], (378, 236), 3)
    views = []
    for view, title, rect in [("haven-glass", "登船侧", (342, 328, 1609, 784)),
                              ("stern-whole", "尾斜", (309, 319, 1357, 885))]:
        pair = [(title + " · " + state, plate.original(folder / ("1080/" + view + ".png")).crop(rect))
                for state, folder in [("改前", before), ("改后", after)]]
        views.extend(pair)
    plate.board("angles.jpg", views, (729, 311), 2)
    plate.board("grey.jpg", [
        (label, plate.original(plate.OUT / ("clay-" + view + ".png")))
        for view, label in [("deployed", "落地 · 船侧装配"), ("heel", "落地 · 斜看罩口"),
                            ("down", "隐去船壳 · 落地"), ("folded", "隐去船壳 · 接近收尽")]
    ], (537, 308), 2)
    (plate.OUT / "photo-check.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print({key: row.get("footCropOver12RGB", row["over12RGB"]) for key, row in audit.items()})


if __name__ == "__main__":
    main()
