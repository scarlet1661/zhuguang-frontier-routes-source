# ART-GP-008-P1 (Claude): machine checks of the delivered textures, metadata and optional mesh.  Exits non-zero on any failure.
# Checks: size / channels / 8-bit, alpha range and soft edges, the >= 4 px fully transparent border of every cell, neutral RGB, straight
# (not premultiplied) alpha, RGB bled into transparent texels (no black fringe), frame order and envelope, thrust loop continuity
# (last -> first like a normal step), low tier = 2x2 premultiplied downsample of the standard tier, no wide low-level halo (bloom),
# per-frame coverage, effects.json metadata fields, cone mesh limits.  Writes <pkg>/reports/texture-check.json.
# Usage: python gp008_check.py <package or work dir containing textures/, effects.json, fbx/> <contract json>
import sys, os, json
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from g007_fbx import component, parse_fbx, find
PKG, CON = sys.argv[1], sys.argv[2]; K = json.load(open(CON, encoding="utf-8")); E = json.load(open(os.path.join(PKG, "effects.json"), encoding="utf-8"))
os.makedirs(os.path.join(PKG, "reports"), exist_ok=True); REP = {"effects": {}, "criteria": {}}; FAIL = []
def crit(name, ok, detail):
    REP["criteria"][name] = {"pass": bool(ok), "detail": detail}; print("CHECK", "PASS" if ok else "FAIL", name, flush=True)
    if not ok: FAIL.append(name)
def load(p): im = Image.open(os.path.join(PKG, p)); return im.mode, im.size, np.asarray(im.convert("RGBA")).astype(np.int32)
def fringe(img, cs_h, cs_w):                                     # transparent texels next to visible ones: RGB close to the visible neighbours, never dark
    a = img[..., 3]; rgb = img[..., :3].mean(2); worst_diff, worst_dark, n = 0.0, 255.0, 0
    H, W = a.shape
    for y0 in range(0, H, cs_h):
        for x0 in range(0, W, cs_w):
            A = a[y0:y0 + cs_h, x0:x0 + cs_w]; R = rgb[y0:y0 + cs_h, x0:x0 + cs_w]; vis = A > 0; acc = np.zeros_like(R, dtype=float); cnt = np.zeros_like(R, dtype=float)
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                sv = np.roll(vis, (dy, dx), (0, 1)); sr = np.roll(R, (dy, dx), (0, 1))
                if dy == 1: sv[0, :] = False
                if dy == -1: sv[-1, :] = False
                if dx == 1: sv[:, 0] = False
                if dx == -1: sv[:, -1] = False
                acc += sr * sv; cnt += sv
            edge = ~vis & (cnt > 0); n += int(edge.sum())
            if edge.any(): worst_diff = max(worst_diff, float(np.abs(R[edge] - acc[edge] / cnt[edge]).max())); worst_dark = min(worst_dark, float(R[edge].min()))
    return {"edgeTexels": n, "maxDiffToVisibleNeighbours": round(worst_diff, 2), "darkestEdgeRGB": round(worst_dark, 2), "darkestTransparentRGB": float(rgb[a == 0].min()) if (a == 0).any() else None}
def cells(img, r, c): H, W = img.shape[:2]; h, w = H // r, W // c; return [img[(k // c) * h:(k // c + 1) * h, (k % c) * w:(k % c + 1) * w] for k in range(r * c)], h, w
ALL = {}
for eid, e in E["effects"].items():
    rec = {}
    for tier in ("standard", "low"):
        mode, size, img = load(e["files"][tier]); exp = e["size"][tier]; r, c = e["rows"], e["columns"]; cl, h, w = cells(img, r, c); a = img[..., 3]
        border = all(((cc[..., 3][:4, :] == 0).all() and (cc[..., 3][-4:, :] == 0).all() and (cc[..., 3][:, :4] == 0).all() and (cc[..., 3][:, -4:] == 0).all()) for cc in cl)
        nz = a[a > 0]; soft = float(((nz > 0) & (nz < 255)).mean()) if len(nz) else 0.0
        neutral = int(max(np.abs(img[..., 0] - img[..., 1]).max(), np.abs(img[..., 1] - img[..., 2]).max()))
        low_a = (a > 0) & (a < 64); straight = float(np.median(img[..., :3][low_a].mean(1))) if low_a.any() else None
        fr = fringe(img, h, w); prem = [(cc[..., :3].mean(2) * cc[..., 3] / 255.0) for cc in cl]
        fs = [float(cc[..., 3].sum()) / (255.0 * h * w) for cc in cl]; cov = [float((cc[..., 3] > 25).mean()) for cc in cl]
        halo = [float(((cc[..., 3] > 0) & (cc[..., 3] < 26)).sum()) / float((cc[..., 3] >= 26).sum()) for cc in cl if (cc[..., 3] >= 26).sum() >= 50] or [0.0]   # apron (< 10 %) per visible body (>= 10 %)
        faint = float((nz <= 4).mean()) if len(nz) else 0.0
        step = [float(np.abs(prem[k + 1] - prem[k]).mean()) for k in range(len(prem) - 1)]; wrap = float(np.abs(prem[0] - prem[-1]).mean()) if len(prem) > 1 else None
        rec[tier] = {"mode": mode, "size": list(size), "expectedSize": exp, "cellPx": [w, h], "borderTransparent4px": bool(border), "alphaMin": int(a.min()), "alphaMax": int(a.max()),
                     "softAlphaFraction": round(soft, 4), "maxChannelSpread": neutral, "medianRGBAtLowAlpha": straight, "fringe": fr, "frameAlphaSum": [round(x, 5) for x in fs],
                     "frameCoverage": [round(x, 4) for x in cov], "apronRatioMedian": round(float(np.median(halo)), 2), "apronRatioMax": round(max(halo), 2),
                     "faintTexelFraction(<=4)": round(faint, 4), "meanStep": round(float(np.mean(step)), 4) if step else None,
                     "maxStep": round(float(np.max(step)), 4) if step else None, "steps": [round(x, 4) for x in step], "wrapStep": round(wrap, 4) if wrap is not None else None}
    s, l = load(e["files"]["standard"])[2].astype(float), load(e["files"]["low"])[2].astype(float)
    def pm_down(x):
        H, W = x.shape[:2]; a = x[..., 3:4] / 255; pm = (x[..., :3] * a).reshape(H // 2, 2, W // 2, 2, 3).mean((1, 3)); aa = a.reshape(H // 2, 2, W // 2, 2, 1).mean((1, 3)); return pm, aa * 255
    pm, aa = pm_down(s); lpm = l[..., :3] * l[..., 3:4] / 255
    rec["lowMatchesStandard"] = {"meanAbsPremultipliedRGB": round(float(np.abs(pm - lpm).mean()), 3), "maxAbsAlpha": round(float(np.abs(aa[..., 0] - l[..., 3]).max()), 2),
                                 "meanAbsAlpha": round(float(np.abs(aa[..., 0] - l[..., 3]).mean()), 3)}
    REP["effects"][eid] = rec; ALL[eid] = e
def T(eid, tier, k): return REP["effects"][eid][tier][k]
crit("sizesAndChannels", all(T(i, t, "mode") == "RGBA" and T(i, t, "size") == T(i, t, "expectedSize") for i in ALL for t in ("standard", "low")),
     {i: [T(i, t, "size") for t in ("standard", "low")] for i in ALL})
crit("cellBorder4pxTransparent", all(T(i, t, "borderTransparent4px") for i in ALL for t in ("standard", "low")), "every cell (and the ribbon) has >= 4 px alpha 0 on all sides, both tiers")
crit("alphaRangeSoftEdges", all(T(i, t, "alphaMin") == 0 and T(i, t, "alphaMax") <= 255 and T(i, t, "softAlphaFraction") > .5 for i in ALL for t in ("standard", "low")),
     {i: T(i, "standard", "softAlphaFraction") for i in ALL})
crit("neutralTintableRGB", all(T(i, t, "maxChannelSpread") == 0 for i in ALL for t in ("standard", "low")), "R = G = B everywhere (tint comes from the material)")
crit("straightAlphaNotPremultiplied", all(T(i, t, "medianRGBAtLowAlpha") is not None and T(i, t, "medianRGBAtLowAlpha") >= 100 for i in ALL for t in ("standard", "low")),
     {i: T(i, "standard", "medianRGBAtLowAlpha") for i in ALL})
crit("rgbBledNoBlackFringe", all(T(i, t, "fringe")["maxDiffToVisibleNeighbours"] <= 16 and T(i, t, "fringe")["darkestTransparentRGB"] >= 90 for i in ALL for t in ("standard", "low")),
     {i: T(i, "standard", "fringe") for i in ALL})
def seq_ok(i):
    e = ALL[i]; fs = T(i, "standard", "frameAlphaSum")
    if e["kind"] != "flipbook": return True
    if e["loop"]: return T(i, "standard", "wrapStep") <= 1.1 * T(i, "standard", "maxStep") and (max(fs) - min(fs)) / max(fs) < .15   # seam no larger than a regular step
    return fs[0] > 0 and fs[-1] <= .03 * max(fs) and int(np.argmax(fs)) <= (4 if i != "fault_spark" else 8)
crit("frameOrderAndLoop", all(seq_ok(i) for i in ALL), {i: {"loop": ALL[i]["loop"], "peakFrame": int(np.argmax(T(i, "standard", "frameAlphaSum"))), "lastOverPeak": round(T(i, "standard", "frameAlphaSum")[-1] / max(T(i, "standard", "frameAlphaSum")), 4),
                                                       "meanStep": T(i, "standard", "meanStep"), "maxStep": T(i, "standard", "maxStep"), "wrapStep": T(i, "standard", "wrapStep")} for i in ALL if ALL[i]["kind"] == "flipbook"})
crit("lowTierFromSameSource", all(REP["effects"][i]["lowMatchesStandard"]["meanAbsPremultipliedRGB"] <= 2.0 and REP["effects"][i]["lowMatchesStandard"]["meanAbsAlpha"] <= 1.0 for i in ALL),
     {i: REP["effects"][i]["lowMatchesStandard"] for i in ALL})
crit("noWideHaloOrFullFrame", all(T(i, "standard", "apronRatioMedian") <= 3 and T(i, "standard", "faintTexelFraction(<=4)") <= .25 and max(T(i, "standard", "frameCoverage")) <= .45 for i in ALL),
     {i: {"apronMedian": T(i, "standard", "apronRatioMedian"), "apronMax": T(i, "standard", "apronRatioMax"), "faint": T(i, "standard", "faintTexelFraction(<=4)"),
          "maxCoverage": max(T(i, "standard", "frameCoverage"))} for i in ALL})
need = K["validation"]["metadata"]
crit("metadataFields", all(all(k in e for k in need) for e in ALL.values()) and set(ALL) == {s["id"] for s in K["scope"]}, {i: [k for k in need if k not in e] for i, e in ALL.items()})
crit("contractFormats", all(ALL[s["id"]]["size"]["standard"] == ([1024, 1024] if s["id"] != "tracer" else [256, 64]) for s in K["scope"]) and
     all(ALL[s["id"]].get("frames") == 16 for s in K["scope"] if s["id"] != "tracer") and all(abs(ALL[s["id"]]["durationSeconds"] - s["durationSeconds"]) < 1e-9 for s in K["scope"] if "durationSeconds" in s)
     and ALL["thrust"]["loop"] and not any(ALL[i]["loop"] for i in ALL if i != "thrust"), "16-frame 4x4 1024 flipbooks, 256x64 ribbon, durations as the contract, only thrust loops")
mp = os.path.join(PKG, "fbx", "SM_GP008_ThrustCone.fbx")
if os.path.exists(mp):
    m = component(mp); top, _ = parse_fbx(mp); objs = find(top, "Objects")[0][2]; anim = [x for x in objs if x[0].startswith("Animation")]
    T_ = m["triangles"]; Ed = np.sort(np.concatenate([T_[:, [0, 1]], T_[:, [1, 2]], T_[:, [2, 0]]]), axis=1); _, cnt = np.unique(Ed, axis=0, return_counts=True)
    V = m["vertices"]; n = np.cross(V[T_[:, 1]] - V[T_[:, 0]], V[T_[:, 2]] - V[T_[:, 0]]); cen = V[T_].mean(1); radial = cen.copy(); radial[:, 0] = 0
    outward = float(((n * radial).sum(1) > 0).mean())
    from g007_fbx import props70
    MESH = {"triangles": int(len(T_)), "materials": m["materials"], "unitScaleFactor": m["global"]["UnitScaleFactor"][0], "lclRotation": [float(x) for x in m["lcl"].get("Lcl Rotation", [0, 0, 0])[:3]],
            "animationNodes": len(anim), "boundaryEdges": int((cnt == 1).sum()), "outwardFaceFraction": outward, "xRangeCm": [float(V[:, 0].min()), float(V[:, 0].max())], "uvLayers": m["uvLayers"]}
    REP["mesh"] = MESH
    crit("thrustConeMesh", MESH["triangles"] <= K["meshes"]["maxTriangles"] and len(MESH["materials"]) == K["meshes"]["maxMaterials"] and MESH["unitScaleFactor"] == 1.0 and MESH["animationNodes"] == 0
         and MESH["boundaryEdges"] == 2 * 16 and MESH["outwardFaceFraction"] == 1.0 and MESH["uvLayers"] == 1, MESH)
REP["passed"] = sum(v["pass"] for v in REP["criteria"].values()); REP["total"] = len(REP["criteria"]); REP["allPass"] = not FAIL
json.dump(REP, open(os.path.join(PKG, "reports", "texture-check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("GP008_CHECK", "PASS" if not FAIL else "FAIL", REP["passed"], "/", REP["total"], FAIL, flush=True)
sys.exit(1 if FAIL else 0)
