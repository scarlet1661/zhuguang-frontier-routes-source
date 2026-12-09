import hashlib
import json
import sys
from pathlib import Path

P = Path(sys.argv[1])
ch = json.loads((P / "changes-r31.json").read_text(encoding="utf8"))
ck = json.loads((P / "check.json").read_text(encoding="utf8"))
cams = json.loads((P / "cameras.json").read_text(encoding="utf8"))
old = json.loads((P.parent / "candidate-r30-windscreen-deck/changes-r30.json").read_text(encoding="utf8"))
sha = hashlib.sha256((P / "K01-R31.blend").read_bytes()).hexdigest()
assert sha == ch["sha256"] == ck["modelSHA256"] == cams["sourceSHA256"]
assert ck["triangleDelta"] == ch["triangleDelta"] and ck["newParts"] == [r["object"] for r in ch["changes"]]
assert all(r["action"] == "add" for r in ch["changes"]) and ch["slots"] == {}
deployed = P / "deployed/deployed.json"
study = json.loads(deployed.read_text(encoding="utf8")) if deployed.is_file() else None
receipt = dict(
    ticket="ZG-K01-R31-WINDSCREEN-DECK-REWORK", revision=1, installed=False, clientVerified=False,
    author="Claude (author-side offline)", date="2026-12-09",
    baseSource="Starship-Unreal-Lab/Automation/Evidence/K01HelmOffline/R29b/K01-R29b.blend",
    baseSHA256=ch["baseSourceSHA256"], model="K01-R31.blend", modelSHA256=sha,
    supersedes=dict(model="candidate-r30-windscreen-deck/K01-R30.blend", sha256=old["sha256"],
                    note="all 32 R30 parts are regenerated on R29b as R31 parts; nothing was edited in K01-R30.blend"),
    newParts=len(ch["changes"]), triangleDelta=ch["triangleDelta"], triangleBudget=26000,
    newFinishes=0, finishesUsed=ch["finishesUsed"],
    finishesChanged=[
        dict(part="sun visor panel face", was="Binnacle | deep green-grey grained glare skin",
             now="Cabin | flax grey pin-grain headliner",
             why="every seat/headrest fabric has client base luminance 0.04, darker than R30; the headliner cloth (0.23) "
                 "is the only cloth one step above the canopy return (0.18)"),
        dict(part="sun visor bound edge (new)", was=None, now="K01 upholstery | dense charcoal boxing"),
        dict(part="sun visor backing board / seams (new)", was=None, now="E2 | upholstery binding"),
        dict(part="sun visor arms and hinge tube", was="Binnacle | bead-blasted cut aluminium",
             now="Binnacle | warm charcoal anodised aluminium"),
        dict(part="sun visor stow clip", was="Field | directionally brushed clip steel",
             now="Binnacle | field-grey stoved enamel"),
        dict(part="map light lens", was="K01 working finish | console reading lens",
             now="E2 | unpowered smoked indicator glass"),
        dict(part="deviation card", was="E2 | warm ivory infill", now="Field | matt rag paper"),
        dict(part="deck seam strips", was="Cabin | champagne anodised retainer",
             now="Binnacle | bead-blasted cut aluminium"),
        dict(part="deck seam strip screw heads", was="E2 | turned stainless", now="K01 quadrant | black oxide sleeve"),
        dict(part="bow grab handle bar and feet", was="Binnacle | bead-blasted cut aluminium",
             now="K01 quadrant | graphite blue cast enamel")],
    finishesNoLongerUsed=sorted(set(old["finishesUsed"]) - set(ch["finishesUsed"])),
    finishesNewlyUsed=sorted(set(ch["finishesUsed"]) - set(old["finishesUsed"])),
    geometryChanged=["sun visor panel: backing board, four pads, bound edge (was one slab)",
                     "deviation card holder: card set back inside a raised rim",
                     "deck seam strips: 0.45 cm high, 39.5 degree hard chamfer, larger screw heads",
                     "box-projected UV layer on every new part"],
    existingObjectsChanged=ch["retainedGeometry"]["changed"],
    existingObjectsCompared=ch["retainedGeometry"]["objectsCompared"], materialSlotEdits={},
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
               scope=ck["scope"]),
    cameras=sorted(cams["frames"]),
    deployedVisorStudy=(dict(file="deployed/deployed.json", savedIntoScene=False, chosen=study["chosen"])
                        if study else None),
    renders="author CPU offline previews (Blender Cycles, CPU, 48 samples, denoised); not client frames. The offline "
            "deck is dark and the area under the canopy is brighter than in the client, the opposite of the client.",
    knownDefects=[
        "Nothing here was run in Unreal: none of the five reworks has client evidence yet.",
        "Seam strips: the stock deck has a dark base colour yet reads light grey in the client, so whether the "
        "aluminium strip ends up brighter than the deck there is unproven.",
        "Sun visor face uses the headliner cloth, not a seat/headrest fabric as the order worded it, because that "
        "family is darker than the R30 face; the seat family is used for the bound edge only.",
        "Deviation card: rag paper is only slightly darker than the ivory it replaces (0.62 against 0.67 base "
        "luminance); the raised rim is what should take it down, unverified in the client.",
        "Self-check tests triangle-triangle intersection and a lap chain only: containment, penetration depth and "
        "structure are not tested.",
        "Compass, map light and both grab handles still remove 1.0-1.3 % of directions through the outer windscreen "
        "lights (none in the centre light, none through either side window, none to any display).",
        "Tie-down rings and the lift ring are unchanged: surface mounted, 0.71 / 0.69 cm above the deck.",
        "Sun visor is delivered stowed only; the deployed pose is an author-side study outside the scene.",
        "Deployed study: the 8.39 cm arms put the panel across 18.9-36.5 deg elevation from the pilot eye; it leaves "
        "about 3 deg open under the canopy and cannot reach below 19 deg. Arm length was not changed.",
        "Sun visor clips and pull tab (field-grey stoved enamel) show a white specular highlight in the offline "
        "visor and visor-edge frames; the R30 arm tips went white in the client the same way, so this may recur.",
        "Deviation card reads mid grey, not paper, in the offline compass frame because it is backlit there.",
        "Bow grab-handle bar is still 1.6 cm thick and projects 5.6 cm into the cab.",
        "The new UV layer is a plain box projection; whether the install pipeline uses it is unknown.",
        "Compass card, deviation card and data plate are blank pending school order 027."],
)
(P / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
print("receipt ok", sha[:12])
