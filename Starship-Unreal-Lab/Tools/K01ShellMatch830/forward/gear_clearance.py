"""Prove a separating slab for the fixed fairings and the two moving fore legs."""
import json
import numpy as np
from skin import HERE,LAB,source

meta=json.loads((HERE/"manifest.json").read_bytes())
key=meta["part"]
p=source.batch_models(HERE/meta["fbx"])[key]
tris=(p["V"]*[100,-100,100])[p["corners"][source.triangles(p)]]
parts=json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]
report={"mechanism":"WayfarerMechanisms.cpp::LandingPose",
        "reason":"The legs rotate about ship Y and shift vertically. The well panels translate inboard as Landing increases. The closed-panel, extended-leg stock Y bounds enclose the full motion toward the outboard shrouds."}
for side,featureid,ids,target in [
        ("starboard","starboard_gear_fairing",[2205,2206,2212,2214,2215,2216,2217,2218,2219],14),
        ("port","port_gear_fairing",[2177,2183,2184,2186,2187,2188,2189,2190,2191],14),
        ("aft-starboard","starboard_rear_gear_fairing",[2222,2223,2225,2226,2227,2228,2229,2230],5),
        ("aft-port","port_rear_gear_fairing",[2194,2195,2197,2198,2199,2200,2201,2202],5)]:
    fore={f"part_{i:05}" for i in ids}
    rows=[r for r in parts if r["id"] in fore]
    assert len(rows)==len(fore)
    outboard=max(max(abs(r["boundsMin"][1]),abs(r["boundsMax"][1])) for r in rows)
    feature=meta["features"][featureid]
    first=feature["firstTriangle"]
    face=tris[first:first+feature["triangles"]]
    inboard=float(np.abs(face[:,:,1]).min())
    assert inboard-outboard>target
    report[side]=dict(fixedFairingInboardLimitCm=inboard,gearOutboardLimitCm=outboard,
                      separatingGapCm=inboard-outboard,sourceParts=sorted(fore))
(HERE/"gear-clearance.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print(json.dumps(report))
