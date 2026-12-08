# ART-UI-01 batch 3 (Claude): checks of the 23 re-lettered sign FBX, on the raw binary FBX in float64 (no Blender import), plus
# the Blender-side results of check_signs.py / verify_fbx.py and the dry-build comparison. Exit 1 if any check fails.
# Usage: python check_signs_b3.py <signs.json of the build> <fbx dir with the 23 new signs> <fbx dir with the untouched pieces>
#        <scene checks.json (check_signs.py)> <fbx-verify.json> <v132 dry-build signs.json> <v132 delivered checks.json>
#        <sign-copy-b2.json> <compare-vs-dry.json> <out json>
# In the work folder both fbx dirs are the build's fbx/; inside the package the untouched pieces come from the v132 dry build
# (read only; compare-vs-dry.json shows them identical). Nothing is written except <out json>.
import sys, os, re, json, math, collections
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coplanar_raw import parse_fbx, find, props70, area, clip

SJ, FNEW, FOLD, SCK, FVJ, DRYSJ, OLDCHK, COPY, CMP, OUT = sys.argv[1:11]
NEWJ = json.load(open(SJ, encoding="utf-8"))
NEW = {s["name"]: s for s in NEWJ["signs"]}
OLD = {s["name"]: s for s in json.load(open(DRYSJ, encoding="utf-8"))["signs"]}
B2 = {r["part"]: r for r in json.load(open(COPY, encoding="utf-8"))["rows"]}
CHANGED = sorted(n for n, s in NEW.items() if B2.get(s["labelId"], {}).get("how", "").startswith("需重出标牌网格"))
T1 = {"SIGN_ServiceHeader", "SIGN_CargoHeader", "SIGN_FlightDoor", "SIGN_HabitatHeader", "SIGN_Airlock"}
# CargoHeader: the line keeps its Han glyphs, so its height and the plate (sized to the band left visible under the lowered
# ceiling edge, cargo-header-diagnosis.md) are the v132 ones; its 0.49 x margin is inherited, not introduced here.
MARGIN_INHERITED = {"SIGN_CargoHeader"}
RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", name) + ("" if ok else "  " + json.dumps(kw, ensure_ascii=False)[:600]))


def lines(s): return [l["text"] for l in s["layout"]["lines"]]
def glyph_h(s): return max(l["v_mm"][1] - l["v_mm"][0] for l in s["layout"]["lines"])       # tallest single line (a dropped line is not a shrink)


# 1 wording = the batch-2 sign table, Chinese first (English only in codes such as K01, C-02), <= 2 lines, <= 10 Han per line
bad = []
for n in CHANGED:
    s = NEW[n]; want = B2[s["labelId"]]["new"]; got = "\n".join(lines(s))
    if got != want: bad.append([n, got, want, "not the batch-2 wording"])
    if re.search(r"[A-Za-z]{2,}", got): bad.append([n, got, "English word"])
    if len(lines(s)) > 2 or any(len(re.findall(r"[一-鿿]", l)) > 10 for l in lines(s)): bad.append([n, got, "line rule"])
check("wordingMatchesBatch2", not bad and len(CHANGED) == 23, signs=len(CHANGED), problems=bad)

# 2 layout: margins >= 0.6 x tallest glyph on plates (top / bottom and sides), tier minimums, no big shrink against v132
bad, rows = [], {}
for n in CHANGED:
    s, o = NEW[n], OLD[n]; L = s["layout"]; pl = L.get("plate_mm"); h = max(l["hanHeight_mm"] for l in L["lines"])
    vmin = min(l["v_mm"][0] for l in L["lines"]); vmax = max(l["v_mm"][1] for l in L["lines"]); w = max(l["width_mm"] for l in L["lines"])
    r = {"lines": lines(s), "hanHeight_mm": h, "glyphHeight_mm": round(glyph_h(s), 1), "v132GlyphHeight_mm": round(glyph_h(o), 1), "width_mm": w,
         "v132Lines": lines(o)}
    if pl:
        r["marginVertical_x"] = round(min(pl[1] / 2 - vmax, pl[1] / 2 + vmin) / h, 2); r["marginSide_x"] = round((pl[0] - w) / 2 / h, 2)
        if r["marginSide_x"] < .6: bad.append([n, "side margin", r["marginSide_x"]])
        if r["marginVertical_x"] < .6:
            ov = o["layout"]; oh = max(l["hanHeight_mm"] for l in ov["lines"])
            om = round(min(pl[1] / 2 - max(l["v_mm"][1] for l in ov["lines"]), pl[1] / 2 + min(l["v_mm"][0] for l in ov["lines"])) / oh, 2)
            r["v132MarginVertical_x"] = om
            if n not in MARGIN_INHERITED or r["marginVertical_x"] < om: bad.append([n, "vertical margin", r["marginVertical_x"]])
    if n in T1 and h < 44: bad.append([n, "T1 Han below 44 mm", h])
    if min(l["hanHeight_mm"] for l in L["lines"]) < 20: bad.append([n, "Han below 20 mm"])
    if glyph_h(s) < .8 * glyph_h(o): bad.append([n, "glyph height below 0.8 x v132", r["glyphHeight_mm"], r["v132GlyphHeight_mm"]])
    if n.startswith("SIGN_Console"):                 # read from the pilot seat (ToggleSeat eye), foreshortened on the flat console top
        d = np.array(s["mountCenter_blender"]) - np.array([0, 7.25, 1.87]); dist = float(np.linalg.norm(d)); sin = float(-d[2] / dist)
        r["seatedPx_1600x900"] = round(1024 * h / 1000 * sin / dist, 1)       # spec section 2: h * 1024 / d, readable from about 10 px
        if r["seatedPx_1600x900"] < 10: bad.append([n, "seated legibility below 10 px", r["seatedPx_1600x900"]])
    rows[n] = r
check("layoutMarginsAndSizes", not bad, problems=bad, rows=rows)

# 3 placement unchanged: label, hidden actors, pivot, frame, mount centre, material slots; plate bounds unchanged
bad = []
for n in CHANGED:
    s, o = NEW[n], OLD[n]
    for k in ("labelId", "hideActors", "pivot_ue_cm", "front_blender", "right_blender", "mountCenter_blender", "slots", "rotation_ue", "scale"):
        if s.get(k) != o.get(k): bad.append([n, k])
    if s["layout"].get("plate_mm") and (s["boundsMinLocal_ue_cm"] != o["boundsMinLocal_ue_cm"] or s["boundsMaxLocal_ue_cm"] != o["boundsMaxLocal_ue_cm"]):
        bad.append([n, "plate bounds changed"])
check("placementUnchanged", not bad, problems=bad)


# raw FBX: triangles in local UE cm (as Unreal imports them) and in world metres (pivot added) with the material index
def raw(name):
    top = parse_fbx(os.path.join(FNEW if name in CHANGED else FOLD, name + ".fbx")); objs = find(top, "Objects")[0][2]
    g = [g for g in find(objs, "Geometry") if g[1][2] == b"Mesh"][0]; m = [m for m in find(objs, "Model") if m[1][2] == b"Mesh"][0]
    rot = props70(m).get("Lcl Rotation", [0, 0, 0]); assert [round(r, 4) for r in rot] == [0, 0, 180], (name, rot)
    V = np.array(find(g[2], "Vertices")[0][1][0]).reshape(-1, 3); I = find(g[2], "PolygonVertexIndex")[0][1][0]
    lm = find(g[2], "LayerElementMaterial"); mats = find(lm[0][2], "Materials")[0][1][0] if lm else None
    T, M, poly, pi = [], [], [], 0
    for k in I:
        if k < 0:
            poly.append(-k - 1); T += [(poly[0], poly[j], poly[j + 1]) for j in range(1, len(poly) - 1)]
            M += [mats[pi] if mats and len(mats) > 1 else (mats[0] if mats else 0)] * (len(poly) - 2); poly = []; pi += 1
        else: poly.append(k)
    loc = V * np.array([1, -1, 1])                                   # local UE metres (x, -y, z): Lcl Rotation 180 about Z, unit 100
    return loc, np.array(T), np.array(M)


# 4 micro faces and the degenerate-removal reproduction (|(P1-P2)x(P0-P2)|^2 < 1e-8 in UE cm, float32 positions)
bad, stats = [], {}
for n in CHANGED:
    loc, T, M = raw(n); P = (loc * 100).astype(np.float32)[T]
    c = np.cross(P[:, 1] - P[:, 2], P[:, 0] - P[:, 2]); s2 = (c.astype(np.float64) ** 2).sum(1)
    a_mm2 = np.linalg.norm(np.cross(loc[T][:, 1] - loc[T][:, 0], loc[T][:, 2] - loc[T][:, 0]), axis=1) / 2 * 1e6
    rp = NEW[n].get("glyphFillRepair", {})
    stats[n] = {"triangles": int(len(T)), "minArea_mm2": round(float(a_mm2.min()), 5), "below0.01mm2": int((a_mm2 < .01).sum()), "dropSim": int((s2 < 1e-8).sum()),
                "fillRepair": rp}
    if stats[n]["below0.01mm2"] or stats[n]["dropSim"] or rp.get("unfixed") or rp.get("maxOutlineShift_mm", 0) > .05: bad.append(n)
check("noMicroOrDroppedFaces", not bad, failing=bad, pieces=stats, maxOutlineShift_mm=max(s["fillRepair"].get("maxOutlineShift_mm", 0) for s in stats.values()))

# 5 coplanar positive-area overlaps in any orientation (stricter than Codex's horizontal-only check), within and between all
#    40 pieces of the build (23 new signs + 6 PWR signs + 11 details), world metres, planes equal within 1e-6
def world(name):
    s = next(x for x in NEWJ["signs"] + NEWJ["details"] if x["name"] == name)
    loc, T, M = raw(name); return loc + np.array(s["pivot_ue_cm"]) / 100, T, M


tris = []
for s in NEWJ["signs"] + NEWJ["details"]:
    W, T, _ = world(s["name"])
    for i, t in enumerate(T):
        p = W[t]; nrm = np.cross(p[1] - p[0], p[2] - p[0]); ln = np.linalg.norm(nrm)
        if ln < 1e-12: continue
        nrm = nrm / ln; k = np.argmax(np.abs(nrm)); nrm = nrm if nrm[k] > 0 else -nrm
        tris.append((s["name"], i, p, nrm, float(nrm @ p[0])))
groups = collections.defaultdict(list)
for t in tris: groups[(tuple(np.round(t[3], 5)), round(t[4], 5))].append(t)
hits, pairs = [], 0
for key, g in groups.items():
    if len(g) < 2: continue
    nrm = np.array(key[0]); u = np.cross(nrm, [0, 0, 1] if abs(nrm[2]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(nrm, u)
    pts = [np.stack([t[2] @ u, t[2] @ v], 1) for t in g]
    lo = np.array([p.min(0) for p in pts]); hi = np.array([p.max(0) for p in pts])
    for a in range(len(g)):
        cand = np.where((lo[a + 1:, 0] < hi[a, 0]) & (hi[a + 1:, 0] > lo[a, 0]) & (lo[a + 1:, 1] < hi[a, 1]) & (hi[a + 1:, 1] > lo[a, 1]))[0] + a + 1
        for b in cand:
            if abs(np.dot(g[a][3], g[b][3]) - 1) > 1e-9 or abs(g[a][4] - g[b][4]) > 1e-6: continue
            pairs += 1
            ta = [tuple(p) for p in pts[a]]; tb = [tuple(p) for p in pts[b]]
            ccw = lambda t: t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]]
            ar = area(clip(ccw(ta), ccw(tb)))
            if ar > 1e-6: hits.append([g[a][0], g[a][1], g[b][0], g[b][1], round(ar * 1e6, 4)])
mine = [h for h in hits if h[0] in CHANGED or h[2] in CHANGED]
old_hits = collections.Counter((h[0], h[2]) for h in hits if h not in mine)
# hits between untouched v132 pieces are reported, not counted against this batch (those pieces are not re-delivered)
check("noCoplanarOverlap", not mine, triangles=len(tris), planes=len(groups), pairsClipped=pairs, hits=mine[:20], minArea_mm2=1.0,
      preexistingUntouchedV132={"%s / %s" % k: {"pairs": v, "maxArea_mm2": max(h[4] for h in hits if (h[0], h[2]) == k)} for k, v in old_hits.items()})

# 6 Blender-side geometry (check_signs.py on the new scene) against the delivered v132 results for the same signs
ck = json.load(open(SCK, encoding="utf-8"))["signs"]; old = json.load(open(OLDCHK, encoding="utf-8"))["signs"]
bad, rows = [], {}
for n in CHANGED:
    c, o = ck[n], old[n]
    r = {"mountMissing": c["mountSupport"]["missing"], "coplanarWithin0.3mm": c["coplanarFacesWithin0.3mm"], "inkToward": [c["inkFacesTowardViewer"], c["inkFaces"]],
         "plateNonManifold": c["plateNonManifoldEdges"], "protrusion_mm": [o["protrusionFromMount_mm"], c["protrusionFromMount_mm"]],
         "fromBehind": c["visibleInkFraction"]["fromBehind_2m"], "front": {k: [o["visibleInkFraction"][k], v] for k, v in c["visibleInkFraction"].items() if k.startswith("front")}}
    if c["mountSupport"]["missing"] > o["mountSupport"]["missing"] or c["coplanarFacesWithin0.3mm"] or c["inkFacesTowardViewer"] != c["inkFaces"] or c["plateNonManifoldEdges"]:
        bad.append([n, "geometry"])
    if c["protrusionFromMount_mm"] > o["protrusionFromMount_mm"] + .01: bad.append([n, "protrudes more"])
    if c["visibleInkFraction"]["fromBehind_2m"] > o["visibleInkFraction"]["fromBehind_2m"]: bad.append([n, "seen from behind"])
    if n.startswith("SIGN_Console"):
        r["seatedPilotEye"] = [o["visibleInkFraction"]["seatedPilotEye"], c["visibleInkFraction"]["seatedPilotEye"]]
        if c["visibleInkFraction"]["seatedPilotEye"] < o["visibleInkFraction"]["seatedPilotEye"] - .10: bad.append([n, "less visible from the seat"])
    # the ink moved (shorter lines): a drop of more than 10 points at a reading distance where v132 was >= 0.5 needs a look.
    # The two console labels are judged from the pilot seat instead (their reader; seatedPilotEye below and seatedPx in check 2):
    # their larger lines lose some glyphs behind the instrument housings when seen standing 1.5-3 m behind the seat (reported).
    for k, v in c["visibleInkFraction"].items():
        if k.startswith("front") and o["visibleInkFraction"][k] >= .5 and v < o["visibleInkFraction"][k] - .10:
            (r.setdefault("standingDropReported", []) if n.startswith("SIGN_Console") else bad).append([n, "less visible", k, o["visibleInkFraction"][k], v])
    rows[n] = r
check("sceneGeometryAndVisibility", not bad, problems=bad, rows=rows)

# 7 FBX re-import (verify_fbx.py) and the untouched pieces (dry-build comparison: 6 PWR + 11 details, 0 delta)
fv = json.load(open(FVJ, encoding="utf-8"))
cmp_ = json.load(open(CMP, encoding="utf-8"))["dry"]
same = {n: r for n, r in cmp_.items() if n not in CHANGED}
bad = [n for n, r in same.items() if r.get("maxDelta_mm", 1) != 0 or r["verts"][0] != r["verts"][1] or r["tris"][0] != r["tris"][1]]
fvok = lambda r: (r["maxAbsError_m"] is not None and r["maxAbsError_m"] < 1e-5 and sorted(r["slots"]) == sorted(r["expectedSlots"])
                  and np.allclose(r["ueBoundsFromFbx_cm"], r["declared_cm"], atol=.002))
fvbad = [n for n in CHANGED if n not in fv or not fvok(fv[n])]
check("reimportAndUntouchedPieces", not bad and not fvbad and len(same) == 17, untouched=len(same), changedUntouched=bad, reimportFailures=fvbad)

out = {"pass": all(r["ok"] for r in RES), "passed": sum(r["ok"] for r in RES), "total": len(RES), "changedSigns": CHANGED, "checks": RES}
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("%d/%d checks passed" % (out["passed"], out["total"]))
sys.exit(0 if out["pass"] else 1)
