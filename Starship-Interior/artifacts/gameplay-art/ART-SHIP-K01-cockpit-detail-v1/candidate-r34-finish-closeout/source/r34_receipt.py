"""Write receipt.json for R34 from the build and the check (reads this package only).

python r34_receipt.py <package directory>
"""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
P = Path(sys.argv[1]).resolve()
ch = json.loads((P / "changes-r34.json").read_text(encoding="utf8"))
ck = json.loads((P / "check.json").read_text(encoding="utf8"))
cams = json.loads((P / "cameras.json").read_text(encoding="utf8"))
prints = json.loads((P / "r33-fingerprints.json").read_text(encoding="utf8"))
after = json.loads((P / "renders/r34-after/frames.json").read_text(encoding="utf8"))
before = json.loads((P / "renders/r33-before/frames.json").read_text(encoding="utf8"))
sha = hashlib.sha256((P / "K01-R34.blend").read_bytes()).hexdigest()
assert sha == ch["sha256"] == ck["modelSHA256"] == cams["sourceSHA256"] == after["sourceSHA256"]
assert before["sourceSHA256"] == prints["sourceSHA256"] == ck["r32PartsUnchanged"]["deliveredSourceSHA256"]
assert ck["triangleDelta"] == ch["triangleDelta"] <= 62000 and ck["newParts"] == [r["object"] for r in ch["changes"]]
assert all(r["action"] == "add" for r in ch["changes"]) and ch["slots"] == {} and ch["newFinishes"] == 0
assert ck["r32PartsUnchanged"]["value"] and ck["r32PartsUnchanged"]["partsCompared"] == 73
assert not ch["retainedGeometry"]["changed"]
views = sorted(after["frames"])
assert views == sorted(before["frames"]) and set(views) <= set(cams["frames"])
for name in views:      # same camera both sides
    assert [after["frames"][name][k] for k in ("eye", "aim", "fov")] == [before["frames"][name][k] for k in ("eye", "aim", "fov")]
for label, record in (("r34-after", after), ("r33-before", before)):
    for name, frame in record["frames"].items():
        assert hashlib.sha256((P / "renders" / label / (name + ".png")).read_bytes()).hexdigest() == frame["sha256"]
r32 = [r["object"] for r in ch["changes"] if r["object"].startswith("R32 |")]
r33 = [r["object"] for r in ch["changes"] if r["object"].startswith("R33 |")]
assert len(r32) == 45 and len(r33) == 28
use = ch["finishUseByModule"]
changed = ch["partsChangedFromR33"]
receipt = dict(
    ticket="ZG-K01-R34-FINISH-CLOSEOUT", revision=1, installed=False, clientVerified=False,
    author="Claude (author-side offline)", date="2026-12-09",
    baseSource="Starship-Unreal-Lab/Automation/Evidence/K01HelmOffline/R29b/K01-R29b.blend",
    baseSHA256=ch["baseSourceSHA256"], model="K01-R34.blend", modelSHA256=sha,
    supersedes=dict(model="candidate-r33-overhead-bulkhead-deck/K01-R33.blend", sha256=prints["sourceSHA256"],
                    note="all 73 parts are regenerated on R29b by the unmodified R32 and R33 generators with three "
                         "substitutions made by r34_detail.py; object names, modules and order equal changes-r33.json. "
                         "Nothing was edited in the R30 to R33 packages."),
    collections=ch["collections"], parts=len(ch["changes"]), r32Parts=len(r32), r33Parts=len(r33),
    triangleDelta=ch["triangleDelta"], triangleBudget=62000,
    triangleDeltaR32Parts=ch["triangleDeltaR32Parts"], triangleDeltaR33Parts=ch["triangleDeltaR33Parts"],
    triangleDeltaAgainstR33=sum(c["trianglesNow"] - c["trianglesWas"] for c in changed),
    newFinishes=0, finishesUsed=ch["finishesUsed"],
    finishesChanged=ch["finishesChanged"],
    finishChoice=dict(
        deviationCard=dict(
            chosen="E2 | warm ivory infill", notChosen="Binnacle | etched white infill",
            basis="warm ivory is already carried by retained parts of 'Flight deck | built-in hardware' and by the "
                  "R32 compass card window of the same assembly; etched white is not in that module (it would add "
                  "a section). Client values per the order: base 0.68/0.68/0.52, non-metal, roughness 0.48, no map."),
        seamStripTop=dict(
            chosen="Cabin | warm grey glass-reinforced trim", notChosen="Cabin | flax grey pin-grain headliner",
            basis="the trim is carried by retained parts of 'Cabin | lining, side services and window header', by "
                  "the R32 fascia panels and by R33 parts; the headliner cloth is in that module only through the "
                  "R32 visor pads and is a pin-grain cloth, wrong for a metal strip. Module finish count unchanged."),
        mapLightLens=dict(
            chosen="K01 service bridge | anti-reflective smoke crystal",
            basis="named by the order. It is NOT among the finishes of 'Flight deck | built-in hardware': no retained "
                  "part and no R32/R33 part of that module carried it (it is installed in 'K01 service bridge | "
                  "flight deck'). The module gains one finish section.",
            backingDisc="Binnacle | dark microporous hard anodise, the barrel's own finish; 0.94 cm disc, 0.08 cm "
                        "thick, 0.02 cm behind the lens seat, 92 triangles")),
    finishUseByModule={m: dict(
        r32r33PartFinishesBefore=v["r34"]["r32r33PartFinishesBefore"],
        r32r33PartFinishesAfter=v["r34"]["r32r33PartFinishesAfter"],
        moduleFinishesBefore=v["r34"]["moduleFinishesBefore"], moduleFinishesAfter=v["r34"]["moduleFinishesAfter"],
        addedToModule=v["r34"]["addedToModule"], removedFromModule=v["r34"]["removedFromModule"],
        noLongerUsedByR32R33Parts=v["r34"]["noLongerUsedByR32R33Parts"],
        newlyUsedByR32R33Parts=v["r34"]["newlyUsedByR32R33Parts"],
        notUsedByExistingParts=v["r34"]["notUsedByRetainedPartsAfter"],
        basis="module = finishes on the module's parts in native-r32/source-map.json other than the R32 parts, "
              "united with the finishes of its R32 + R33 parts; before = R33 as delivered, after = R34")
        for m, v in use.items()},
    partsChangedFromR33=changed,
    partsIdenticalToR33=ck["r32PartsUnchanged"]["identical"],
    r32PartsUnchanged=False,
    r32PartsUnchangedEvidence=dict(
        note="R34 changes 12 R32 objects on purpose (ten seam strips, the card holder, the map light head). "
             "The other 33 R32 parts and all 28 R33 parts equal their fingerprints in the delivered K01-R33.blend; "
             "the strips and the card holder keep vertices, triangles and transform and differ only in one finish "
             "name; the map light head keeps every R32 vertex and gains the 92-triangle disc.",
        check=ck["r32PartsUnchanged"],
        generators=ch["authorship"]),
    existingObjectsChanged=ch["retainedGeometry"]["changed"],
    existingObjectsCompared=ch["retainedGeometry"]["objectsCompared"], materialSlotEdits={},
    check=dict(file="check.json", forbiddenContacts=sum(len(v) for v in ck["newPartContacts"].values()),
               mountedPartsWithoutContact=ck["mountedPartsWithoutContact"],
               partsWithoutSupportChain=ck["partsWithoutSupportChain"], doorSweepHits=len(ck["doorSweepHits"]),
               capsuleSurfaceMarginMinCm=min(ck["capsuleSurfaceMarginCm"].values()),
               displaySamplesBlocked=ck["sight"]["displaySamplesBlocked"],
               mainViewDirectionsLost=ck["sight"]["mainViewDirectionsLost"],
               glassSheetIntersections=ck["sight"]["glassSheetIntersections"],
               pedalSweepHits=len(ck["pedalSweep"]["hits"]), legSpaceParts=ck["pedalSweep"]["legSpace"]["partsInside"],
               accessClearanceCm=ck["accessClearanceCm"], scope=ck["scope"]),
    cameras=dict(file="cameras.json", frames=sorted(cams["frames"]), addedThisRound=[],
                 note="the 27 R33 cameras, unchanged"),
    renders=dict(renderer=after["renderer"], after="renders/r34-after", before="renders/r33-before",
                 sheets="renders/compare", views=views,
                 standing="author offline previews of the three changed places only. Whether the three changes hold "
                          "is decided by the main developer's client captures; these images are not evidence.",
                 beforeNote="the before-frames are byte-identical copies of the delivered R33 package's r33-after "
                            "frames (same scene hash and cameras; hashes in frames.json)"),
    knownDefects=json.loads((P / "source/known-defects.json").read_text(encoding="utf8")),
    notDone=["no client run, no export, no cooked collision: installed=false",
             "mat light-mask patches and the dark footwell wall are out of scope, as ordered",
             "the deployed-visor study of R33 was not repeated (the visor is unchanged)"])
(P / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
print("RECEIPT", sha, len(r32), len(r33), ch["triangleDelta"])
