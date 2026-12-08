# ART-GP-007 r3 (Claude, MAIN-187 item 2): keeps five things apart for the K-01 turret display candidates T1 / T2 and the TRANSIT-01 r4 pods
# (C2 preferred, A2 / A2f alternate): ring footprint in XY, contact of the DEPLOYED straight barrel, line-of-sight occlusion, stow path, heat.
#   contact   : closest pivot-to-box distance minus the deployed barrel's bounding radius sqrt(1.8^2 + 0.06^2 + 0.06^2) - only this barrel,
#               any orientation; not the mount / head / stow path / recoil / attachments / projectiles / allowed angles
#   sightline : double-sided ray / triangle hits on the current-import set (275,300 triangles,
#               reference-membership.json) and ray / box slabs on the pods; Codex's six MAIN-187 witness rays are re-run and compared, and the
#               azimuth-180 deg plane is swept every 0.5 deg of elevation - a SAMPLED plane, never a complete firing arc
#   stow / heat: undefined (r1 only drew a stowed display pose; D5 plume / thermal null) - left to Codex
# "Does not touch the barrel" is not "does not block the line of fire". No ship, pod, mount or arc is changed or frozen; stage-6 keys null.
# r3-tool-fix (MAIN-189): the hull kernel is now gp007_ray_kernel.nearest_watertight (watertight, inclusive edges, float64, no epsilon and
# no angle special case). The r3 Moller-Trumbore kernel had no barycentric tolerance: on the x = 0 shared edges the az-180 direction's
# sin(pi) ~ 1e-16 x component let T1 -29 / -27 / -26 deg slip between two Hull_SpineRail triangles onto Hull_Main (9 sweep rows). Pods and
# every classification are unchanged; only those nearest-hull distances / owners move.
# Usage: python gp007_r3_rays.py <k01_tris.npz> <k01.json> <reference-membership.json> <r2 turret-occlusion-r2.json> <TRANSIT r4 clearance-r4.json>
#                                <MAIN-187 review.json> <out dir>
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gp007_ray_kernel import Mesh, nearest_watertight
NPZ, JS, MEMB, TO2, CLR, REV, OUT = sys.argv[1:8]; os.makedirs(OUT, exist_ok=True); TBD = "待Codex工程验证"
T = np.load(NPZ)["tris"].astype(np.float64); OB = json.load(open(JS, encoding="utf-8"))["objects"]; MB = {o["referenceObject"]: o for o in json.load(open(MEMB, encoding="utf-8"))["objects"]}
OBJ = np.concatenate([np.full(o["triangles"], k) for k, o in enumerate(OB)]); cur = np.array([MB[o["name"]]["currentImportedAndBound"] for o in OB])[OBJ]
CUR, CID = T[cur], OBJ[cur]; assert len(CUR) == 275300
R2 = json.load(open(TO2, encoding="utf-8")); PIV = {k.split()[0]: (0.0, v["yM"], v["pivotZM"]) for k, v in R2["results"]["currentImportMatched"]["candidates"].items()}
CL = json.load(open(CLR, encoding="utf-8"))["candidates"]; PODS = {"A2": CL["JC-A2 低矮背脊整流罩"]["boxM"], "A2f": CL["JC-A2f 背脊贴合（不超运行时整船高度）"]["boxM"], "C2": CL["JC-C2 尾部收纳（不加长）"]["boxM"]}
RV = json.load(open(REV, encoding="utf-8")); BARREL, HALF = 1.8, .06; RB = math.sqrt(BARREL ** 2 + HALF ** 2 + HALF ** 2)
MESH = Mesh(CUR)
def direction(az, el):
    a, e = math.radians(az), math.radians(el); return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])    # az 0 = nose (+y), 90 = starboard (+x), 180 = tail (-y)
def hull_hit(o, d):
    """nearest double-sided hit t > 1e-9 on the current-import triangles (watertight kernel): (t, object name) or (None, None)"""
    t, i = nearest_watertight(MESH, o, d)
    return (None, None) if t is None else (t, OB[CID[i]]["name"])
def box_hit(o, d, b):
    lo = np.array([b["x"][0], b["y"][0], b["z"][0]]); hi = np.array([b["x"][1], b["y"][1], b["z"][1]]); t0, t1 = -np.inf, np.inf
    for k in range(3):
        if abs(d[k]) < 1e-15:
            if o[k] < lo[k] or o[k] > hi[k]: return None, None
        else:
            a, c = (lo[k] - o[k]) / d[k], (hi[k] - o[k]) / d[k]; t0, t1 = max(t0, min(a, c)), min(t1, max(a, c))
    return (float(t0), float(t1)) if t1 >= max(t0, 0) else (None, None)
def box_dist(p, b): return math.sqrt(sum(max(b[a][0] - p[i], 0, p[i] - b[a][1]) ** 2 for i, a in enumerate("xyz")))
def ray(tur, pod, az, el):
    o = np.array(PIV[tur]); d = direction(az, el); th, tobj = hull_hit(o, d); be, bx = box_hit(o, d, PODS[pod])
    new = be is not None and (th is None or th > be)
    return {"turret": tur, "pod": pod, "azimuthDeg": az, "elevationDeg": el, "hullFirstDistanceM": th, "hullFirstObject": tobj, "podEntryDistanceM": be, "podExitDistanceM": bx,
            "podIsNewFirstBlocker": bool(new), "podEntryBlenderM": None if be is None else [round(float(v), 6) for v in o + be * d]}
# ---------------------------------------------------------------- 1. Codex's six witness rays, re-run
WIT = []
for w in RV["lineOfSightExamples"]:
    r = ray(w["turret"], w["hardware"], w["azimuthDeg"], w["elevationDeg"])
    def dif(a, b): return None if a is None or b is None else abs(a - b)
    r["codex"] = {"podEntryDistanceM": w["hardwareEntryDistanceM"], "hullFirstDistanceM": w["hullFirstDistanceM"], "hullFirstObject": w["hullFirstObject"], "isNewFirstBlocker": w["hardwareIsNewFirstBlocker"]}
    r["agree"] = {"newFirstBlocker": r["podIsNewFirstBlocker"] == w["hardwareIsNewFirstBlocker"], "podEntryAbsDiffM": dif(r["podEntryDistanceM"], w["hardwareEntryDistanceM"]),
                  "hullFirstAbsDiffM": dif(r["hullFirstDistanceM"], w["hullFirstDistanceM"]), "hullObject": r["hullFirstObject"] == w["hullFirstObject"]}
    WIT.append(r); print("WIT", r["turret"], r["pod"], r["elevationDeg"], r["podIsNewFirstBlocker"], r["podEntryDistanceM"], r["hullFirstObject"], r["agree"], flush=True)
assert all(w["agree"]["newFirstBlocker"] and w["agree"]["hullObject"] and (w["agree"]["podEntryAbsDiffM"] or 0) < 1e-6 and (w["agree"]["hullFirstAbsDiffM"] or 0) < 1e-6 for w in WIT), "witness rays must reproduce"
# ---------------------------------------------------------------- 2. azimuth-180 deg plane, elevation every 0.5 deg (sampled, not an arc)
ELS = [round(-30 + .5 * i, 1) for i in range(81)]; SWEEP = {}
for tur in ("T1", "T2"):
    o = np.array(PIV[tur]); hull = {el: hull_hit(o, direction(180, el)) for el in ELS}
    for pod in PODS:
        rows = []
        for el in ELS:
            d = direction(180, el); be, bx = box_hit(o, d, PODS[pod]); th, tobj = hull[el]
            state = "podNewFirstBlocker" if be is not None and (th is None or th > be) else ("hullFirst" if th is not None else "clear")
            rows.append({"el": el, "state": state, "hullFirstDistanceM": th, "hullFirstObject": tobj, "podEntryDistanceM": be})
        band = [r["el"] for r in rows if r["state"] == "podNewFirstBlocker"]
        SWEEP["%s+%s" % (tur, pod)] = {"rows": rows, "podNewFirstBlockerElevationsDeg": band, "bandDeg": [min(band), max(band)] if band else None}
        print("SWEEP", tur, pod, SWEEP["%s+%s" % (tur, pod)]["bandDeg"], flush=True)
# ---------------------------------------------------------------- 3. the five things, kept apart
JO = R2["jointWithTransit"]; JKEY = {"A2": "JC-A2 / A2f（r4）", "A2f": "JC-A2 / A2f（r4）", "C2": "JC-C2（r4）"}; FIVE = {}
for tur in ("T1", "T2"):
    tn = next(k for k in JO if k.startswith(tur)).split(" × ")[0]
    for pod, b in PODS.items():
        j = JO["%s × %s" % (tn, JKEY[pod])]; dmin = box_dist(PIV[tur], b); sw = SWEEP["%s+%s" % (tur, pod)]
        FIVE["%s+%s" % (tur, pod)] = {
            "ringFootprintXY": {"gapM": j["ringGapXYM"], "reading": "XY projection of the 0.8 m ring only (r2)"},
            "deployedBarrelContact": {"pivotToPodM": round(dmin, 4), "barrelBoundingRadiusM": round(RB, 6), "gapM": round(dmin - RB, 4), "clear": dmin > RB,
                                      "reading": "only the supplied straight deployed barrel in any orientation - not mount, head, stow path, recoil, attachments, projectiles or allowed angles"},
            "sightline": {"azimuth180BandPodNewFirstBlockerDeg": sw["bandDeg"], "witnessRays": [w for w in WIT if w["turret"] == tur and w["pod"] == pod],
                          "reading": "sampled rays on one plane; a pod can block the line of fire even where it cannot touch the barrel" + ("" if sw["bandDeg"] else "; no new blocker found on this plane - that is NOT a full-arc result")},
            "stowPath": {"value": None, "reading": "r1 drew a stowed DISPLAY pose only; the stow motion / sweep is undefined - " + TBD},
            "heat": {"value": None, "reading": "D5 plume / thermal keep-out undefined (null); no safety distance invented - " + TBD}}
json.dump({"conceptOnly": True, "unrealVerified": False, "runtimeKeysStage6": None, "main183Changed": False, "geometry": "current-import set, 275,300 triangles (reference-membership.json)",
           "rayKernel": "watertight ray / triangle (Woop, Benthin, Wald 2013), float64, double-sided, edges and vertices inclusive, t > 1e-9; no epsilon, no angle special case (r3-tool-fix)",
           "pivotsBlenderM": PIV, "barrel": {"lengthM": BARREL, "endHalfWidthHeightM": HALF, "boundingRadiusM": RB}, "pods": PODS, "azimuthConvention": "0 = nose (+y), 90 = starboard (+x), 180 = tail (-y); elevation up positive; Blender metres",
           "witnessRays": WIT, "azimuth180Sweep": SWEEP, "fiveThings": FIVE,
           "limits": ["static rays on reference triangles, not native meshes; pod boxes exclude the closure skirts / collars", "the az-180 plane is sampled every 0.5 deg - not a firing arc",
                      "C2's two hull-first witnesses only prove those two rays; no full-angle claim", "no ship, pod, mount or arc change; C2 preferred / A2 alternate unchanged"]},
          open(os.path.join(OUT, "sightline-r3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("RAYS_OK", {k: (v["deployedBarrelContact"]["gapM"], v["sightline"]["azimuth180BandPodNewFirstBlockerDeg"]) for k, v in FIVE.items()})
