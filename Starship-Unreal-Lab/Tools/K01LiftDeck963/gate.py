"""Check the separate inboard gate for a hypothetical full-width unit at the ordinary stack height."""
import json
from pathlib import Path
import numpy as np

lab=Path(__file__).resolve().parents[2]
out=lab/"Automation/Evidence/K01LiftDeck963"
read=lambda p:json.loads(p.read_bytes())
src=read(lab/"SourceData/import-manifest.json")
left,right=[next(x for x in src["colliders"] if x["id"]==id) for id in ("contact_0081","contact_0082")]
stack=read(out.parent/"K01LiftDeck961/rail-load-clearance.json")["fullStackHeightAbovePalletCm"]
# Inboard leg of the real transfer is level. The cargo origin rides on the rover
# at 12 cm above the support plane. As its front leaves the deck the origin then
# follows the hold floor, exactly as in the existing K-01 loading presentation.
t=np.linspace(6.1,7.4,2601)
y=np.interp(t,[6.1,6.7,7.4],[644,644,455])
lift=130*np.minimum(np.clip((t-6.1)/.55,0,1),np.clip((7.95-t)/.55,0,1))
edges=right["boundsMin"],right["boundsMax"]
encounter=(y-82<=edges[1][1]) & (y+82>=edges[0][1])
gate_z=edges[0][2]+lift
top=stack+12+(y>=562)
over=np.maximum(0,top[encounter]-gate_z[encounter])
assert over.max()>0 and np.allclose(lift[encounter],130)
gap=right["boundsMin"][0]-left["boundsMax"][0]
notes=dict(testEnvelopeCm=[190,164],ordinaryLoadedOriginAboveFloorCm=12,
    maxCargoHeightAboveOriginCm=stack,gateOpenBetweenSidesCm=round(gap,3),
    widestStackInwardOverlapEachSideCm=(190-gap)/2,overlapHeightMaxCm=float(over.max()),
    gateSidesBottomOpenZcm=float(gate_z[encounter].min()),
    horizontalBeamBottomOpenZcm=src["colliders"][[c["id"] for c in src["colliders"]].index("contact_0079")]["boundsMin"][2]+130,
    method="Axis-aligned rectangular envelope, inboard transfer sampled every 0.5 ms. This is not a new playable cargo type.")
(out/"wide-load-gate.json").write_text(json.dumps(notes,indent=2))
