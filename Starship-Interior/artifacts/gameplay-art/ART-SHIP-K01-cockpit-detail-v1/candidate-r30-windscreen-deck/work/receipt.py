import json, sys, hashlib
from pathlib import Path
P = Path(sys.argv[1])
ch = json.loads((P / "changes-r30.json").read_text(encoding="utf8")); ck = json.loads((P / "check.json").read_text(encoding="utf8"))
sha = hashlib.sha256((P / "K01-R30.blend").read_bytes()).hexdigest()
assert sha == ch["sha256"] == ck["modelSHA256"] and ck["triangleDelta"] == ch["triangleDelta"]
receipt = dict(
    ticket="ZG-K01-R30-WINDSCREEN-DECK-DETAIL", revision=1, installed=False, clientVerified=False,
    author="Claude (author-side offline)", date="2026-12-09",
    baseSource="Starship-Unreal-Lab/Automation/Evidence/K01HelmOffline/R29/K01-R29.blend",
    baseSHA256=ch["baseSourceSHA256"], model="K01-R30.blend", modelSHA256=sha,
    newParts=len(ch["changes"]), triangleDelta=ch["triangleDelta"], triangleBudget=25000,
    newFinishes=0, finishesUsed=ch["finishesUsed"], existingObjectsChanged=ch["retainedGeometry"]["changed"],
    existingObjectsCompared=ch["retainedGeometry"]["objectsCompared"], materialSlotEdits={},
    scopeDelivered=["windscreen: stowed sun visor on crown rail 2, standby compass (port bow), map light (starboard bow), grab handle on each bow",
                    "deck: seam retaining strips, four tie-down rings, one inspection cover with lift ring"],
    scopeNotDelivered=["item 3, footwell rear wall part_02287 (optional; skipped in favour of items 1 and 2)",
                       "anti-slip tread plates (R24 already has entry and step non-slip mats)",
                       "deployed pose of the sun visor"],
    check=dict(file="check.json", forbiddenContacts=sum(len(v) for v in ck["newPartContacts"].values()),
               mountedPartsWithoutContact=ck["mountedPartsWithoutContact"], doorSweepHits=len(ck["doorSweepHits"]),
               capsuleSurfaceMarginMinCm=min(ck["capsuleSurfaceMarginCm"].values()),
               deckPartRiseMaxCm=max(ck["deckPartRiseAboveDeckCm"].values()),
               displaySamplesBlocked=ck["sight"]["displaySamplesBlocked"],
               mainViewDirectionsLost=ck["sight"]["mainViewDirectionsLost"],
               outerLightDirectionsLostPercent={e: z["front outer lights"]["lostPercent"] for e, z in ck["sight"]["outsideView"].items()},
               scope=ck["scope"]),
    renders="author CPU offline previews (Blender Cycles, CPU, 48 samples, denoised); not client frames",
    knownDefects=[
        "Self-check tests triangle-triangle intersection only: full containment, floating parts, support and penetration depth are not tested.",
        "Compass, map light and both grab handles sit on the bows and remove 0.93-1.25 % of the directions through the outer windscreen lights (none in the centre light, none to any display).",
        "Side-window glazing was not classified by the sight grid (0 directions counted), so side-window sight lines are unchecked.",
        "No central window post exists; the standby compass is on the port bow instead.",
        "Sun visor is modelled stowed only; arm length for the deployed position is unverified; the panel is a plain slab without binding or stitching.",
        "Tie-down rings and the lift ring are surface mounted, not recessed (existing deck may not be cut): they stand 0.71 / 0.69 cm above the deck, slightly more than the existing 0.5-0.6 cm sill strip and mats.",
        "Seam strips exist only on clear, visible lengths; the transverse strip is broken where the entry tread edge is chamfered (y = +-120.4..124.3).",
        "Bow grab-handle bar is 1.6 cm thick because the bow face is only 2.4-2.5 cm wide; it projects 5.6 cm into the cab.",
        "New parts have no UVs (as in R29); finishes that rely on UVs are unverified in the client.",
        "Compass card, deviation card and data plate are blank pending school order 027.",
        "The map-light lens finish (console reading lens) is emissive in the offline frames, so the lamp reads as always on.",
        "Deck parts are barely legible in the offline frames because the deck is dark under the existing lighting; rear and feet camera pairs show no R30 change.",
        "Nothing here was run in Unreal: no cook, no install, no client collision, no client frame."],
)
(P / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
print("receipt ok", sha[:12], receipt["check"]["forbiddenContacts"])