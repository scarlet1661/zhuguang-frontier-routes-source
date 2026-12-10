"""receipt.json and SHA256SUMS.txt of the C01 package.  python -B c01_receipt.py
Stops when the scenes, the change list, the check and the picture records do not belong together."""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PKG = HERE.parent
TICKET = "ZG-K01-HOLD-C01-FULL-DENSITY"
CARGO_ZONE = "crate-borne securing"
SETS = {"empty": ("before", "after"), "drawn": ("loaded-before", "loaded-after")}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def main():
    base, model = digest(PKG / "K01-HOLD-BASE.blend"), digest(PKG / "K01-HOLD-C01.blend")
    changes, check, report = read(PKG / "changes.json"), read(PKG / "check.json"), read(PKG / "base-report.json")
    cameras, defects, walk = read(PKG / "cameras.json"), read(HERE / "known-defects.json"), read(HERE / "self-walkthrough.json")
    state, mounts = read(PKG / "client-state.json"), read(PKG / "cargo-mounts.json")["mounts"]
    rows = changes["changes"]
    assert changes["baseSHA256"] == base == check["baseSHA256"] == report["sha256"], "base scene"
    assert changes["modelSHA256"] == model == check["modelSHA256"], "model scene"
    assert all(r["action"] == "add" and r["object"].startswith("C01 | ") for r in rows), "adds only"
    assert all(r["support"] and r["fixing"] for r in rows), "every part names its support and fixing"
    assert all(bool(r.get("movesWith")) == (r["zone"] == CARGO_ZONE) for r in rows), "movesWith marks the crate-borne rows"
    assert check["triangleDelta"] == changes["triangleDelta"] == sum(r["triangles"] for r in rows)
    assert check["uniqueMeshes"] == changes["uniqueMeshes"] and not check["failed"]
    assert not check["crossings"] and not check["partsWithoutSupportContact"] and not check["partsWithoutSupportChain"]
    assert not check["keepOut"]["newPartsReachingIntoKeepOutBoxes"] and not check["keepOut"]["newPartsNamingAReplacedPartAsSupport"]
    assert not check["door"]["newPartsInOpenings"] and check["deckPartRise"]["maxRiseCm"] <= check["deckPartRise"]["limitCm"]
    assert not check["fixedPartsNamingCargoAsSupport"] and not check["fixedPartsTouchingAStandIn"] and not check["h02BoxOverlaps"]
    assert not check["base"]["objectsChangedAgainstBaseScene"] and not check["base"]["materialsChangedAgainstBaseScene"]
    assert check["ceiling"]["lightSightRaysBlockedByNewParts"] == 0 and not check["emissiveFinishesOnNewParts"]
    names = sorted(cameras["frames"])
    assert sorted(walk["cameras"]) == names, "walkthrough does not cover every camera"
    records = {}
    for load, (before, after) in SETS.items():
        want = sorted(n for n in names if cameras["frames"][n]["load"] == load)
        for folder, source in ((before, base if load == "empty" else model), (after, model)):
            record = read(PKG / "renders" / folder / "frames.json")
            assert record["sourceSHA256"] == source and record["variant"] == folder, ("pictures of another scene", folder)
            assert sorted(record["frames"]) == want, ("frames and cameras differ", folder)
            for name, row in record["frames"].items():
                assert digest(PKG / "renders" / folder / (name + ".png")) == row["sha256"], (folder, name)
                assert row["eye"] == cameras["frames"][name]["eye"] and row["aim"] == cameras["frames"][name]["aim"], (folder, name)
            records[folder] = record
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
    in_hold = [r for r in cap["aisle"]["profileAfter"] if -716 <= r["x"] <= -214]
    in_hold_before = [r for r in cap["aisle"]["profileBefore"] if -716 <= r["x"] <= -214]
    by_part = {}
    for m in mounts:
        row = by_part.setdefault(m["part"], dict(placementsListed=0, placementsDrawn=0, triangles=m.get("triangles")))
        row["placementsListed"] += 1
        row["placementsDrawn"] += bool(m["drawn"])
    receipt = dict(
        ticket=TICKET, order=TICKET + ".1", installed=False, clientVerified=False,
        baseSHA256=base, modelSHA256=model, base="K01-HOLD-BASE.blend", model="K01-HOLD-C01.blend",
        baseSource=dict(manifest=report["manifest"], manifestVersion=report["manifestVersion"], manifestSHA256=report["manifestSHA256"],
                        xRangeCm=report["xRange"], objects=report["objects"], triangles=report["triangles"],
                        generator="source/ship_base.py -- <out.blend> -780 -180 <report.json> <client-state.json>",
                        clientState=dict(file="client-state.json", generator="source/client_state.py -780 -180 (zones from source/zones.json)",
                                         counts=state["counts"],
                                         note="parts whose mesh the client replaced or hides, and 25 zones (cargo slots at their fullest, upper slots, "
                                              "upgrade racks and cassettes, load paths, service spaces, terminal sight line, runtime signs and widgets); "
                                              "the base carries them as tags and as wire boxes that are never rendered (collection 'client keep-out')")),
        frame="ship cm, +X nose, +Y starboard, Z up in every json; the .blend files store y = -ship Y",
        newParts=changes["parts"], triangleDelta=changes["triangleDelta"],
        uniqueMeshes=changes["uniqueMeshes"], uniqueMeshTriangles=changes["uniqueMeshTriangles"],
        instancedPlacements=check["instancedPlacements"], instancedMeshes=changes["instancedMeshes"],
        groups=dict(fixed=dict(parts=check["partsFixed"], triangles=check["trianglesFixed"], note="always present; every zone except 'crate-borne securing'"),
                    crateBorne=dict(parts=check["partsCrateBorne"], triangles=check["trianglesCrateBorne"],
                                    note="zone 'crate-borne securing', drawn for the load state slot 0: 8, slot 1: 6, slot 3: 4 small crates; each row's "
                                         "movesWith gives its mount condition; cargo-mounts.json lists all 48 placements of the 4 kit meshes",
                                    kitMeshes=by_part),
                    standIns=dict(objects=check["standIns"], note="collection 'C01 stand-in | runtime cargo (not delivered)': the author's boxes for "
                                                                   "pallets, crates and crate bands; not in changes.json, not to be imported")),
        partsByZone=check["partsByZone"], trianglesByZone=check["trianglesByZone"],
        newFinishes=0, newTextures=0, finishUse=finish_use, finishUseTotals=totals,
        finishUseNote="triangles per finish and zone; every finish is a manifest material already carried by parts of the hold "
                      "(counts in check.json finishHoldBaseUsers); none is emissive; no lettering anywhere",
        checks=dict(result="C01 CHECK PASSED (author-side geometry, logs/check.log)", crossings=0, partsWithoutSupport=0,
                    partsInKeepOutBoxes=0, partsStandingOnReplacedParts=0, partsInDoorOpenings=0, fixedPartsHeldByCargo=0, boxOverlapsWithH02=0,
                    maxAisleDeckPartRiseCm=check["deckPartRise"]["maxRiseCm"], maxAisleDeckPart=check["deckPartRise"]["maxRisePart"],
                    walkingCapsule=dict(radiusCm=cap["radiusCm"], halfHeightCm=cap["halfHeightCm"], aisle=line(cap["aisle"]),
                                        aisleWithDrawnLoad=line(cap["aisleLoaded"]),
                                        insideTheHold=dict(stations="aisle stations X -715..-215",
                                                           minGapBeforeCm=min(r["gap"] for r in in_hold_before), minGapAfterCm=min(r["gap"] for r in in_hold),
                                                           minClearWidthBeforeCm=min(r["clearWidthAtZ100"] for r in in_hold_before),
                                                           minClearWidthAfterCm=min(r["clearWidthAtZ100"] for r in in_hold)),
                                        portEdge=line(cap["aisleEdges"]["port"]), starboardEdge=line(cap["aisleEdges"]["starboard"])),
                    baseBoxesCompared=check["base"]["objectsCompared"], largestBaseBoxDifferenceCm=check["base"]["largestBoxDifferenceCm"],
                    keepOutBoxes=check["base"]["keepOutBoxes"],
                    lightSightRays=check["ceiling"]["lightSightRays"], lightSightRaysBlocked=check["ceiling"]["lightSightRaysBlockedByNewParts"],
                    runtimeLamps=check["ceiling"]["runtimeLamps"], lowestNewPointAboveZ200=check["ceiling"]["lowestNewPointZ"]),
        leftOutAfterProbing=[dict(item=r["item"], met=r["met"]) for r in changes["leftOutByProbe"]],
        renders=dict(before="renders/before (base only, empty hold)", after="renders/after (base + fixed parts, empty hold)",
                     loadedBefore="renders/loaded-before (base + cargo stand-ins)", loadedAfter="renders/loaded-after (everything)",
                     sheets="renders/compare", marks="renders/marks.json", frames=names,
                     framesWithDrawnLoad=sorted(n for n in names if cameras["frames"][n]["load"] == "drawn"),
                     renderer=records["after"]["renderer"],
                     note="author CPU previews with author lamps; crates and pallets are stand-in boxes; not client captures"),
        notRun=["client run", "cooked collision", "export to the client format", "any GPU work", "runtime wiring of the crate-borne parts",
                "any check against the client's cargo, sign and widget meshes"],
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
