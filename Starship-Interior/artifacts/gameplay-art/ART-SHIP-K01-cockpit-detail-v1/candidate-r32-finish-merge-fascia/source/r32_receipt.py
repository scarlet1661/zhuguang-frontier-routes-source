"""Write receipt.json for R32 from the build, the check and the installed R31 evidence (read-only there).

python r32_receipt.py <package directory>
"""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
P = Path(sys.argv[1]).resolve()
LAB = P.parents[4] / "Starship-Unreal-Lab"
ch = json.loads((P / "changes-r32.json").read_text(encoding="utf8"))
ck = json.loads((P / "check.json").read_text(encoding="utf8"))
cams = json.loads((P / "cameras.json").read_text(encoding="utf8"))
old = json.loads((P.parent / "candidate-r31-windscreen-deck-rework/changes-r31.json").read_text(encoding="utf8"))
sha = hashlib.sha256((P / "K01-R32.blend").read_bytes()).hexdigest()
assert sha == ch["sha256"] == ck["modelSHA256"] == cams["sourceSHA256"]
assert ck["triangleDelta"] == ch["triangleDelta"] and ck["newParts"] == [r["object"] for r in ch["changes"]]
assert all(r["action"] == "add" for r in ch["changes"]) and ch["slots"] == {}
assert ch["triangleDelta"] <= 34000

# Finish use per module. Before: the R31 parts as installed in native-r31 (client evidence). After: this build.
smap = json.loads((LAB / "Automation/Evidence/K01HelmIntegration/native-r31/source-map.json").read_text(encoding="utf8"))
before, retained = {}, {}
for o in smap["objects"]:
    bucket = before if o["object"].startswith("R31 |") else retained
    bucket.setdefault(o["module"], set()).update(r[0] for r in o["primitiveRanges"])
after = {m: set(v) for m, v in ch["finishesByModule"].items()}
modules = sorted(after)
assert set(before) == set(after), (sorted(before), sorted(after))
use = {m: dict(before=len(before[m]), after=len(after[m]),
               notUsedByRetainedPartsBefore=sorted(before[m] - retained[m]),
               notUsedByRetainedPartsAfter=sorted(after[m] - retained[m]),
               noLongerUsed=sorted(before[m] - after[m]), newlyUsed=sorted(after[m] - before[m]))
       for m in modules}
table = {"Flight deck | built-in hardware": {
             "K01 quadrant | replaceable charcoal rubber": "E2 | nitrile seals",
             "Field | dark graphite print": "K01 service bridge | photographic black instrument face"},
         "Cabin | lining, side services and window header": {
             "E2 | black anodised alloy": "Cabin | charcoal anodised rail",
             "Field | dark phosphated steel": "Frame | anthracite anodised aluminium",
             "K01 seat service | olive harness webbing": "Cabin | dark olive service panel"}}
notes = {
    "K01 quadrant | replaceable charcoal rubber": "grab handle grips; merged as listed",
    "Field | dark graphite print": "compass card graduations; merged as listed",
    "E2 | black anodised alloy": "visor carriage knobs and pull-tab keeper; merged as listed",
    "Field | dark phosphated steel": "tie-down and lift-ring keepers; merged as listed",
    "K01 seat service | olive harness webbing":
        "visor pull tab (12 triangles). The batch is gone, but into the moulded windscreen trim instead of the listed "
        "olive service panel: that target is a painted metal (metal 0.30, roughness 0.49) and the tab is fabric "
        "(metal 0, roughness 0.75); the trim finish is metal 0.015, roughness 0.83, base 0.07 against 0.07/0.06/0.04, "
        "and the visor edge beside the tab now uses it too. The merge plan itself advises against the listed target.",
    "E2 | turned stainless":
        "author's call, merged: flush screw heads of the tie-downs and inspection cover, both lift rings, the visor "
        "pivot pins. Base 0.42-0.46 becomes 0.26-0.30 (same metalness class). These are 5-8 mm heads and 3 mm rod on "
        "the deck, where deck-aft.png and cover.png show metal reading by its reflection of the dark ceiling, so "
        "the darker base is not expected to show; unverified in the client.",
    "E2 | upholstery binding": "visor backing board (close-out 4), not on the merge table",
    "K01 upholstery | dense charcoal boxing": "visor bound edge (close-out 4), not on the merge table",
    "K01 quadrant | black oxide sleeve": "seam strip screw heads; extra merge, base 0.03 metal 0.57 to base 0.03-0.04 metal 0.51",
    "K01 service bridge | pale green photoluminescent inlay":
        "compass lubber line (12 triangles); extra merge into the amber phenolic already in the module: the line "
        "changes from pale green to amber on the ivory card",
}
merged = [dict(module=m, was=a, now=b, listedTarget=table.get(m, {}).get(a),
               source="merge table" if a in table.get(m, {}) else
               ("author's call (table marks it so)" if a == "E2 | turned stainless" else "author, beyond the table"),
               note=notes[a]) for m in modules for a, b in ch["finishesMerged"][m].items()]
for row in merged:
    assert row["was"] not in after[row["module"]] and row["now"] in after[row["module"]], row
receipt = dict(
    ticket="ZG-K01-R32-FINISH-MERGE-FASCIA", revision=1, installed=False, clientVerified=False,
    author="Claude (author-side offline)", date="2026-12-09",
    baseSource="Starship-Unreal-Lab/Automation/Evidence/K01HelmOffline/R29b/K01-R29b.blend",
    baseSHA256=ch["baseSourceSHA256"], model="K01-R32.blend", modelSHA256=sha,
    supersedes=dict(model="candidate-r31-windscreen-deck-rework/K01-R31.blend", sha256=old["sha256"],
                    note="all 32 R31 parts are regenerated on R29b as R32 parts and 13 parts are new; nothing was "
                         "edited in K01-R31.blend or its package"),
    newParts=len(ch["changes"]), triangleDelta=ch["triangleDelta"], triangleBudget=34000,
    triangleDeltaR31=old["triangleDelta"],
    newFinishes=0, finishesUsed=ch["finishesUsed"],
    finishUseByModule=use,
    finishesMerged=merged,
    finishesKeptApart=[
        dict(module="Cabin | lining, side services and window header", finish="Cabin | flax grey pin-grain headliner",
             why="visor pads; the review accepted the visor and no retained cabin cloth is this light"),
        dict(module="Flight deck | built-in hardware", finish="K01 quadrant | graphite blue cast enamel",
             why="grab handle bar and feet; R31 rework 5, accepted by the review"),
        dict(module="Flight deck | built-in hardware", finish="K01 service bridge | photographic black instrument face",
             why="compass dial face and graduations; it is the listed target of the print merge")],
    finishesChanged=[
        dict(part="deck seam strip top face (new 0.2 mm lamina)", was="Binnacle | bead-blasted cut aluminium",
             now="Binnacle | field-grey stoved enamel",
             why="native-r31 deck-aft.png and strip-low.png: strip top reads G 33-41 against deck 104-106 although its "
                 "base is 0.32; compass.png: the same finish on the bow saddle reads 172-185. The strip is dark by "
                 "mirror reflection of the ceiling (metal 0.81), so the top needs a mostly diffuse finish: field-grey "
                 "enamel is metal 0.41, base 0.19-0.21, used by 7 retained cabin parts"),
        dict(part="deck seam strip screw heads", was="K01 quadrant | black oxide sleeve",
             now="Binnacle | dark microporous hard anodise", why="one finish less in the module; same darkness"),
        dict(part="sun visor bound edge", was="K01 upholstery | dense charcoal boxing",
             now="Window return | non-reflective moulded windscreen trim",
             why="close-out 4: no finish of the K01 upholstery family is used, so no Tailored cover cm layer is needed"),
        dict(part="sun visor backing board / seams", was="E2 | upholstery binding",
             now="Window return | non-reflective moulded windscreen trim", why="same; one finish for edge and board"),
        dict(part="sun visor pull tab", was="K01 seat service | olive harness webbing",
             now="Window return | non-reflective moulded windscreen trim", why="merge, see finishesMerged"),
        dict(part="sun visor carriage knobs, pull-tab keeper", was="E2 | black anodised alloy",
             now="Cabin | charcoal anodised rail", why="merge table"),
        dict(part="visor pivot pins, deck flush screws, tie-down rings, lift ring", was="E2 | turned stainless",
             now="Field | directionally brushed clip steel", why="author's call, see finishesMerged"),
        dict(part="tie-down and lift-ring keepers, data plate rivets", was="Field | dark phosphated steel / E2 | turned stainless",
             now="Frame | anthracite anodised aluminium", why="merge table"),
        dict(part="grab handle grips", was="K01 quadrant | replaceable charcoal rubber", now="E2 | nitrile seals",
             why="merge table"),
        dict(part="compass card graduations", was="Field | dark graphite print",
             now="K01 service bridge | photographic black instrument face", why="merge table"),
        dict(part="compass lubber line", was="K01 service bridge | pale green photoluminescent inlay",
             now="E2 | amber phenolic", why="extra merge"),
        dict(part="map light retaining ring and reflector bowl (new geometry)", was="E2 | unpowered smoked indicator glass (flat disc)",
             now="K01 quadrant | honed nickel guide bevel; lens stays E2 | unpowered smoked indicator glass",
             why="the smoked glass is already used by a retained part of the module and is the only gloss finish there "
                 "(roughness 0.23); a neutral smoke would be a new batch. The lens is now a 1 cm dome at the bottom "
                 "of a 6 mm deep nickel bowl, not a 1.7 cm flat disc")],
    geometryChanged=[
        "deviation card holder: paper runs 1.5 mm under a 3 mm rim on all sides, rim 0.6 mm above the paper, thumb notch "
        "in the bottom bar, opening 3.2 x 2.2 cm (was 2.5 x 1.75)",
        "map light front: nickel retaining ring with two spanner holes, conical bowl, domed lens",
        "deck seam strips: section unchanged; enamel lamina on the top face, heads 0.2 mm higher",
        "new: port and starboard fascia (5 parts each), footwell harness entry (3 parts)"],
    existingObjectsChanged=ch["retainedGeometry"]["changed"],
    existingObjectsCompared=ch["retainedGeometry"]["objectsCompared"], materialSlotEdits={},
    upholsteryUV=dict(choice="no K01 upholstery finish on any new part",
                      tailoredCoverLayerAdded=False,
                      exporterRule="Tools/K01HelmIntegration/native/export_cabin.py: finishes starting 'K01 upholstery |' need "
                                   "the UV layer 'Tailored cover cm'; the R31 visor fallback there can be removed"),
    check=dict(file="check.json", forbiddenContacts=sum(len(v) for v in ck["newPartContacts"].values()),
               mountedPartsWithoutContact=ck["mountedPartsWithoutContact"],
               partsWithoutSupportChain=ck["partsWithoutSupportChain"], doorSweepHits=len(ck["doorSweepHits"]),
               capsuleSurfaceMarginMinCm=min(ck["capsuleSurfaceMarginCm"].values()),
               seamStripRiseCm=max(v for n, v in ck["deckPartRiseAboveDeckCm"].items() if "deck seam" in n),
               deckPartRiseMaxCm=max(ck["deckPartRiseAboveDeckCm"].values()),
               displaySamplesBlocked=ck["sight"]["displaySamplesBlocked"],
               mainViewDirectionsLost=ck["sight"]["mainViewDirectionsLost"],
               directionsLostPercentByEye={e: {z: row["lostPercent"] for z, row in zones.items()}
                                           for e, zones in ck["sight"]["outsideView"].items()},
               pedalSweep={k: ck["pedalSweep"][k] for k in (
                   "travelSource", "upperArmDegrees", "toeDegreesTested", "poses", "hits", "sweptPedalForwardMostXCm",
                   "boxGapToSweptPedalsCm", "lateralGapToSweptPedalsCm", "legSpace")},
               scope=ck["scope"]),
    cameras=sorted(cams["frames"]),
    renders="author CPU offline previews (Blender Cycles, CPU, 48 samples, denoised, 1920x1080); not client frames. "
            "renders/r31-before holds the twelve R31 frames of the delivered R31 package (same K01-R31.blend, same "
            "cameras, copied) and five frames rendered now for the new cameras.",
    knownDefects=[
        "Nothing here was run in Unreal: no item of this round has client evidence.",
        "Seam strip top: lighter than the heads and the chamfers offline; in the client the enamel is still 41 % metal, "
        "so it will lighten less than a fully diffuse finish would. No fully diffuse metal-looking finish exists in the module.",
        "Deviation card: still reads grey, not paper, in the offline compass and card frames because it is backlit "
        "there (as in R31); the geometry fix is what was asked, the paper tone in the client is unproven.",
        "Map light lens keeps the smoked indicator glass. If that finish itself renders teal in the client, the lens "
        "will still be teal, now 1 cm across inside a nickel bowl instead of a 1.7 cm flat disc.",
        "Olive webbing is merged into the windscreen trim, not into the listed olive service panel (see finishesMerged).",
        "Turned stainless is merged into brushed clip steel: 0.16 darker base on small deck hardware.",
        "Compass lubber line changed from pale green to amber to drop a finish; not asked for, revert if unwanted "
        "(one constant in MERGED and one line in compass()).",
        "Fascia: port and starboard are the same layout mirrored. Panels are closed shells 0.2 mm off the skin with "
        "their edges inside the solid cap sections; the access door and grille are fixed geometry with nothing behind.",
        "Fascia panels use the warm grey glass-reinforced trim; how it reads against the pressure skin in the client "
        "is unproven (the offline frames show it clearly lighter).",
        "Kick rail stops 0.5 cm above the deck and the hem rail 0.5 cm below the lining hem; both gaps are open.",
        "Footwell: only the plain starboard panel gets hardware. The two cables end 9 cm behind the wall in the slot "
        "under the instrument sill; nothing is modelled beyond. The plate is aluminium in a dark well and stays dark.",
        "Pedal travel is the design travel of the pedal fit (not bound to gameplay); the sweep is a rigid rotation.",
        "Triangle delta is 97 % of the budget.",
        "Self-check tests triangle-triangle intersection and a lap chain only: containment, penetration depth and "
        "structure are not tested.",
        "Compass, map light and both grab handles still remove about 1 % of directions through the outer windscreen "
        "lights (none in the centre light, none through either side window, none to any display).",
        "Tie-down rings and the lift ring are unchanged: surface mounted, up to 0.71 cm above the deck.",
        "Sun visor is delivered stowed only; the R31 deployed study was not repeated.",
        "The UV layer of every new part is a plain 25 cm box projection.",
        "Compass card, deviation card and data plates are blank."],
)
(P / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
print("receipt ok", sha[:12])
for m in modules:
    print(m, use[m]["before"], "->", use[m]["after"], "not on retained parts:",
          len(use[m]["notUsedByRetainedPartsBefore"]), "->", len(use[m]["notUsedByRetainedPartsAfter"]),
          use[m]["notUsedByRetainedPartsAfter"])
