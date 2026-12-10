"""Closeout receipt.json and SHA256SUMS.txt of the H01 package, written from what is actually on disk.

python -B h01_closeout_receipt.py

The first session stopped while rendering: 7 "before" pictures, no "after" pictures, no receipt, no checksums.
The closeout rebuilt nothing. It leaves every earlier file as it was, adds the missing CPU frames
(renders/before-closeout, renders/after), fresh marks on the saved model (renders/marks-closeout.json), the
comparison sheets, this receipt and the checksums. h01_receipt.py (the first session's receipt script) is kept
unchanged; it expects all 16 "before" frames in renders/before and is not used.
Stops when the scenes, the change list, the check and the picture records do not belong together.
Reads the H02 package (client-state.json) without writing there.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PKG = HERE.parent
TICKET = "ZG-K01-HAB-H01-CEILING-DOOR-DECK"
H02 = PKG.parent / "candidate-h02-habitat-full"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def overlaps(rows):
    """H01 parts whose box reaches into a box of the client state that the H02 order worked out later."""
    state = read(H02 / "client-state.json")
    boxes = [(f"{k} {v.get('name', '')} ({v['state']})", v["keepOutMin"], v["keepOutMax"]) for k, v in state["parts"].items()
             if v.get("keepOutMin")]
    boxes += [(f"zone: {z['name']}", z["lo"], z["hi"]) for z in state["zones"]]
    out = {}
    for r in rows:
        for name, lo, hi in boxes:
            if all(r["boundsMin"][i] < hi[i] - 0.01 and r["boundsMax"][i] > lo[i] + 0.01 for i in range(3)):
                out.setdefault(r["object"], []).append(name)
    return out, len(boxes)


def main():
    base, model = digest(PKG / "K01-HAB-BASE.blend"), digest(PKG / "K01-HAB-H01.blend")
    changes, check, report = read(PKG / "changes-h01.json"), read(PKG / "check.json"), read(PKG / "base-report.json")
    cameras, defects, later = read(PKG / "cameras.json"), read(HERE / "known-defects.json"), read(HERE / "closeout-defects.json")
    rows = changes["changes"]
    assert changes["ticket"] == TICKET == check["ticket"], "ticket"
    assert changes["baseSHA256"] == base == check["baseSHA256"] == report["sha256"], "base scene"
    assert changes["modelSHA256"] == model == check["modelSHA256"], "model scene"
    assert all(r["action"] == "add" and r["object"].startswith("H01 | ") for r in rows), "adds only"
    assert check["triangleDelta"] == changes["triangleDelta"] == sum(r["triangles"] for r in rows) <= 70000
    assert not check["crossings"] and not check["mountedPartsWithoutContact"] and not check["partsWithoutSupportChain"]
    assert not check["door"]["staticNewPartsHitByLeavesOrRiders"] and check["maxDeckRiseCm"] <= 0.5
    assert not check["base"]["objectsChangedAgainstBaseScene"] and not check["base"]["materialsChangedAgainstBaseScene"]
    assert "H01 CHECK PASSED" in (PKG / "logs/check.log").read_text(encoding="utf8", errors="replace"), "check log"

    names = sorted(cameras["frames"])
    first, added, after = (read(PKG / "renders" / d / "frames.json") for d in ("before", "before-closeout", "after"))
    assert first["sourceSHA256"] == base == added["sourceSHA256"] and after["sourceSHA256"] == model, "pictures of other scenes"
    before_of, stale = {}, []
    for folder, record in (("before", first), ("before-closeout", added)):
        for name, row in record["frames"].items():
            assert digest(PKG / "renders" / folder / (name + ".png")) == row["sha256"], (folder, name)
            cam = cameras["frames"].get(name)
            if cam is None or row["eye"] != cam["eye"] or row["aim"] != cam["aim"] or row["fov"] != cam["fov"]:
                stale.append(dict(file=f"renders/{folder}/{name}.png", eye=row["eye"], aim=row["aim"], fov=row["fov"], sha256=row["sha256"]))
                continue
            assert name not in before_of, ("two before frames", name)
            before_of[name] = f"renders/{folder}/{name}.png"
    assert sorted(before_of) == names == sorted(after["frames"]), "frames and cameras differ"
    for name, row in after["frames"].items():
        cam = cameras["frames"][name]
        assert digest(PKG / "renders/after" / (name + ".png")) == row["sha256"], ("after", name)
        assert row["eye"] == cam["eye"] and row["aim"] == cam["aim"] and row["fov"] == cam["fov"], ("after", name)
    assert first["renderer"] == added["renderer"] == after["renderer"], "render settings differ between the sets"
    assert all((PKG / "renders/compare" / (n + "-before-after.jpg")).is_file() for n in names), "comparison sheets"
    marks_old, marks_new = read(PKG / "renders/marks.json"), read(PKG / "renders/marks-closeout.json")
    marks_diff = {n: [len(marks_old["frames"].get(n, {}).get("marks", [])), len(marks_new["frames"][n]["marks"])] for n in names
                  if marks_old["frames"].get(n) != marks_new["frames"][n]}

    finish_names = changes["finishNames"]
    finish_use = {zone: {f"{k} {finish_names[k]}": v for k, v in sorted(row.items())} for zone, row in check["finishUse"].items()}
    totals = {}
    for row in check["finishUse"].values():
        for k, v in row.items():
            totals[f"{k} {finish_names[k]}"] = totals.get(f"{k} {finish_names[k]}", 0) + v
    cap = check["walkingCapsule"]
    hit, box_count = overlaps(rows)
    receipt = dict(
        ticket=TICKET, order=TICKET + ".1", closeoutOrder="ZG-K01-HAB-H01-CLOSEOUT.1", installed=False, clientVerified=False,
        installedNote="The closeout order says the main developer trial-installed H01 in a private client. This package's author took no "
                      "part in that, has seen no capture of it and verified nothing in a client; the receipt therefore keeps installed=false.",
        baseSHA256=base, modelSHA256=model, base="K01-HAB-BASE.blend", model="K01-HAB-H01.blend",
        modelsUntouchedByCloseout="both .blend files, changes-h01.json and check.json are the files of 2026-12-09 / 12-10 00:15; "
                                  "the closeout opened the scenes read-only to render and to place the marks",
        baseSource=dict(manifest=report["manifest"], manifestVersion=report["manifestVersion"], manifestSHA256=report["manifestSHA256"],
                        xRangeCm=report["xRange"], objects=report["objects"], triangles=report["triangles"],
                        generator="source/ship_base.py -- <out.blend> <x0> <x1> <report.json>"),
        frame="ship cm, +X nose, +Y starboard, Z up in every json; the .blend files store y = -ship Y",
        newParts=changes["parts"], partsByZone={z: sum(1 for r in rows if r["zone"] == z) for z in check["finishUse"]},
        triangleDelta=changes["triangleDelta"], triangleBudget=70000, trianglesByZone=check["trianglesByZone"],
        newFinishes=0, newTextures=0, finishUse=finish_use, finishUseTotals=totals,
        finishUseNote="triangles per finish and zone; every finish is a manifest material already carried by habitat parts of the "
                      "base (counts in check.json finishHabitatBaseUsers). The ceiling liner is PanelPaint mat_0234.",
        doorIdentity=dict(
            what="inner pressure door of the boarding airlock (登船气闸内门), two sliding leaves; not a locker door",
            evidence=["import-manifest.json sourcePath Kestrel/BoardingPressureDoor/Node_1115 and /Node_1127 (15 parts), jambs BoardingJamb1 / BoardingJamb-1",
                      "label '01 / AIRLOCK' at Y 396..408 beyond the door, boarding cassette outside the hull there",
                      "runtime-bindings.json motion.doors {id n01114, halfWidth 0.9, panels [n01115, n01127]}",
                      "WayfarerMechanisms.cpp: leaf offset = +-(Half*.5 + open*(Half+.05))*100 cm; the boarding door opens only when boarding is ready"],
            asRecordedInCheck=check["door"]["identity"], evidenceReadNotRerun="the evidence was read in the first session (2026-12-09); the closeout did not read the Unreal sources again",
            openingCm=dict(x=[-89, 89], z=[0, 274], leafFaceY=327, jambFaceY=321),
            travelPerLeafCm=check["door"]["travelPerLeafCm"], closedOffsetCm=check["door"]["closedOffsetCm"], openOffsetCm=check["door"]["openOffsetCm"],
            whichLeafIsWhich="inferred from the meeting strip on Node_1115 (aft leaf, closed X -90..0); not stated in the data",
            leafBornePartsMoveWith={r["object"]: r["movesWith"] for r in rows if r.get("movesWith")},
            frameMountedParts=sorted(r["object"] for r in rows if r["zone"] == "door" and not r.get("movesWith"))),
        checks=dict(result="H01 CHECK PASSED (author-side geometry of 2026-12-10 00:15, logs/check.log; not run again at closeout)", crossings=0,
                    doorSweepHitsOnStaticNewParts=0, maxDeckRiseCm=check["maxDeckRiseCm"],
                    walkingCapsule=dict(radiusCm=cap["radiusCm"], halfHeightCm=cap["halfHeightCm"],
                                        minGapBeforeCm=cap["minGapBeforeCm"], minGapAfterCm=cap["minGapAfterCm"],
                                        minClearWidthBeforeCm=cap["minClearWidthBeforeCm"], minClearWidthAfterCm=cap["minClearWidthAfterCm"],
                                        minHeadroomZBefore=cap["minHeadroomZBefore"], minHeadroomZAfter=cap["minHeadroomZAfter"],
                                        largestLocalCeilingDropCm=cap["largestLocalCeilingDropCm"]),
                    baseBoxesCompared=check["base"]["objectsCompared"], largestBaseBoxDifferenceCm=check["base"]["largestBoxDifferenceCm"],
                    lightSightRays=check["ceiling"]["lightSightRays"], lightSightRaysBlocked=check["ceiling"]["lightSightRaysBlockedByNewParts"]),
        dropped=changes["dropped"],
        againstLaterClientState=dict(
            source="candidate-h02-habitat-full/client-state.json (worked out for the H02 order after H01 was built; read only)",
            boxesTested=box_count, h01PartsReachingIntoThoseBoxes=len(hit), parts=hit,
            note="box against box, 0.01 cm tolerance. H01 was built on the import manifest alone and knew none of these boxes: parts the client "
                 "replaced by later installs, the star map drawn on the berth ceiling plate, furniture door swings. A part listed here may sink "
                 "into, hide or be hidden by what the client shows now."),
        renders=dict(
            beforeOriginal=dict(folder="renders/before", frames=sorted(n for n, p in before_of.items() if p.startswith("renders/before/")),
                                note="the pictures of the first session, files unchanged"),
            beforeAddedAtCloseout=dict(folder="renders/before-closeout", frames=sorted(added["frames"])),
            afterAddedAtCloseout=dict(folder="renders/after", frames=sorted(after["frames"])),
            before=before_of, sheets="renders/compare", marks="renders/marks-closeout.json",
            marksOriginal=dict(file="renders/marks.json", framesThatDifferFromCloseoutMarks_oldCount_newCount=marks_diff,
                               note="written one minute before the model was saved; kept, not used for the sheets"),
            notInCameraTable=stale, renderer=after["renderer"],
            note="author CPU previews with author lamps and manifest furniture; not client captures. No client capture is included or relied on."),
        notRun=["client run", "cooked collision", "export to the client format", "any GPU work", "h01_check.py at closeout (the check of 12-10 stands for the unchanged files)"],
        supersededBy="candidate-h02-habitat-full (ZG-K01-HAB-H02-FULL-DENSITY.1): the 78 parts were rebuilt there as instanced kit parts, with the "
                     "star map left open and the parts inside replaced furniture removed",
        knownDefects=defects + later)
    (PKG / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    lines = []
    for path in sorted(PKG.rglob("*")):
        rel = path.relative_to(PKG).as_posix()
        if path.is_file() and rel != "SHA256SUMS.txt":
            lines.append(f"{digest(path)}  {rel}")
    (PKG / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("RECEIPT", len(lines), "files", "tris", receipt["triangleDelta"], "parts", receipt["newParts"], "defects", len(receipt["knownDefects"]),
          "stale", [s["file"] for s in stale], "overlap parts", len(hit), "marks differ", marks_diff)
    for k, v in hit.items():
        print("  OVERLAP", k, "<-", "; ".join(v)[:200])


main()
