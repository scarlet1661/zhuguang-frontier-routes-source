"""Assemble the selected B wall from the reading column, the sheet liner and the book recess."""
from pathlib import Path
import hashlib
import json
import shutil

STUDY = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01BeddingStudy"
OUT = STUDY / "berth-reading-zone-b"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    dest = OUT / "fbx"
    dest.mkdir(exist_ok=True)
    assets, retired, sources = {}, set(), {}
    for group in ("left", "backing", "right"):
        path = OUT / group / "geometry.json"
        data = json.loads(path.read_bytes())
        sources[group] = digest(path)
        assert not assets.keys() & data["assets"].keys()
        corrections = OUT/group/"r2/geometry.json" if group=="left" else None
        corrected=json.loads(corrections.read_bytes())["assets"] if corrections and corrections.exists() else {}
        if corrected:
            assert corrected.keys() <= data["assets"].keys()
            sources[group+"-r2"]=digest(corrections)
        for key, old in data["assets"].items():
            row=corrected.get(key,old)
            name = Path(row["asset"]).name + ".fbx"
            src = (corrections.parent if key in corrected else path.parent) / "fbx" / name
            assert digest(src) == row["sha256"], name
            shutil.copyfile(src, dest / name)
            assets[key] = row
        retired.update(data.get("retiredIds", []))
    assert not retired.intersection(assets)
    assert {file.stem for file in dest.glob("*.fbx")} == {Path(row["asset"]).name for row in assets.values()}
    top = STUDY / "berth-header-fabric-continuous"
    result = dict(assets=assets, retiredIds=sorted(retired), sources=sources, testOnly=True,
                  desktopInstalled=False, addCollision=False, newLensCm=data["newLensCm"],
                  lensAxis=data["lensAxis"], ceilingTargetCm=data["ceilingTargetCm"],
                  baselineMountSha256=digest(top / "mounted/files.json"),
                  conceptSha256=digest(STUDY / "berth-wall-composition-options/B-head-column.png"))
    (OUT / "geometry.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
