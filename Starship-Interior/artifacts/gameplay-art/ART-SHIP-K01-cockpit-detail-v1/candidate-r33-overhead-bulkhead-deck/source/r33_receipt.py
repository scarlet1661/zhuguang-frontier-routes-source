"""Write receipt.json for R33 from the build and the check (reads this package only).

python r33_receipt.py <package directory>
"""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
P = Path(sys.argv[1]).resolve()
ch = json.loads((P / "changes-r33.json").read_text(encoding="utf8"))
ck = json.loads((P / "check.json").read_text(encoding="utf8"))
cams = json.loads((P / "cameras.json").read_text(encoding="utf8"))
prints = json.loads((P / "r32-fingerprints.json").read_text(encoding="utf8"))
after = json.loads((P / "renders/r33-after/frames.json").read_text(encoding="utf8"))
before = json.loads((P / "renders/r32-before/frames.json").read_text(encoding="utf8"))
study = json.loads((P / "deployed/deployed.json").read_text(encoding="utf8"))
sha = hashlib.sha256((P / "K01-R33.blend").read_bytes()).hexdigest()
assert sha == ch["sha256"] == ck["modelSHA256"] == cams["sourceSHA256"] == after["sourceSHA256"] == study["modelSHA256"]
assert before["sourceSHA256"] == prints["sourceSHA256"] == ch["r32PartsUnchanged"]["deliveredSourceSHA256"]
assert ck["triangleDelta"] == ch["triangleDelta"] <= 62000 and ck["newParts"] == [r["object"] for r in ch["changes"]]
assert all(r["action"] == "add" for r in ch["changes"]) and ch["slots"] == {}
assert ch["r32PartsUnchanged"]["value"] and ck["r32PartsUnchanged"]["value"] and ck["r32PartsUnchanged"]["partsCompared"] == 45
assert not ch["retainedGeometry"]["changed"]
assert set(cams["frames"]) <= set(after["frames"]) and set(cams["frames"]) <= set(before["frames"])
use = ch["finishUseByModule"]
assert all(not m["notUsedByRetainedParts"] for m in use.values())
r32 = [r["object"] for r in ch["changes"] if r["object"].startswith("R32 |")]
r33 = [r["object"] for r in ch["changes"] if r["object"].startswith("R33 |")]
assert len(r32) == 45 and len(r32) + len(r33) == len(ch["changes"])
measured = ch["measured"]
rise = {n: v for n, v in ck["deckPartRiseAboveDeckCm"].items() if n.startswith("R33 |")}
receipt = dict(
    ticket="ZG-K01-R33-OVERHEAD-BULKHEAD-DECK", revision=1, installed=False, clientVerified=False,
    author="Claude (author-side offline)", date="2026-12-09",
    baseSource="Starship-Unreal-Lab/Automation/Evidence/K01HelmOffline/R29b/K01-R29b.blend",
    baseSHA256=ch["baseSourceSHA256"], model="K01-R33.blend", modelSHA256=sha,
    supersedes=dict(model="candidate-r32-finish-merge-fascia/K01-R32.blend", sha256=prints["sourceSHA256"],
                    note="the 45 R32 parts are regenerated on R29b by the unmodified R32 generator and keep their "
                         "names; the R33 parts are added beside them. Nothing was edited in the R32 package."),
    collections=ch["collections"], parts=len(ch["changes"]), r32Parts=len(r32), r33Parts=len(r33),
    triangleDelta=ch["triangleDelta"], triangleBudget=62000,
    triangleDeltaR32Parts=ch["triangleDeltaR32Parts"], triangleDeltaR33Parts=ch["triangleDeltaR33Parts"],
    newFinishes=0, finishesUsed=ch["finishesUsed"],
    r32PartsUnchanged=True,
    r32PartsUnchangedEvidence=dict(partsCompared=45, differing=ck["r32PartsUnchanged"]["differing"],
                           evidence="r32-fingerprints.json (read from the delivered K01-R32.blend) against the saved "
                                    "K01-R33.blend, in the build and again in check.json; r32_detail.py is byte-identical "
                                    "to the R32 package's (sha256 " + ch["authorship"]["r32_detail"] + ")"),
    finishUseByModule={m: dict(r33Parts=v["r33Parts"], r33FinishCount=v["r33FinishCount"],
                               notUsedByExistingPartsOfTheModule=len(v["notUsedByRetainedParts"]),
                               notUsedByExistingParts=v["notUsedByRetainedParts"], r33Finishes=v["r33Finishes"],
                               basis="existing = parts of this module in native-r32/source-map.json other than the R32 "
                                     "parts (stricter than counting the R32 parts as existing)")
                       for m, v in use.items()},
    existingObjectsChanged=ch["retainedGeometry"]["changed"],
    existingObjectsCompared=ch["retainedGeometry"]["objectsCompared"], materialSlotEdits={},
    lettering="none: release pull, service covers, raceway and data surfaces carry no text",
    surfaces=dict(
        overhead=dict(
            mountedOn="Hull lining | Cockpit_n00141/n00143_roof_1..3: six flat cloth headliner panels at z "
                      f"{measured['headliner joints']['roofZ']}, 1 cm open joints with bevelled edges",
            joints=measured["headliner joints"], stripLengths=measured["headliner strip lengths"],
            grabRail=measured["aisle grab rail"], returnGrille=measured["overhead return grille"],
            serviceCover=measured["overhead service cover"], trimButtons=measured["headliner trim buttons"]),
        rearFrame=dict(
            sealRetainerScrews={k: measured[f"{k} seal retainer"] for k in ("port", "starboard")},
            linerFasteners={k: measured[f"{k} liner fasteners"] for k in ("port", "starboard")},
            emergencyRelease=measured["emergency release"]),
        starboardWall=dict(measured["starboard wall"], serviceDoor=measured["starboard service door"]),
        deck=dict(entryTread=measured["entry tread"], fastenerRows=measured["deck fastener rows"],
                  r33RiseAboveDeckCm=rise, r33RiseMaxCm=max(rise.values()), limitCm=0.5),
        crashAxe=measured["crash axe bit"]),
    dropped=[
        dict(item="sliding door race end caps or stops", measured=measured["door slide race"],
             reason="the race is visible from the cabin only above the door opening; both ends are in the pockets "
                    "behind the bulkhead, 108 cm past the last visible point, so the part would never be seen"),
        dict(item="seat rail end caps or shrouds", measured=dict(existingEndFittings=measured["seat rails"]["existingEndFittings"]),
             reason="all four rail ends already carry an R25 end stop, and the rails stand on the seat base "
                    "36 to 41.5 cm above the deck, not on the deck this order is about"),
        dict(item="short capping strip stubs between a roof pad and a lamp surround",
             reason="14 cm long with a pad on one side and the lamp surround on the other; they read as debris. "
                    "Strips also stop 0.8 cm short of every roof pad, whose hidden flange lies above the cloth plane"),
        dict(item="toe fastener under the extinguisher bracket (port y 147)",
             reason="kept out of the bottle's reach zone; the starboard side matches it")],
    deployedVisorStudy=dict(file="deployed/deployed.json", savedIntoScene=study["savedIntoScene"],
                            frames=sorted(study["frames"]), chosen=study["chosen"],
                            note="offline study only: the model still holds the stowed visor"),
    check=dict(file="check.json", forbiddenContacts=sum(len(v) for v in ck["newPartContacts"].values()),
               mountedPartsWithoutContact=ck["mountedPartsWithoutContact"],
               partsWithoutSupportChain=ck["partsWithoutSupportChain"], doorSweepHits=len(ck["doorSweepHits"]),
               capsuleSurfaceMarginMinCm=min(ck["capsuleSurfaceMarginCm"].values()),
               displaySamplesBlocked=ck["sight"]["displaySamplesBlocked"],
               mainViewDirectionsLost=ck["sight"]["mainViewDirectionsLost"],
               glassSheetIntersections=ck["sight"]["glassSheetIntersections"],
               pedalSweepHits=len(ck["pedalSweep"]["hits"]), legSpaceParts=ck["pedalSweep"]["legSpace"]["partsInside"],
               accessClearanceCm=ck["accessClearanceCm"], scope=ck["scope"]),
    cameras=dict(file="cameras.json", frames=sorted(cams["frames"]),
                 addedThisRound=["overhead-seat", "overhead-entry", "rear-port", "rear-starboard", "wall-starboard",
                                 "deck-tread", "axe-close"],
                 reusedClientNames=["overhead", "wall", "door-low"]),
    renders=dict(renderer=after["renderer"], after="renders/r33-after", before="renders/r32-before",
                 sheets="renders/compare",
                 beforeNote="17 before-frames are the delivered R32 package's own r32-after frames of the same scene "
                            "and cameras (copied, hashes in frames.json); the 10 added views were rendered from the "
                            "delivered K01-R32.blend for this order"),
    knownDefects=json.loads((P / "source/known-defects.json").read_text(encoding="utf8")),
    notDone=["no client run, no export, no cooked collision: installed=false",
             "the four R32 appearance items under ZG-K01-R32-CLIENT-APPEARANCE are untouched, as ordered"])
(P / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
print("RECEIPT", sha, len(r32), len(r33), ch["triangleDelta"])
