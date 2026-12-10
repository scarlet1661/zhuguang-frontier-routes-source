"""receipt.json and SHA256SUMS.txt of the H02 package.  python -B h02_receipt.py
Stops when the scenes, the change list, the check and the picture records do not belong together."""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PKG = HERE.parent
TICKET = "ZG-K01-HAB-H02-FULL-DENSITY"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def main():
    base, model = digest(PKG / "K01-HAB-BASE.blend"), digest(PKG / "K01-HAB-H02.blend")
    changes, check, report = read(PKG / "changes.json"), read(PKG / "check.json"), read(PKG / "base-report.json")
    cameras, defects, walk = read(PKG / "cameras.json"), read(HERE / "known-defects.json"), read(HERE / "self-walkthrough.json")
    state = read(PKG / "client-state.json")
    rows = changes["changes"]
    assert changes["baseSHA256"] == base == check["baseSHA256"] == report["sha256"], "base scene"
    assert changes["modelSHA256"] == model == check["modelSHA256"], "model scene"
    assert all(r["action"] == "add" and r["object"].startswith("H02 | ") for r in rows), "adds only"
    assert all(r["support"] and r["fixing"] for r in rows), "every part names its support and fixing"
    assert check["triangleDelta"] == changes["triangleDelta"] == sum(r["triangles"] for r in rows)
    assert check["uniqueMeshes"] == changes["uniqueMeshes"] and not check["failed"]
    assert not check["crossings"] and not check["partsWithoutSupportContact"] and not check["partsWithoutSupportChain"]
    assert not check["keepOut"]["newPartsReachingIntoKeepOutBoxes"] and not check["keepOut"]["newPartsNamingAReplacedPartAsSupport"]
    assert not check["door"]["staticNewPartsHitByLeavesOrRiders"] and check["deckPartRise"]["maxRiseCm"] <= 0.5
    assert not check["base"]["objectsChangedAgainstBaseScene"] and not check["base"]["materialsChangedAgainstBaseScene"]
    assert check["ceiling"]["lightSightRaysBlockedByNewParts"] == 0 and not check["emissiveFinishesOnNewParts"]
    before, after = read(PKG / "renders/before/frames.json"), read(PKG / "renders/after/frames.json")
    assert before["sourceSHA256"] == base and after["sourceSHA256"] == model, "pictures of other scenes"
    names = sorted(cameras["frames"])
    assert sorted(before["frames"]) == names == sorted(after["frames"]), "frames and cameras differ"
    assert sorted(walk["cameras"]) == names, "walkthrough does not cover every camera"
    for side, record in (("before", before), ("after", after)):
        for name, row in record["frames"].items():
            assert digest(PKG / "renders" / side / (name + ".png")) == row["sha256"], (side, name)
            assert row["eye"] == cameras["frames"][name]["eye"] and row["aim"] == cameras["frames"][name]["aim"], (side, name)
    assert all((PKG / "renders/compare" / (n + "-before-after.jpg")).is_file() for n in names), "comparison sheets"
    finish_names = changes["finishes"]
    finish_use = {zone: {f"{k} {finish_names[k]}": v for k, v in sorted(row.items())} for zone, row in check["finishUse"].items()}
    totals = {}
    for row in check["finishUse"].values():
        for k, v in row.items():
            totals[f"{k} {finish_names[k]}"] = totals.get(f"{k} {finish_names[k]}", 0) + v
    cap = check["walkingCapsule"]

    def line(c):
        return dict(line=c["line"], minGapBeforeCm=c["minGapBeforeCm"], minGapAfterCm=c["minGapAfterCm"],
                    minClearWidthBeforeCm=c["minClearWidthBeforeCm"], minClearWidthAfterCm=c["minClearWidthAfterCm"],
                    minHeadroomZBefore=c["minHeadroomZBefore"], minHeadroomZAfter=c["minHeadroomZAfter"],
                    stationsWithSmallerGap=len(c["stationsWithSmallerGap"]),
                    largestGapLossCm=max([s[2] for s in c["stationsWithSmallerGap"]], default=0),
                    largestLocalCeilingDropCm=c["largestLocalCeilingDropCm"],
                    negativeGapStationsBefore=len(c["negativeGapStationsBefore"]), negativeGapStationsAfter=len(c["negativeGapStationsAfter"]))
    receipt = dict(
        ticket=TICKET, order=TICKET + ".1", installed=False, clientVerified=False,
        baseSHA256=base, modelSHA256=model, base="K01-HAB-BASE.blend", model="K01-HAB-H02.blend",
        baseSource=dict(manifest=report["manifest"], manifestVersion=report["manifestVersion"], manifestSHA256=report["manifestSHA256"],
                        xRangeCm=report["xRange"], objects=report["objects"], triangles=report["triangles"],
                        generator="source/ship_base.py -- <out.blend> <x0> <x1> <report.json> [client-state.json]",
                        clientState=dict(file="client-state.json", generator="source/client_state.py -300 600", counts=state["counts"],
                                         note="parts whose mesh the client replaced, hides, swaps or retires, and six zones; the base carries "
                                              "them as tags and as wire boxes that are never rendered (collection 'client keep-out')")),
        frame="ship cm, +X nose, +Y starboard, Z up in every json; the .blend files store y = -ship Y",
        newParts=changes["parts"], triangleDelta=changes["triangleDelta"],
        uniqueMeshes=changes["uniqueMeshes"], uniqueMeshTriangles=changes["uniqueMeshTriangles"],
        instancedPlacements=check["instancedPlacements"], instancedMeshes=changes["instancedMeshes"],
        partsByZone=check["partsByZone"], trianglesByZone=check["trianglesByZone"],
        newFinishes=0, newTextures=0, finishUse=finish_use, finishUseTotals=totals,
        finishUseNote="triangles per finish and zone; every finish is a manifest material already carried by parts of the habitat base "
                      "(counts in check.json finishHabitatBaseUsers); none is emissive; no lettering anywhere",
        checks=dict(result="H02 CHECK PASSED (author-side geometry, logs/check.log)", crossings=0, partsWithoutSupport=0,
                    partsInKeepOutBoxes=0, partsStandingOnReplacedParts=0, doorSweepHitsOnStaticNewParts=0,
                    maxDeckRiseCm=check["deckPartRise"]["maxRiseCm"],
                    walkingCapsule=dict(radiusCm=cap["radiusCm"], halfHeightCm=cap["halfHeightCm"], aisle=line(cap["aisle"]),
                                        toAirlockDoor=line(cap["toAirlockDoor"])),
                    baseBoxesCompared=check["base"]["objectsCompared"], largestBaseBoxDifferenceCm=check["base"]["largestBoxDifferenceCm"],
                    keepOutBoxes=check["base"]["keepOutBoxes"],
                    lightSightRays=check["ceiling"]["lightSightRays"], lightSightRaysBlocked=check["ceiling"]["lightSightRaysBlockedByNewParts"],
                    lowestNewOverheadPointZ=cap["toAirlockDoor"]["minHeadroomZAfter"]),
        leafBornePartsMoveWith={r["object"]: r["movesWith"] for r in rows if r.get("movesWith")},
        leftOutAfterProbing=changes["measured"]["left out after probing"],
        renders=dict(before="renders/before (base only)", after="renders/after", sheets="renders/compare", marks="renders/marks.json",
                     frames=names, renderer=after["renderer"],
                     note="author CPU previews with author lamps and manifest furniture; not client captures"),
        notRun=["client run", "cooked collision", "export to the client format", "any GPU work", "any check against the client's current furniture meshes"],
        supersedes="candidate-h01-habitat (never closed: no after renders, receipt or checksums; its parts are rebuilt here)",
        knownDefects=defects, selfWalkthrough=walk)
    (PKG / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    lines = []
    for path in sorted(PKG.rglob("*")):
        rel = path.relative_to(PKG).as_posix()
        if path.is_file() and rel != "SHA256SUMS.txt" and not rel.startswith("work/"):
            lines.append(f"{digest(path)}  {rel}")
    (PKG / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("RECEIPT", len(lines), "files", "tris", receipt["triangleDelta"], "parts", receipt["newParts"], "unique", receipt["uniqueMeshes"])


main()
