# ART-FUT-DETAIL-02 P3 / P4 (Claude): read-only inventory of the 19 control-module parts and 3 insert pads before any modelling.
# Per part from the raw batch FBX (float64, world UE cm = file x (100, -100, 100) + origin): box, height layers, bottom footprint and top
# face, the plan shape at mid height (rounded rectangle corner radius or a cylinder), the "control centre" (top-face centre for pads /
# caps, plan centroid for blocks), what it rests on (the part whose top meets its bottom inside the footprint) or sinks into, and what
# rests on it. Runtime role from SourceData/runtime-bindings.json (actor kind / mechanism / collision). Nothing is written outside <out>.
# Usage: python p34_inventory.py <Starship-Unreal-Lab dir> <fbx_raw dir> <out json>
import sys, os, json
import numpy as np
LAB, FBXRAW, OUTP = sys.argv[1:4]; sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
SD = os.path.join(LAB, "SourceData"); CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-02-cockpit-equipment.json"), encoding="utf-8"))
REF = {p["id"]: p for p in CON["referenceParts"]}; MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8")); PARTS = {p["id"]: p for p in MAN["parts"]}
MATS = {m["id"]: m for m in MAN["materials"]}; RB = json.load(open(os.path.join(SD, "runtime-bindings.json"), encoding="utf-8")); ACT = {a["actor"]: a for a in RB["actors"]}
IDS = CON["groups"]["P3_control_modules"] + CON["groups"]["P4_insert_and_connection_surfaces"]
def load(pid):
    p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid)
    return np.array(m["vertices"], float) * [100, -100, 100] + p["origin"], [list(t) for t in m["polygons"]], m
lo_all = np.min([REF[i]["boundsMin"] for i in IDS], 0) - 15; hi_all = np.max([REF[i]["boundsMax"] for i in IDS], 0) + 15
NEAR = [pid for pid, p in PARTS.items() if (np.array(p["boundsMax"]) >= lo_all).all() and (np.array(p["boundsMin"]) <= hi_all).all()
        and not p["sourcePath"].startswith(("Kestrel/ExteriorP2", "Kestrel/HullArmor", "Kestrel/Canopy", "Kestrel/CockpitLowerPressureSkin"))]
G = {pid: load(pid) for pid in set(NEAR) | set(IDS)}
def plan_shape(V):
    zmid = (V[:, 2].min() + V[:, 2].max()) / 2; band = V[np.abs(V[:, 2] - zmid) <= max(0.3, 0.2 * (V[:, 2].max() - V[:, 2].min()))]
    if len(band) < 6: band = V
    c = (band[:, :2].max(0) + band[:, :2].min(0)) / 2; h = (band[:, :2].max(0) - band[:, :2].min(0)) / 2; d = np.linalg.norm(band[:, :2] - c, axis=1)
    if abs(h[0] - h[1]) < 0.05 * max(h) and d.std() < 0.03 * d.mean(): return {"kind": "cylinder", "radiusCm": round(float(d.mean()), 3)}
    q = np.abs(band[:, :2] - c); corner = q[(q[:, 0] > h[0] - 0.02 * max(h)) | (q[:, 1] > h[1] - 0.02 * max(h))]   # points on the outline
    r = 0.0                                                   # corner radius: how far the straight sides stop before the box corner
    side_a = corner[q[(q[:, 0] > h[0] - 0.01)][:, 1].argmax()] if (q[:, 0] > h[0] - 0.01).any() else None
    ya = q[q[:, 0] > h[0] - 0.01][:, 1].max() if (q[:, 0] > h[0] - 0.01).any() else h[1]; xb = q[q[:, 1] > h[1] - 0.01][:, 0].max() if (q[:, 1] > h[1] - 0.01).any() else h[0]
    return {"kind": "rounded box", "halfXY": np.round(h, 3).tolist(), "cornerRadiusX": round(float(h[0] - xb), 3), "cornerRadiusY": round(float(h[1] - ya), 3)}
def face_at(V, z, tol=0.02):
    F = V[np.abs(V[:, 2] - z) < tol]; return {"zCm": round(float(z), 3), "minXY": np.round(F[:, :2].min(0), 3).tolist(), "maxXY": np.round(F[:, :2].max(0), 3).tolist(), "vertices": len(F)}
def xy_overlap(a0, a1, b0, b1): return float(np.prod(np.maximum(0, np.minimum(a1, b1) - np.maximum(a0, b0))))
REP = {"method": "see header", "parts": {}}
for pid in IDS:
    V, T, m = G[pid]; ref = REF[pid]; lo, hi = V.min(0), V.max(0); zs = np.unique(np.round(V[:, 2], 2))
    bot, top = face_at(V, lo[2]), face_at(V, hi[2]); mat = MATS[ref["slots"][0]]
    r = {"sourceId": ref["sourceId"], "name": ref["name"], "group": ref["group"], "sourcePath": ref["sourcePath"], "parent": ref.get("parent"), "originUeCm": ref["origin"],
         "boundsMin": np.round(lo, 3).tolist(), "boundsMax": np.round(hi, 3).tolist(), "size": np.round(hi - lo, 3).tolist(), "triangles": len(T),
         "lcl": {k: [round(float(x), 4) for x in m["lcl"].get(k, [0, 0, 0])] for k in ("Lcl Translation", "Lcl Rotation")},
         "material": {"slot": ref["slots"][0], "name": mat.get("name"), "colorSrgb": [round(mat["color"][k], 3) for k in "rgb"], "metallic": mat["metallic"], "roughness": round(mat["roughness"], 3)},
         "heightLayersCm": zs.tolist() if len(zs) <= 12 else ["%d levels" % len(zs), float(zs[0]), float(zs[-1])], "bottomFace": bot, "topFace": top, "plan": plan_shape(V),
         "originMinusBoxCentre": np.round(np.array(ref["origin"]) - (lo + hi) / 2, 3).tolist(),
         "controlCentreUeCm": np.round([(top["minXY"][0] + top["maxXY"][0]) / 2, (top["minXY"][1] + top["maxXY"][1]) / 2, hi[2]], 3).tolist(),
         "runtime": {k: ACT[pid][k] for k in ("kind", "mechanism", "collisionEnabled", "blocksPawn")} if pid in ACT else "not in runtime-bindings actors"}
    rests, sinks, carries = [], [], []
    for q in NEAR:
        if q == pid: continue
        Vq = G[q][0]; ql, qh = Vq.min(0), Vq.max(0); ov = xy_overlap(lo[:2], hi[:2], ql[:2], qh[:2])
        if ov <= 0: continue
        if abs(qh[2] - lo[2]) <= 0.3: rests.append({"on": q, "name": PARTS[q]["name"], "gapCm": round(float(lo[2] - qh[2]), 3), "overlapCm2": round(ov, 2)})
        elif ql[2] < lo[2] < qh[2] and qh[2] < hi[2]: sinks.append({"into": q, "name": PARTS[q]["name"], "depthCm": round(float(qh[2] - lo[2]), 3), "overlapCm2": round(ov, 2)})
        if abs(ql[2] - hi[2]) <= 0.3 or (lo[2] < ql[2] < hi[2] and qh[2] > hi[2]): carries.append({"part": q, "name": PARTS[q]["name"], "itsBottomCm": round(float(ql[2]), 3)})
    r.update({"restsOn": rests, "sinksInto": sinks, "carries": carries}); REP["parts"][pid] = r
    print("%-11s %-6s %-19s size %-24s z %7.2f..%7.2f plan %-60s rests %s sinks %s carries %s" % (pid, ref["sourceId"], ref["name"], r["size"], lo[2], hi[2], json.dumps(r["plan"]),
          [(x["name"], x["gapCm"]) for x in rests], [(x["name"], x["depthCm"]) for x in sinks], [x["name"] for x in carries]))
json.dump(REP, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("INVENTORY_OK", len(REP["parts"]))
