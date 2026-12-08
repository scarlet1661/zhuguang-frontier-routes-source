# Cargo-label mounting-face PROPOSAL (Claude, for Codex to freeze; not a delivery). Read-only measurement of the runtime cargo
# cases from Starship-Unreal-Lab/SourceData/runtime-cargo-bindings.json (CasePrototypes/*, UE cm, case-local: X depth, Y width,
# Z up from the case floor) and material colours from SourceData/RuntimeCargo/ship.json. Writes the faces each case shows, the
# parts already on them, the free zones, and three candidate label rectangles with their clearances.
# Face coordinates: u = horizontal across the face (cm, 0 = face centre), v = height above the case floor (cm).
#   aisle face  = case-local +-Y face (normal +-UE Y). In the hold the berths sit at UE Y +-222 and this face looks into the aisle;
#                 the Unity build put its "货物 / 1 U" text label here (dark plate, cmat_0001).
#   end face    = case-local +-X face (normal +-UE X). In the hold it meets the neighbouring row; on the lift / rover it faces the
#                 port walkway (UE +X side).
# Usage: python measure_crates.py <out json>
import json, sys, os
LAB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "Starship-Unreal-Lab")
B = json.load(open(os.path.join(LAB, "SourceData", "runtime-cargo-bindings.json"), encoding="utf-8"))
S = json.load(open(os.path.join(LAB, "SourceData", "RuntimeCargo", "ship.json"), encoding="utf-8"))
MAT = {m["id"]: {"name": m["name"], "rgb": [round(m["color"][c], 4) for c in "rgb"], "metallic": round(m.get("metallic", 0), 2), "roughness": round(m.get("roughness", .5), 2)} for m in S["materials"]}
ROLE = {"cmat_0000": "steel rim", "cmat_0001": "dark label plate (Unity text '货物 / 1 U' sat here)", "cmat_0002": "case body (supplies / trade)",
        "cmat_0003": "amber tag", "cmat_0004": "securing strap", "cmat_0005": "case body (equipment)", "cmat_0006": "case body (medical)"}
protos = {}
for m in B["models"]:
    sp = m["sourcePath"]
    if not sp.startswith("CasePrototypes/"): continue
    name = sp.split("/")[1]
    protos.setdefault(name, []).append({"part": sp.split("/")[2], "slot": m["slots"][0], "min": [round(v, 2) for v in m["boundsMin"]], "max": [round(v, 2) for v in m["boundsMax"]]})
pallet = [{"id": m["id"], "min": [round(v, 2) for v in m["boundsMin"]], "max": [round(v, 2) for v in m["boundsMax"]], "slot": m["slots"][0]}
          for m in B["models"] if m["id"] in ("cpart_00002", "cpart_00003", "cpart_00004", "cpart_00005")]
def face_items(parts, axis, side, body):
    """Parts lying on the given face (axis 1 = Y aisle face, 0 = X end face), as (u0,u1,v0,v1) rectangles."""
    other = 0 if axis == 1 else 1; out = []
    for p in parts:
        if p["part"] == "Package00": continue
        lo, hi = p["min"], p["max"]
        on = (hi[axis] >= body[1][axis] - .05) if side > 0 else (lo[axis] <= body[0][axis] + .05)
        if not on: continue
        out.append({"part": p["part"], "role": ROLE.get(p["slot"], p["slot"]), "u": [lo[other], hi[other]], "v": [lo[2], hi[2]],
                    "proud_cm": round((hi[axis] - body[1][axis]) if side > 0 else (body[0][axis] - lo[axis]), 2)})
    return out
def rect_clear(r, items):
    """Smallest gap (cm) between rectangle r and any item rectangle on the same face (negative = overlap)."""
    g = 1e9
    for it in items:
        du = max(it["u"][0] - r["u"][1], r["u"][0] - it["u"][1]); dv = max(it["v"][0] - r["v"][1], r["v"][0] - it["v"][1])
        g = min(g, max(du, dv))
    return round(g, 2)
faces = {}
for name in ("supplies_S1_secured", "supplies_S1_loose", "equipment_L4_secured", "equipment_L4_loose"):
    parts = protos[name]; body = next(p for p in parts if p["part"] == "Package00"); bb = (body["min"], body["max"])
    W_aisle, W_end, H = bb[1][0] - bb[0][0], bb[1][1] - bb[0][1], bb[1][2] - bb[0][2]   # aisle face spans case X, end face spans case Y
    aisle, end = face_items(parts, 1, 1, bb), face_items(parts, 0, 1, bb)
    plate = next(i for i in aisle if "dark label plate" in i["role"]); tag = next(i for i in aisle if "amber tag" in i["role"])
    straps = [i for i in aisle if "strap" in i["role"] and i["v"][1] - i["v"][0] > 10]
    strap_in = min((min(abs(i["u"][0]), abs(i["u"][1])) for i in straps), default=W_aisle / 2 - 4.3)   # inner edge of the straps
    pv = (tag["v"][1] + plate["v"][0]) / 2                                                         # mid-way between tag and plate
    cand = {
        "P1_plate": {"what": "replace the existing dark plate face (Unity text label position)", "u": [-8.0, 8.0], "v": [plate["v"][0] + .25, plate["v"][1] - .25],
                     "face": "aisle (both +-Y)", "mount": "on the plate front, 0.5 mm proud of it (plate is %.2f cm proud of the body)" % plate["proud_cm"]},
        "P2_panel": {"what": "new label panel between the amber tag and the dark plate", "u": [-13.0, 13.0], "v": [round(pv - 4.5, 2), round(pv + 4.5, 2)],
                     "face": "aisle (both +-Y)", "mount": "on the case body, 0.5 mm proud"},
        "P3_end": {"what": "new label panel on the clean end face", "u": [-15.0, 15.0], "v": [round(H / 2 - 10, 2), round(H / 2 + 10, 2)],
                   "face": "end (both +-X)", "mount": "on the case body, 0.5 mm proud"}}
    for k, r in cand.items():
        items = end if r["face"].startswith("end") else aisle
        r["size_cm"] = [round(r["u"][1] - r["u"][0], 2), round(r["v"][1] - r["v"][0], 2)]
        r["minGapToExistingParts_cm"] = rect_clear(r, [i for i in items if i["role"] != ROLE["cmat_0001"]] if k == "P1_plate" else items)
        r["insideRims"] = bool(r["v"][0] >= 4.3 and r["v"][1] <= H - 4.3 + .01)
        r["insideStraps"] = bool(r["face"].startswith("end") or r["u"][1] <= strap_in)
    faces[name] = {"bodyMin": bb[0], "bodyMax": bb[1], "aisleFace_cm": [round(W_aisle, 2), round(H, 2)], "endFace_cm": [round(W_end, 2), round(H, 2)],
                   "aisleItems": aisle, "endItems": end, "strapInnerEdge_u_cm": strap_in, "candidates": cand}
lay = {"note": "FWayfarerCargo::Plan (WayfarerCargo.cpp line 29): S1 position = ((col-.5)*.575, .18+level*.535, -(row-.5)*.525) m; L4 at x 0; "
               "Unity(X,Y,Z) = UE (Z,X,Y)*100; bay homes from motion.cargoSlots (Homes = (P.X, P.Y, -P.Z))",
       "homes": [{"id": s["id"], "upper": s["upper"], "unity": s["home"]["position"]} for s in B["motion"]["cargoSlots"]],
       "caseSize_m": {"S1": [.54, .50, .50], "L4": [1.115, 1.035, .50]}}
out = {"source": {"bindings": "SourceData/runtime-cargo-bindings.json", "materials": "SourceData/RuntimeCargo/ship.json", "readOnly": True},
       "materials": {k: dict(v, role=ROLE.get(k, "")) for k, v in MAT.items() if k in ROLE}, "pallet": pallet, "prototypes": protos, "faces": faces, "layout": lay}
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for n, f in faces.items():
    print(n, "aisle", f["aisleFace_cm"], "end", f["endFace_cm"], {k: (c["size_cm"], c["v"], c["minGapToExistingParts_cm"], c["insideRims"], c["insideStraps"]) for k, c in f["candidates"].items()})
