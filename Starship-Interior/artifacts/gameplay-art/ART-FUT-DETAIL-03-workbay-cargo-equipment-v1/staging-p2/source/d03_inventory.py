# ART-FUT-DETAIL-03 (Claude): read-only inventory of one contract group before any modelling. Per part from the raw batch FBX (float64,
# world UE cm = file x (100, -100, 100) + origin; checked against the contract box): box, the distinct coordinate levels per axis (the
# chamfer / step structure), the thin axis and the outline in the plane across it (rounded-rectangle corner radius), radial profile for
# round parts (outer / inner radius: solid cylinder or ring), material, runtime binding, and EVERY neighbour within 2 cm measured surface
# to surface with the DETAIL-02 relation() (embedded / face-on-face / touching / gap), plus the protected source labels lying within 2 cm
# in front of a face. Nothing is written outside <out json>.
# Usage: python d03_inventory.py <Starship-Unreal-Lab dir> <fbx_raw dir> <contract group> <out json>
import sys, os, json
import numpy as np
LAB, FBXRAW, GROUP, OUTP = sys.argv[1:5]; sys.path.insert(0, FBXRAW); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
from d03_geom import relation, cls
SD = os.path.join(LAB, "SourceData"); CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-03-workbay-cargo-equipment.json"), encoding="utf-8"))
REF = {p["id"]: p for p in CON["referenceParts"]}; MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8")); PARTS = {p["id"]: p for p in MAN["parts"]}
MATS = {m["id"]: m for m in MAN["materials"]}; IDS = CON["groups"][GROUP]; ALL = {p["id"] for p in CON["referenceParts"]}
def load(pid):
    p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid)
    return np.array(m["vertices"], float) * [100, -100, 100] + p["origin"], np.array(m["polygons"], int), m
lo_all = np.min([REF[i]["boundsMin"] for i in IDS], 0) - 2; hi_all = np.max([REF[i]["boundsMax"] for i in IDS], 0) + 2
NEAR = [q for q, p in PARTS.items() if p.get("kind") != "label" and p.get("fbx") and (np.array(p["boundsMax"]) >= lo_all).all() and (np.array(p["boundsMin"]) <= hi_all).all()]
LABELS = [p for p in CON["protectedSourceLabels"]]
G = {q: load(q) for q in set(NEAR) | set(IDS)}
def levels(x): u = np.unique(np.round(x, 3)); return u.tolist() if len(u) <= 14 else ["%d levels" % len(u), float(u[0]), float(u[-1])]
def outline(V, ax):                                          # corner radius of the outline across the thin axis ax, at the middle of ax
    a, b = [i for i in range(3) if i != ax]; mid = (V[:, ax].min() + V[:, ax].max()) / 2; band = V[np.abs(V[:, ax] - mid) <= max(0.3, 0.25 * np.ptp(V[:, ax]))]
    if len(band) < 6: band = V
    P = band[:, [a, b]]; c = (P.max(0) + P.min(0)) / 2; h = (P.max(0) - P.min(0)) / 2; q = np.abs(P - c)
    ya = q[q[:, 0] > h[0] - 0.01][:, 1].max() if (q[:, 0] > h[0] - 0.01).any() else h[1]; xb = q[q[:, 1] > h[1] - 0.01][:, 0].max() if (q[:, 1] > h[1] - 0.01).any() else h[0]
    return {"axes": "xyz"[a] + "xyz"[b], "half": np.round(h, 3).tolist(), "cornerAlong1": round(float(h[0] - xb), 3), "cornerAlong2": round(float(h[1] - ya), 3)}
def radial(V, c):                                            # round parts about a vertical axis through c
    d = np.linalg.norm(V[:, :2] - c, axis=1); return {"outerR": round(float(d.max()), 3), "innerR": round(float(d.min()), 3), "distinctR": sorted({round(float(x), 2) for x in d})[:12]}
REP = {"method": "see header", "group": GROUP, "parts": {}}
for pid in IDS:
    V, T, m = G[pid]; ref = REF[pid]; lo, hi = V.min(0), V.max(0); size = hi - lo; ax = int(np.argmin(size)); mat = MATS[ref["slots"][0]]
    r = {"sourceId": ref["sourceId"], "name": ref["name"], "sourcePath": ref["sourcePath"], "parent": ref["parent"], "originUeCm": ref["origin"],
         "boxCheckCm": round(float(max(np.abs(lo - ref["boundsMin"]).max(), np.abs(hi - ref["boundsMax"]).max())), 6), "boundsMin": np.round(lo, 3).tolist(), "boundsMax": np.round(hi, 3).tolist(),
         "size": np.round(size, 3).tolist(), "triangles": len(T), "vertices": len(V), "lcl": {k: [round(float(x), 4) for x in v] for k, v in m["lcl"].items() if k.startswith("Lcl")},
         "material": {"slot": ref["slots"][0], "colorSrgb": [round(mat["color"][k], 3) for k in "rgb"], "metallic": mat["metallic"], "roughness": round(mat["roughness"], 3), "twoSided": mat.get("twoSided")},
         "levels": {"x": levels(V[:, 0]), "y": levels(V[:, 1]), "z": levels(V[:, 2])}, "thinAxis": "xyz"[ax], "outline": outline(V, ax),
         "binding": ref.get("binding")}
    if abs(size[0] - size[1]) < 0.05 * max(size[:2]) and size[2] > 0: r["radial"] = radial(V, (lo[:2] + hi[:2]) / 2)
    nb = []
    for q in sorted(NEAR):
        if q == pid: continue
        Vq, Tq, _ = G[q]
        if (Vq.min(0) > hi + 2).any() or (Vq.max(0) < lo - 2).any(): continue
        rel = relation(V, T, Vq, Tq)
        if rel is None or rel["minDistCm"] > 2.0: continue
        nb.append({"with": q, "name": PARTS[q]["name"], "sourcePath": PARTS[q]["sourcePath"], "inWhitelist": q in ALL, "inThisGroup": q in IDS, "class": cls(rel), **rel})
    lab = []
    for L in LABELS:
        bl, bh = np.array(L["boundsMin"]), np.array(L["boundsMax"])
        if (bl <= hi + 2).all() and (bh >= lo - 2).all(): lab.append({"label": L["id"], "path": L["sourcePath"], "boundsMin": np.round(bl, 3).tolist(), "boundsMax": np.round(bh, 3).tolist()})
    r["neighbours"] = nb; r["labelsWithin2cm"] = lab; REP["parts"][pid] = r
    print("%-11s %-19s size %-22s thin %s outline %s %s" % (pid, ref["name"], r["size"], r["thinAxis"], json.dumps(r["outline"]), json.dumps(r.get("radial", ""))), flush=True)
    for n in nb: print("      %-11s %-22s %-44s %s%s" % (n["with"], n["name"], n["sourcePath"][-44:], n["kind"], "" if n["inThisGroup"] else ("  [whitelist other group]" if n["inWhitelist"] else "  [NOT whitelist]")), flush=True)
    for L in lab: print("      LABEL", L["label"], L["path"], L["boundsMin"], L["boundsMax"], flush=True)
json.dump(REP, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("D03_INVENTORY_OK", GROUP, len(REP["parts"]))
