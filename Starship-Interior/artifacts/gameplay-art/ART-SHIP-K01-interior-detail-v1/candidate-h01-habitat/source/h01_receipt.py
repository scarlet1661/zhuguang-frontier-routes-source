"""receipt.json and SHA256SUMS.txt of the H01 package.  python -B h01_receipt.py
Stops when the scenes, the change list, the check and the picture records do not belong together."""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PKG = HERE.parent


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def main():
    base, model = digest(PKG / "K01-HAB-BASE.blend"), digest(PKG / "K01-HAB-H01.blend")
    changes, check, report = read(PKG / "changes-h01.json"), read(PKG / "check.json"), read(PKG / "base-report.json")
    cameras, defects = read(PKG / "cameras.json"), read(HERE / "known-defects.json")
    assert changes["baseSHA256"] == base == check["baseSHA256"] == report["sha256"], "base scene"
    assert changes["modelSHA256"] == model == check["modelSHA256"], "model scene"
    assert all(r["action"] == "add" and r["object"].startswith("H01 | ") for r in changes["changes"]), "adds only"
    assert check["triangleDelta"] == changes["triangleDelta"] == sum(r["triangles"] for r in changes["changes"]) <= 70000
    assert not check["crossings"] and not check["mountedPartsWithoutContact"] and not check["partsWithoutSupportChain"]
    assert not check["door"]["staticNewPartsHitByLeavesOrRiders"] and check["maxDeckRiseCm"] <= 0.5
    assert not check["base"]["objectsChangedAgainstBaseScene"] and not check["base"]["materialsChangedAgainstBaseScene"]
    assert len(check["base"]["sampledBoxes"]) >= 12
    before, after = read(PKG / "renders/before/frames.json"), read(PKG / "renders/after/frames.json")
    assert before["sourceSHA256"] == base and after["sourceSHA256"] == model, "pictures of other scenes"
    names = sorted(cameras["frames"])
    assert sorted(before["frames"]) == names == sorted(after["frames"]), "frames and cameras differ"
    for side, record in (("before", before), ("after", after)):
        for name, row in record["frames"].items():
            assert digest(PKG / "renders" / side / (name + ".png")) == row["sha256"], (side, name)
            assert row["eye"] == cameras["frames"][name]["eye"] and row["aim"] == cameras["frames"][name]["aim"], (side, name)
        assert all((PKG / "renders/compare" / (n + "-before-after.jpg")).is_file() for n in names), "comparison sheets"
    finish_names = changes["finishNames"]
    finish_use = {zone: {f"{k} {finish_names[k]}": v for k, v in sorted(row.items())} for zone, row in check["finishUse"].items()}
    cap = check["walkingCapsule"]
    receipt = dict(
        ticket="ZG-K01-HAB-H01-CEILING-DOOR-DECK", order="ZG-K01-HAB-H01-CEILING-DOOR-DECK.1", installed=False,
        clientVerified=False, baseSHA256=base, modelSHA256=model, base="K01-HAB-BASE.blend", model="K01-HAB-H01.blend",
        baseSource=dict(manifest=report["manifest"], manifestVersion=report["manifestVersion"], manifestSHA256=report["manifestSHA256"],
                        xRangeCm=report["xRange"], objects=report["objects"], triangles=report["triangles"],
                        generator="source/ship_base.py -- <out.blend> <x0> <x1> <report.json> (any hull section)"),
        frame="ship cm, +X nose, +Y starboard, Z up in every json; the .blend files store y = -ship Y",
        newParts=changes["parts"], triangleDelta=changes["triangleDelta"], triangleBudget=70000,
        trianglesByZone=check["trianglesByZone"], newFinishes=0, newTextures=0,
        finishUse=finish_use,
        finishUseNote="triangles per finish and zone; every finish is a manifest material already carried by habitat parts of the "
                      "base (counts in check.json finishHabitatBaseUsers). The ceiling liner is PanelPaint mat_0234, the wall-panel "
                      "paint, so no light finish had to be added.",
        doorIdentity=dict(
            what="inner pressure door of the boarding airlock (登船气闸内门), two sliding leaves",
            evidence=["import-manifest.json sourcePath Kestrel/BoardingPressureDoor/Node_1115 and /Node_1127 (15 parts), jambs BoardingJamb1 / BoardingJamb-1",
                      "label '01 / AIRLOCK' at Y 396..408 beyond the door, boarding cassette outside the hull there",
                      "runtime-bindings.json motion.doors {id n01114, halfWidth 0.9, panels [n01115, n01127]}",
                      "WayfarerMechanisms.cpp: leaf offset = +-(Half*.5 + open*(Half+.05))*100 cm; the boarding door opens only when boarding is ready"],
            openingCm=dict(x=[-89, 89], z=[0, 274], leafFaceY=327, jambFaceY=321),
            travelPerLeafCm=95.0, closedOffsetCm=45.0, openOffsetCm=140.0,
            leafBorneParts=sorted(r["object"] for r in changes["changes"] if r.get("movesWith")),
            leafBornePartsMoveWith={r["object"]: r["movesWith"] for r in changes["changes"] if r.get("movesWith")},
            frameMountedParts=sorted(r["object"] for r in changes["changes"] if r["zone"] == "door" and not r.get("movesWith"))),
        checks=dict(result="H01 CHECK PASSED (author-side geometry, logs/check.log)", crossings=0,
                    doorSweepHitsOnStaticNewParts=0, maxDeckRiseCm=check["maxDeckRiseCm"],
                    walkingCapsule=dict(radiusCm=cap["radiusCm"], halfHeightCm=cap["halfHeightCm"],
                                        minGapBeforeCm=cap["minGapBeforeCm"], minGapAfterCm=cap["minGapAfterCm"],
                                        minClearWidthBeforeCm=cap["minClearWidthBeforeCm"], minClearWidthAfterCm=cap["minClearWidthAfterCm"],
                                        minHeadroomZBefore=cap["minHeadroomZBefore"], minHeadroomZAfter=cap["minHeadroomZAfter"],
                                        largestLocalCeilingDropCm=cap["largestLocalCeilingDropCm"]),
                    baseBoxesCompared=check["base"]["objectsCompared"], baseBoxesSampledInCheck=len(check["base"]["sampledBoxes"]),
                    largestBaseBoxDifferenceCm=check["base"]["largestBoxDifferenceCm"],
                    lightSightRays=check["ceiling"]["lightSightRays"], lightSightRaysBlocked=check["ceiling"]["lightSightRaysBlockedByNewParts"]),
        dropped=changes["dropped"],
        renders=dict(before="renders/before (base only)", after="renders/after", sheets="renders/compare", frames=names,
                     renderer=after["renderer"], note="author CPU previews with author lamps; not client captures"),
        notRun=["client run", "cooked collision", "export to the client format", "any GPU work"],
        knownDefects=defects)
    (PKG / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    lines = []
    for path in sorted(PKG.rglob("*")):
        rel = path.relative_to(PKG).as_posix()
        if path.is_file() and rel != "SHA256SUMS.txt" and not rel.startswith("work/"):
            lines.append(f"{digest(path)}  {rel}")
    (PKG / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("RECEIPT", len(lines), "files", "tris", receipt["triangleDelta"], "parts", receipt["newParts"])


main()
