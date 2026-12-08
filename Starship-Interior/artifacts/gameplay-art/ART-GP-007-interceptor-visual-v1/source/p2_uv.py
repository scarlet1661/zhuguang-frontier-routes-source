# ART-GP-007-P2 (Claude): UV atlas for all three LODs from the P1 polygons (pure numpy).  Charts = P1 polygons grown by adjacency
# (same shell, same slot class, normal within 18 deg of the seed), projected orthographically onto the chart plane at true scale, so
# texel density is uniform and every LOD face maps through the chart of its P1 polygon ('p2_base'); bevel faces fold into the chart
# of their closest-normal original face.  Port-side mirror twins (drive_l, cooling_l, weapon_door_l, pylon_l, barrel_l) reuse the
# starboard charts through the y-mirror.  Density classes: exterior 1, exhaust 0.5, recess 0.4, hidden 0.08.  Shelf packing into one
# 2048 atlas with 8 px gutters; the largest density that fits is found by bisection.
# Usage: python p2_uv.py <work out dir>
import sys, os, json, math
import numpy as np
OUT = sys.argv[1]; D = np.load(os.path.join(OUT, "lods.npz"))
IDS = ["hull", "drive_l", "drive_r", "drive_main", "sensor", "power", "cooling_l", "cooling_r", "weapon_body", "weapon_barrels", "weapon_door_l", "weapon_door_r"]
SIZE, GUT, BORDER = 2048, 8, 4
SLOTS = ["M_GP007_Exterior", "M_GP007_Recess", "M_GP007_Exhaust"]; KCLS = {"exterior": 1.0, "exhaust": 0.5, "recess": 0.4, "hidden": 0.08}
MIRROR_COMP = {"drive_l": "drive_r", "cooling_l": "cooling_r", "weapon_door_l": "weapon_door_r"}
def polys(cid, lod):
    k = "%s_L%d" % (cid, lod); ls, lt, lv = D[k + "_ls"], D[k + "_lt"], D[k + "_lv"]; return [lv[s:s + t] for s, t in zip(ls, lt)], D[k + "_V"]
def newell(P):
    n = np.zeros(3)
    for i in range(len(P)): a, b = P[i], P[(i + 1) % len(P)]; n += [(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])]
    return n
# ---------------------------------------------------------------- base faces (= LOD2 polygons) and their slot class
BF = {}
for cid in IDS:
    PL, V = polys(cid, 2); k = "%s_L2" % cid; assert (D[k + "_base"] == np.arange(len(PL))).all()
    role, hid, shell = D[k + "_role"], D[k + "_hidden"], D[k + "_shell"]; F = []
    nv = {s: len(np.unique(np.concatenate([PL[i] for i in range(len(PL)) if shell[i] == s]))) for s in np.unique(shell)}
    for i, p in enumerate(PL):
        P = V[p]; n = newell(P); a = np.linalg.norm(n) / 2; n = n / np.linalg.norm(n); c = P.mean(0)
        if role[i] == 2 and cid in ("drive_l", "drive_r") or (role[i] == 2 and cid == "drive_main" and c[0] < -480): cls = "exhaust"
        elif role[i] == 2 and cid in ("weapon_body", "weapon_door_l", "weapon_door_r", "drive_main"): cls = "recess"
        else: cls = "exterior"
        F.append({"verts": p, "n": n, "area": a, "c": c, "cls": cls, "hidden": bool(hid[i]), "shell": int(shell[i]), "shellVerts": nv[shell[i]]})
    BF[cid] = F
def slot_of(f): return {"exterior": 0, "recess": 1, "exhaust": 2}[f["cls"]]
# ---------------------------------------------------------------- mirror twins: port face -> (starboard component, face)
MIR = {}
def match(src_cid, src_ids, dst_cid, dst_ids):
    for i in src_ids:
        f = BF[src_cid][i]; c = f["c"] * [1, -1, 1]; n = f["n"] * [1, -1, 1]
        best = [j for j in dst_ids if np.linalg.norm(BF[dst_cid][j]["c"] - c) < .05 and BF[dst_cid][j]["n"] @ n > .9999]
        assert len(best) == 1, (src_cid, i, len(best)); MIR[(src_cid, i)] = (dst_cid, best[0])
for a, b in MIRROR_COMP.items(): match(a, range(len(BF[a])), b, range(len(BF[b])))
for cid, nverts in (("hull", 16), ("weapon_barrels", 24)):             # pylons / barrels: port shell -> starboard shell (Blender +Y = port)
    sh = sorted({f["shell"] for f in BF[cid] if f["shellVerts"] == nverts}, key=lambda s: np.mean([f["c"][1] for f in BF[cid] if f["shell"] == s]))
    stb, prt = sh[0], sh[-1]; match(cid, [i for i, f in enumerate(BF[cid]) if f["shell"] == prt], cid, [i for i, f in enumerate(BF[cid]) if f["shell"] == stb])
# ---------------------------------------------------------------- charts by region growing on the base faces
CH, CHART_OF = [], {}
COS = math.cos(math.radians(18.0))
for cid in IDS:
    if cid in MIRROR_COMP: continue
    F = BF[cid]; PL, _ = polys(cid, 2); edges = {}
    for i, p in enumerate(PL):
        for a, b in zip(p, np.roll(p, -1)): edges.setdefault((min(a, b), max(a, b)), []).append(i)
    adj = {i: set() for i in range(len(F))}
    for fs in edges.values():
        for x in fs:
            adj[x].update(y for y in fs if y != x)
    for s in sorted(range(len(F)), key=lambda i: -F[i]["area"]):
        if (cid, s) in CHART_OF or (cid, s) in MIR: continue
        cl = (F[s]["cls"], F[s]["hidden"], F[s]["shell"]); cid_ = len(CH); members, st = [s], [s]; CHART_OF[(cid, s)] = cid_
        while st:
            x = st.pop()
            for y in adj[x]:
                if (cid, y) in CHART_OF or (cid, y) in MIR: continue
                if (F[y]["cls"], F[y]["hidden"], F[y]["shell"]) != cl or F[y]["n"] @ F[s]["n"] < COS: continue
                CHART_OF[(cid, y)] = cid_; members.append(y); st.append(y)
        N = sum(F[m]["n"] * F[m]["area"] for m in members); N /= np.linalg.norm(N)
        Uax = np.array([1.0, 0, 0]) if abs(N[0]) < .85 else np.array([0, 1.0, 0]); Uax = Uax - (Uax @ N) * N; Uax /= np.linalg.norm(Uax); Vax = np.cross(N, Uax)
        CH.append({"id": cid_, "component": cid, "faces": members, "cls": "hidden" if F[s]["hidden"] else F[s]["cls"], "N": N, "U": Uax, "V": Vax, "pts": []})
def chart_and_point(cid, b, P):
    if (cid, b) in MIR: c2, b2 = MIR[(cid, b)]; return CH[CHART_OF[(c2, b2)]], P * [1, -1, 1]
    return CH[CHART_OF[(cid, b)]], P
LOOP = {}
for cid in IDS:
    for lod in range(3):
        PL, V = polys(cid, lod); base = D["%s_L%d_base" % (cid, lod)]; rec = []
        for i, p in enumerate(PL):
            ch, P = chart_and_point(cid, int(base[i]), V[p]); q = np.stack([P @ ch["U"], P @ ch["V"]], 1); ch["pts"].append(q); rec.append((ch["id"], q))
        LOOP[(cid, lod)] = rec
for ch in CH:
    Q = np.vstack(ch["pts"]); ch["min"], ch["max"] = Q.min(0), Q.max(0); ch["k"] = KCLS[ch["cls"]]; del ch["pts"]
def pack(s):
    R = []
    for ch in CH:
        w, h = (ch["max"] - ch["min"]) * s * ch["k"]; rot = h > w; R.append((ch["id"], (h, w) if rot else (w, h), rot))
    R.sort(key=lambda r: -r[1][1]); x, y, sh, place = BORDER, BORDER, 0, {}
    for i, (w, h), rot in R:
        w, h = math.ceil(w) + GUT, math.ceil(h) + GUT
        if x + w > SIZE - BORDER: x, y, sh = BORDER, y + sh, 0
        if x + w > SIZE - BORDER or y + h > SIZE - BORDER: return None
        place[i] = (x, y, rot); x += w; sh = max(sh, h)
    return place
lo, hi = 0.1, 10.0
for _ in range(40):
    mid = (lo + hi) / 2
    if pack(mid): lo = mid
    else: hi = mid
S = lo * 0.995; PLACE = pack(S); assert PLACE
def to_uv(ch, q):
    x0, y0, rot = PLACE[ch["id"]]; d = (q - ch["min"]) * S * ch["k"] + GUT / 2
    if rot: d = np.stack([(ch["max"][1] - ch["min"][1]) * S * ch["k"] - (q[:, 1] - ch["min"][1]) * S * ch["k"] + GUT / 2, d[:, 0]], 1)
    return (np.array([x0, y0]) + d) / SIZE
OUTD, used = {}, 0.0
for cid in IDS:
    for lod in range(3):
        k = "%s_L%d" % (cid, lod); uv = np.zeros((len(D[k + "_lv"]), 2)); ls = D[k + "_ls"]; slots = np.zeros(len(ls), np.int64); chs = np.zeros(len(ls), np.int64)
        base = D[k + "_base"]; mir = np.zeros(len(ls), np.int64)
        for i, (chid, q) in enumerate(LOOP[(cid, lod)]):
            uv[ls[i]:ls[i] + len(q)] = to_uv(CH[chid], q); chs[i] = chid
            b = int(base[i]); mir[i] = int((cid, b) in MIR); f = BF[MIR[(cid, b)][0]][MIR[(cid, b)][1]] if (cid, b) in MIR else BF[cid][b]; slots[i] = slot_of(f)
        assert uv.min() >= 0 and uv.max() <= 1, (k, uv.min(), uv.max())
        OUTD[k + "_uv"] = uv; OUTD[k + "_slot"] = slots; OUTD[k + "_chart"] = chs; OUTD[k + "_mirror"] = mir
for ch in CH: w, h = (ch["max"] - ch["min"]) * S * ch["k"]; used += w * h
np.savez(os.path.join(OUT, "uvs.npz"), **OUTD)
REP = {"atlas": SIZE, "gutterPx": GUT, "exteriorPxPerCm": round(S, 4), "exteriorPxPerM": round(S * 100, 1), "classDensityFactor": KCLS, "charts": len(CH),
       "chartAreaFraction": round(used / SIZE ** 2, 4), "slots": SLOTS, "mirrorSharedFaces": len(MIR),
       "chartsByClass": {c: sum(1 for ch in CH if ch["cls"] == c) for c in KCLS},
       "chartTable": [{"id": ch["id"], "component": ch["component"], "class": ch["cls"], "faces": [int(x) for x in ch["faces"]], "rectPx": [int(PLACE[ch["id"]][0]), int(PLACE[ch["id"]][1])],
                       "rotated": bool(PLACE[ch["id"]][2]), "sizeCm": [round(float(x), 2) for x in ch["max"] - ch["min"]], "normal": [round(float(x), 4) for x in ch["N"]]} for ch in CH]}
json.dump(REP, open(os.path.join(OUT, "uv-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("P2_UV_OK charts", len(CH), "px/m", REP["exteriorPxPerM"], "area", REP["chartAreaFraction"], "mirror faces", len(MIR), flush=True)
