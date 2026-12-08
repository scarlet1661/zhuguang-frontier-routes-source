# ART-FUT-DETAIL-01 cockpit equipment kit, batch 0 (Claude): read-only inventory of the K-01 cockpit devices (screen housings and mounts,
# joystick, throttle, switch panel, controller bases, buttons, knobs). Pure numpy on the raw source FBX + import manifest + runtime bindings;
# nothing is imported into Unreal or written outside <out dir>.
# Per part: source node, true size (oriented box along the part's own axes, since the screens are tilted), triangles, material slot and its
# Industrial Finish parameters, and its relations:
#   - contacts: neighbour parts within 1 cm (mesh distance) and the share of its vertices inside each neighbour (embedded in the desk, ...)
#   - runtime text surfaces (display active areas): rays eye -> 15 x 9 points of each active rectangle; a part hit first occludes it;
#     a part within 3 cm of the rectangle frames it
#   - interaction: segment eye -> bridge point; runtime pivots / items that reference the part (none means no runtime motion today)
#   - collision: overlap with the four cockpit contact boxes
# Class A = static, off every boundary: can be detailed now. Class B = on a boundary that Codex has not frozen (active area / glass,
# operation travel and pivots, interaction rays, collision, new cable routing): plan only until Codex gives the constraint.
# Usage: python inventory_kit.py <Starship-Unreal-Lab dir> <r3 source dir (fbx_raw.py)> <out dir>
import sys, os, json, math, csv
import numpy as np
LAB, FBXRAW, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
SD = os.path.join(LAB, "SourceData")
MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8"))
PARTS = {p["id"]: p for p in MAN["parts"]}; MATS = {m["id"]: m for m in MAN["materials"]}
BIND = json.load(open(os.path.join(SD, "runtime-cabin-bindings.json"), encoding="utf-8"))
EYE = np.array([725.0, 0.0, 187.0]); BRIDGE = np.array([835.0, 126.0, 131.0]); SEAT = np.array([660.0, 0.0, 136.0])
CONTACT = {"contact_0188": ([809.0, -67.5, 1.5], [881.0, 67.5, 26.5]), "contact_0189": ([833.5, -54.0, 15.0], [880.5, 54.0, 85.0]),
           "contact_0192": ([757.5, -182.5, 82.5], [862.5, -77.5, 105.5]), "contact_0194": ([757.5, 77.5, 82.5], [862.5, 182.5, 105.5])}
# ---- scope: devices of the request, by group, with the role read from geometry and position (moving = has an operating motion in a real cockpit)
G = {}
def grp(name, rows):
    for pid, role, moving in rows: G[pid] = {"group": name, "role": role, "moving": moving}
grp("主屏组 Node_0078", [("part_00079", "屏幕后壳", False), ("part_00080", "屏幕前框（显示框）", False), ("part_00081", "左侧安装条 / 把手", False),
    ("part_00084", "右侧安装条 / 把手", False), ("part_00082", "左下紧固件", False), ("part_00083", "左上紧固件", False), ("part_00085", "右下紧固件", False),
    ("part_00086", "右上紧固件", False), ("part_00087", "遮光罩", False), ("part_00088", "运行时文字面 instrument0（不改）", False)])
grp("左屏组 Node_0120", [("part_00112", "屏幕后壳", False), ("part_00113", "屏幕前框（显示框）", False), ("part_00114", "左侧安装条 / 把手", False),
    ("part_00117", "右侧安装条 / 把手", False), ("part_00115", "紧固件", False), ("part_00116", "紧固件", False), ("part_00118", "紧固件", False),
    ("part_00119", "紧固件", False), ("part_00120", "遮光罩", False), ("part_00121", "运行时文字面 instrument1（不改）", False)])
grp("右翼摇杆", [("part_00133", "底板", False), ("part_00134", "底座罩", False), ("part_00135", "防尘套环 1", True), ("part_00136", "防尘套环 2", True),
    ("part_00137", "防尘套环 3", True), ("part_00138", "握把", True), ("part_00139", "握把顶盖", True), ("part_01253", "顶部按钮", True),
    ("part_01252", "握把侧件", True), ("part_01254", "扳机", True)])
grp("左翼油门", [("part_00140", "底板", False), ("part_00141", "滑槽盖板", False), ("part_00142", "手柄", True), ("part_01255", "导轨（左）", False),
    ("part_01261", "导轨（右）", False), ("part_01267", "推杆", True)] + [("part_%05d" % i, "刻度线", False) for i in list(range(1256, 1261)) + list(range(1262, 1267))]
    + [("part_%05d" % i, "手柄防滑肋", True) for i in range(1268, 1273)])
grp("中央开关面板", [("part_00143", "开关面板条", False)] + [(p, "开关底座", False) for p in ("part_01273", "part_01277", "part_01281")]
    + [(p, "拨杆", True) for p in ("part_01274", "part_01278", "part_01282")]
    + [(p, "护杆", False) for p in ("part_01275", "part_01276", "part_01279", "part_01280", "part_01283", "part_01284")])
grp("右翼条形键", [("part_%05d" % i, "条形键 / 铭牌（形状待查）", True) for i in range(1216, 1222)])
grp("按钮", [("part_%05d" % i, "按钮帽", True) for i in list(range(90, 94)) + list(range(101, 105))])
grp("旋钮", [(p, "旋钮（含底座）", True) for p in ("part_01192", "part_01194", "part_01196", "part_01207", "part_01209", "part_01211")]
    + [(p, "旋钮指示线", True) for p in ("part_01193", "part_01195", "part_01197", "part_01208", "part_01210", "part_01212")])
# ---- geometry (UE cm: file metres x (100, -100, 100) + manifest origin, as in build_shell's context parts)
CACHE = {}
def mesh(pid):
    if pid not in CACHE:
        p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid)
        V = np.array(m["vertices"], float) * [100, -100, 100] + p["origin"]; T = np.array(m["polygons"], int)
        assert T.shape[1] == 3; CACHE[pid] = (V, T)
    return CACHE[pid]
def obb(V):
    c = V.mean(0); u, s, vt = np.linalg.svd(V - c, full_matrices=False); L = (V - c) @ vt.T
    ext = L.max(0) - L.min(0); order = np.argsort(-ext); return ext[order], vt[order]
def closest_on_tris(P, T):
    A, Bv, C = T[None, :, 0], T[None, :, 1], T[None, :, 2]; p = P[:, None, :]
    ab, ac, ap = Bv - A, C - A, p - A; d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1)
    bp = p - Bv; d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1); cp = p - C; d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = va + vb + vc; den = np.where(np.abs(den) < 1e-30, 1e-30, den); v = vb / den; w = vc / den
    q = A + ab * v[..., None] + ac * w[..., None]
    def safe(n, d): return np.where(np.abs(d) < 1e-30, 0, n / np.where(np.abs(d) < 1e-30, 1, d))
    for mask, val in (((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), Bv + (C - Bv) * safe(d4 - d3, (d4 - d3) + (d5 - d6))[..., None]),
                      ((vb <= 0) & (d2 >= 0) & (d6 <= 0), A + ac * safe(d2, d2 - d6)[..., None]), ((vc <= 0) & (d1 >= 0) & (d3 <= 0), A + ab * safe(d1, d1 - d3)[..., None]),
                      ((d6 >= 0) & (d5 <= d6), np.broadcast_to(C, q.shape)), ((d3 >= 0) & (d4 <= d3), np.broadcast_to(Bv, q.shape)), ((d1 <= 0) & (d2 <= 0), np.broadcast_to(A, q.shape))):
        q = np.where(mask[..., None], val, q)
    return np.linalg.norm(q - p, axis=2).min(1)
def winding(P, T):
    a, b, c = (T[None, :, k, :] - P[:, None, :] for k in range(3)); la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
    det = np.einsum("ijk,ijk->ij", a, np.cross(b, c)); div = la * lb * lc + np.einsum("ijk,ijk->ij", a, b) * lc + np.einsum("ijk,ijk->ij", b, c) * la + np.einsum("ijk,ijk->ij", c, a) * lb
    return (2 * np.arctan2(det, div)).sum(1) / (4 * math.pi)
def seg_hits(o, d, TR):                                     # Moller-Trumbore, t in (0, 1) along o + t d, returns smallest t or inf
    e1, e2 = TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]; pv = np.cross(d, e2); det = (e1 * pv).sum(1); ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - TR[:, 0]; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv * d[None]).sum(1) * inv
    t = (e2 * qv).sum(1) * inv; hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6) & (t < 1 - 1e-6); return t[hit].min() if hit.any() else np.inf
# ---- neighbours: every imported part near the cockpit devices (desk, inserts, other devices)
REGION = [pid for pid, p in PARTS.items() if p["boundsMax"][0] >= 700 and p["boundsMin"][0] <= 900 and abs(p["boundsMin"][1] + p["boundsMax"][1]) / 2 <= 240 and p["boundsMax"][2] >= -5 and p["boundsMin"][2] <= 200 and p["triangles"] <= 2000]
def aabb_gap(a, b): return max(max(a["boundsMin"][i] - b["boundsMax"][i], b["boundsMin"][i] - a["boundsMax"][i], 0) for i in range(3))
# ---- active areas from the runtime bindings
TEXTS = {t["key"]: t for t in BIND["texts"] if t["key"] in ("instrument0", "instrument1")}
def rect_points(t, nu=15, nv=9):
    n = np.array(t["normal"]); up = np.array(t["up"]); right = np.cross(up, n); right /= np.linalg.norm(right); c = np.array(t["position"])
    return np.array([c + right * (i / (nu - 1) - .5) * t["width"] + up * (j / (nv - 1) - .5) * t["height"] for i in range(nu) for j in range(nv)])
RECT = {k: rect_points(t) for k, t in TEXTS.items()}
rows = []
allTR = {pid: mesh(pid)[0][mesh(pid)[1]] for pid in set(REGION) | set(G)}
first_hit = {k: {} for k in RECT}
for k, pts in RECT.items():                                 # which part is hit first on each eye -> active-area ray
    for P in pts:
        d = P - EYE; best = (np.inf, None)
        for pid, TR in allTR.items():
            if PARTS[pid]["sourcePath"].endswith(TEXTS[k]["path"].split("/")[-1]): continue
            t = seg_hits(EYE, d * 0.999, TR)
            if t < best[0]: best = (t, pid)
        if best[1]: first_hit[k][best[1]] = first_hit[k].get(best[1], 0) + 1
bridge_hits = sorted(pid for pid, TR in allTR.items() if np.isfinite(seg_hits(EYE, BRIDGE - EYE, TR)))
piv_paths = {p["path"] for p in BIND["pivots"]} | {i.get("path", "") for i in BIND["items"]}
for pid, info in G.items():
    p = PARTS[pid]; V, T = mesh(pid); TR = V[T]; ext, axes = obb(V); m = MATS[p["slots"][0]]
    err = float(np.abs(V.min(0) - p["boundsMin"]).max())
    nb = []
    for q in REGION:
        if q == pid or aabb_gap(p, PARTS[q]) > 1.0: continue
        Vq, Tq = mesh(q); d = min(float(closest_on_tris(V, Vq[Tq]).min()), float(closest_on_tris(Vq, TR).min()))
        if d > 1.0: continue
        inside = float((np.abs(winding(V, Vq[Tq])) > 0.5).mean()) if len(Tq) >= 12 else 0.0     # |w|: the y flip reverses orientation
        nb.append({"part": q, "name": PARTS[q]["name"], "minDistCm": round(d, 3), "verticesInsideShare": round(inside, 3)})
    nb.sort(key=lambda x: (-x["verticesInsideShare"], x["minDistCm"]))
    occl = {k: first_hit[k].get(pid, 0) for k in RECT}
    near_rect = {k: round(float(closest_on_tris(V, mesh([q for q in PARTS if PARTS[q]["sourcePath"].endswith(TEXTS[k]["path"].split("/")[-1])][0])[0][mesh([q for q in PARTS if PARTS[q]["sourcePath"].endswith(TEXTS[k]["path"].split("/")[-1])][0])[1]]).min()), 2) for k in RECT}
    coll = [c for c, (lo, hi) in CONTACT.items() if all(p["boundsMin"][i] <= hi[i] and p["boundsMax"][i] >= lo[i] for i in range(3))]
    reasons = []
    if info["role"].startswith("运行时文字面"): reasons.append("运行时显示面本身，不改")
    if info["moving"]: reasons.append("操作件：行程 / 轴心 / 按下反馈未定（INTERFACES #6）")
    if any(occl.values()): reasons.append("从眼点看挡住显示有效区域的射线 %s" % {k: v for k, v in occl.items() if v})
    if any(v <= 3.0 for v in near_rect.values()) and not info["role"].startswith("运行时"): reasons.append("与显示有效区域相距 ≤3 cm（显示框 / 玻璃层，INTERFACES #4）")
    if pid in bridge_hits: reasons.append("挡住眼点→bridge 交互射线")
    if coll: reasons.append("与碰撞盒 %s 重叠（只作提示：渲染网格不带碰撞）" % coll)
    cls = "B" if [r for r in reasons if not r.startswith("与碰撞盒")] else "A"
    rows.append({"part": pid, "name": p["name"], "sourcePath": p["sourcePath"], "group": info["group"], "role": info["role"], "moving": info["moving"], "fbx": p["fbx"],
                 "boundsMinCm": [round(x, 2) for x in p["boundsMin"]], "boundsMaxCm": [round(x, 2) for x in p["boundsMax"]], "boundsErrorCm": round(err, 4),
                 "obbSizeCm": [round(float(x), 2) for x in ext], "obbAxes": [[round(float(y), 3) for y in a] for a in axes], "triangles": len(T),
                 "slot": p["slots"][0], "material": {k: (round(m[k], 3) if isinstance(m[k], float) else m[k]) for k in ("name", "metallic", "roughness", "broad", "stain", "roughVariation")} | {"color": [round(m["color"][c], 3) for c in "rgb"]},
                 "eyeDistanceCm": round(float(np.linalg.norm(V.mean(0) - EYE)), 1), "neighbours": nb[:8], "occludesActiveAreaRays": occl, "distanceToActiveAreaCm": near_rect,
                 "bridgeRayHit": pid in bridge_hits, "runtimePivotOrItem": p["sourcePath"] in piv_paths, "contactBoxOverlap": coll, "class": cls, "reasons": reasons})
    print("%-11s %-20s %-18s obb %-22s tris %3d %s cls %s %s" % (pid, p["name"], info["role"][:16], [round(float(x), 1) for x in ext], len(T), p["slots"][0], cls, "; ".join(reasons)[:90]), flush=True)
res = {"method": __doc__ if __doc__ else "see header", "eye": EYE.tolist(), "bridge": BRIDGE.tolist(), "activeAreas": {k: {x: TEXTS[k][x] for x in ("path", "position", "normal", "up", "width", "height")} for k in TEXTS},
       "activeAreaFirstHits": {k: {pid: n for pid, n in sorted(v.items(), key=lambda x: -x[1])} for k, v in first_hit.items()}, "bridgeRayHits": bridge_hits,
       "runtimeBindingsReferencingDevices": sorted(r["part"] for r in rows if r["runtimePivotOrItem"]), "cablesInSource": [], "parts": rows}
json.dump(res, open(os.path.join(OUT, "inventory.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
with open(os.path.join(OUT, "inventory.csv"), "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.writer(fh); w.writerow(["part", "name", "sourcePath", "group", "role", "moving", "obbSizeCm", "triangles", "slot", "colorRGB", "metallic", "roughness", "contacts (inside share / min cm)", "class", "reasons"])
    for r in rows: w.writerow([r["part"], r["name"], r["sourcePath"], r["group"], r["role"], r["moving"], " x ".join(str(x) for x in r["obbSizeCm"]), r["triangles"], r["slot"],
                               " ".join(str(x) for x in r["material"]["color"]), r["material"]["metallic"], r["material"]["roughness"],
                               "; ".join("%s %s/%s" % (n["name"], n["verticesInsideShare"], n["minDistCm"]) for n in r["neighbours"][:4]), r["class"], " | ".join(r["reasons"])])
print("INVENTORY_OK parts", len(rows), "classA", sum(r["class"] == "A" for r in rows), "classB", sum(r["class"] == "B" for r in rows), "activeAreaFirstHits", res["activeAreaFirstHits"], "bridgeRayHits", bridge_hits)
