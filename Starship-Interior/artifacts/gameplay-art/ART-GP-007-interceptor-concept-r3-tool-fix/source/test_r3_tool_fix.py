# ART-GP-007 r3-tool-fix (Claude, MAIN-189): machine regression for both tool fixes, the old (r3) and the new check side by side on the same
# inputs. Positive and negative cases; every case states what it expects, what r3 gave and what the fix gives. Exit code 1 if any case fails.
#   rays : synthetic seams (shared edge, shared vertex, micro offset, outside edge, true miss, parallel, behind), the real T1 -29 / -27 / -26 deg
#          seams on the current-import set (exact rational check, origin x +-1e-7, canonical direction), and the full az-180 sweep against the
#          delivered r3 data and against Codex's independent sweep
#   icons: synthetic alpha fixtures (separated, merged, bridged, threshold edge, overlapping, adjacent, empty, bracket-only, single pair, strokes
#          left open at the half-image boundary, edge bracket, mirrored), the 15 real isolated glyphs x 3 sizes against Codex's measurement,
#          PNG bytes against the r3 package, and two whole-tool negative runs that must be refused
# Usage: python test_r3_tool_fix.py <tool-fix dir> <k01_tris.npz> <k01.json> <reference-membership.json> <r3 staging dir> <MAIN-189 evidence dir>
#                                   <r1 icons dir> <out json>
import sys, os, json, math, glob, hashlib, subprocess
import numpy as np
sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gp007_ray_kernel import Mesh, nearest_watertight, nearest_mt, exact_hit
from gp007_icon_gap import valley_r3, gap_located, runs_ge, MAX_VALLEY, STROKE
TF, NPZ, JS, MEMB, R3, EV, R1, OUTJ = sys.argv[1:9]; WO = os.path.join(TF, "work", "out"); RES = []
def case(group, name, expect, before, after, ok, **kw):
    RES.append({"group": group, "case": name, "expected": expect, "r3": before, "fixed": after, "pass": bool(ok), **kw}); print("PASS" if ok else "FAIL", group, "|", name, "|", before, "->", after, flush=True)
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
# ================================================================ 1. rays - synthetic
rng = np.random.default_rng(189)
P, Q = np.array([0.0, -0.5, 3.3275]), np.array([0.0, -0.25, 3.32375]); RA, RB_ = np.array([0.45, -0.5, 3.3075]), np.array([-0.45, -0.375, 3.3125])
SEAM = Mesh([[P, Q, RA], [Q, P, RB_]])                                       # two triangles sharing P-Q (float32-like values from the real seam)
def first(m, o, d, fn): t, i = fn(m, o, d); return None if t is None else (t, i)
def leaks(m, targets, origins, jitter_x=0.0):
    out = {"mt": 0, "watertight": 0}
    for X, o in zip(targets, origins):
        d = X - o; d = d / np.linalg.norm(d); d[0] += jitter_x * rng.standard_normal()
        for k, fn in (("mt", nearest_mt), ("watertight", nearest_watertight)): out[k] += fn(m, o, d)[0] is None
    return out
N = 20000; s = rng.uniform(.02, .98, N); TG = P + s[:, None] * (Q - P)
OR = np.column_stack([rng.uniform(-2, 2, N), rng.uniform(-3, 3, N), rng.uniform(3.6, 6, N)])
lk = leaks(SEAM, TG, OR); case("rays-synthetic", "shared edge: %d random rays aimed at points of the shared edge" % N, "fix: 0 leaks (a ray through the edge hits one of the two)", lk["mt"], lk["watertight"], lk["watertight"] == 0, unit="rays that hit neither triangle")
OR2 = np.column_stack([np.zeros(N), rng.uniform(.5, 3, N), rng.uniform(3.8, 5, N)])
lk2 = leaks(SEAM, TG, OR2, jitter_x=1e-16); case("rays-synthetic", "shared edge, origin in the edge's plane x = 0 with ~1e-16 x jitter (the T1 situation)", "fix: 0 leaks", lk2["mt"], lk2["watertight"], lk2["watertight"] == 0, unit="rays that hit neither triangle")
C0 = np.array([0.1, -0.4, 3.32]); ang = np.radians(np.arange(0, 360, 60) + 7.0); RING = [C0 + .3 * np.array([math.cos(a), math.sin(a), -.02 * math.sin(a)]) for a in ang]
FAN = Mesh([[C0, RING[k], RING[(k + 1) % 6]] for k in range(6)]); OR3 = np.column_stack([rng.uniform(-2, 2, N // 4), rng.uniform(-3, 3, N // 4), rng.uniform(3.6, 6, N // 4)])
lk3 = leaks(FAN, [C0] * (N // 4), OR3); case("rays-synthetic", "shared vertex: %d rays aimed at the centre of a 6-triangle fan" % (N // 4), "fix: 0 leaks", lk3["mt"], lk3["watertight"], lk3["watertight"] == 0, unit="rays that hit no triangle")
o = np.array([0.0, 1.5, 4.308]); nrm = np.cross(Q - P, RA - P); nrm /= np.linalg.norm(nrm); side = np.cross(nrm, Q - P); side /= np.linalg.norm(side); side *= np.sign(np.dot(side, RA - P)); M = (P + Q) / 2   # side points into triangle 0
for off in (1e-7, -1e-7):
    d = (M + off * side) - o; d /= np.linalg.norm(d); want = 0 if off > 0 else 1
    a, b = first(SEAM, o, d, nearest_mt), first(SEAM, o, d, nearest_watertight)
    case("rays-synthetic", "micro offset %+.0e m across the shared edge" % off, "both kernels hit triangle %d (the side the ray is on)" % want, a, b, a is not None and b is not None and a[1] == want and b[1] == want)
for nm, (U, V, W_) in {"P-RA": (P, RA, Q), "Q-RA": (Q, RA, P), "P-RB": (P, RB_, Q), "Q-RB": (Q, RB_, P)}.items():
    out = np.cross(nrm, V - U); out /= np.linalg.norm(out); out *= -1 if np.dot(out, W_ - U) > 0 else 1
    for off, exp in ((1e-7, None), (-1e-7, "hit")):
        d = ((U + V) / 2 + off * out) - o; d /= np.linalg.norm(d); a, b = first(SEAM, o, d, nearest_mt), first(SEAM, o, d, nearest_watertight)
        ok = (a is None and b is None) if exp is None else (a is not None and b is not None and abs(a[0] - b[0]) <= 1e-12)
        case("rays-synthetic", "outer (unshared) edge %s, %s 1e-7 m" % (nm, "outside" if off > 0 else "inside"), "no hit" if exp is None else "both hit, same t", a, b, ok)
for nm, (oo, d) in {"true miss (aimed 1 m beside the shared edge, outside both)": (o, (M + 1.0 * side) - o), "parallel to the pair's plane, 1 cm off it": (M + .01 * nrm, Q - P),
                     "seam behind the origin": (o, o - M)}.items():
    d = np.asarray(d, float); d /= np.linalg.norm(d); a, b = first(SEAM, oo, d, nearest_mt), first(SEAM, oo, d, nearest_watertight)
    case("rays-synthetic", nm, "no hit (t > 1e-9 only)", a, b, a is None and b is None)
# ================================================================ 2. rays - the real T1 seams on the current-import set
T = np.load(NPZ)["tris"].astype(np.float64); OB = json.load(open(JS, encoding="utf-8"))["objects"]; MB = {x["referenceObject"]: x for x in json.load(open(MEMB, encoding="utf-8"))["objects"]}
OBJ = np.concatenate([np.full(x["triangles"], k) for k, x in enumerate(OB)]); cur = np.array([MB[x["name"]]["currentImportedAndBound"] for x in OB])[OBJ]; CUR, CID = T[cur], OBJ[cur]
case("rays-real", "current-import triangle count", 275300, None, len(CUR), len(CUR) == 275300); MESH = Mesh(CUR); name = lambda i: OB[CID[i]]["name"]
NR = json.load(open(os.path.join(EV, "numerical-regression.json"), encoding="utf-8")); PIV = np.array([0.0, 1.5, 4.308])
def direction(az, el):
    a, e = math.radians(az), math.radians(el); return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
def mt_all(m, o, d):
    """r3's vectorized arithmetic (nearest_mt) on the whole set: u, v, hit per triangle. A one-triangle call can round differently (q @ d
       takes another BLAS path), so the r3 per-triangle verdicts are read from the same 275,300-row evaluation that produced the miss."""
    p = np.cross(d, m.E2); det = (m.E1 * p).sum(1); ok = np.abs(det) > 1e-14; inv = np.zeros_like(det); inv[ok] = 1 / det[ok]; s_ = o - m.V0
    u = (s_ * p).sum(1) * inv; q = np.cross(s_, m.E1); v = (q @ d) * inv; t = (m.E2 * q).sum(1) * inv; return u, v, ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-9)
SEAMS = []
for sm in NR["raySeams"]:
    el = sm["elevationDeg"]; d = direction(180, el); ex = float(sm["exactSharedEdge"]["distanceM"])
    case("rays-real", "T1 az180 el %g: direction bits = Codex authorTrigDirection" % el, "identical", None, d.tolist(), d.tolist() == sm["authorTrigDirection"])
    tm, im = nearest_mt(MESH, PIV, d); tw, iw = nearest_watertight(MESH, PIV, d)
    case("rays-real", "T1 az180 el %g: nearest hull hit" % el, "fix: Hull_SpineRail at the exact shared-edge distance (|d| <= 1e-9); r3 reproduces Codex's authorNearest",
         [tm, name(im)], [tw, name(iw)], name(iw) == "Hull_SpineRail" and abs(tw - ex) <= 1e-9 and name(im) == sm["authorNearest"][1] and abs(tm - sm["authorNearest"][0]) <= 1e-12,
         exactDistanceM=sm["exactSharedEdge"]["distanceM"], fixedMinusExactM=tw - ex)
    dc = d.copy(); dc[0] = 0.0; tc, ic = nearest_watertight(MESH, PIV, dc)
    case("rays-real", "T1 az180 el %g: canonical direction (x = 0 exactly)" % el, "fix gives the same hit with or without the 1e-16 x component", [tw, name(iw)], [tc, name(ic)], name(ic) == name(iw) and abs(tc - tw) <= 1e-12)
    for ref in sm["stableReference"]:
        oo = PIV + np.array([ref["originXM"], 0, 0]); t2, i2 = nearest_watertight(MESH, oo, d); t3, i3 = nearest_mt(MESH, oo, d)
        case("rays-real", "T1 az180 el %g: origin x %+g m" % (el, ref["originXM"]), "fix = Codex stableReference (|d| <= 1e-9, same object)", [t3, name(i3)], [t2, name(i2)], name(i2) == ref["object"] and abs(t2 - ref["distanceM"]) <= 1e-9)
    # the two Hull_SpineRail triangles on each side of the shared x = 0 edge: exact rational barycentrics vs the r3 float barycentrics
    hit = CUR[iw]; xs = [v for v in hit if v[0] == 0.0]; both = [k for k in np.nonzero(CID == CID[iw])[0] if sum(any((v == x).all() for v in CUR[k]) for x in xs) == 2]
    rows = []; U_, V_, H_ = mt_all(MESH, PIV, d)
    for k in both:
        e = exact_hit(CUR[k], PIV, d); rows.append({"triangle": int(k), "exactT": float(e[0]), "exactBarycentrics": [float(b) for b in e[1]], "exactInside": min(e[1]) >= 0,
                                                     "r3FloatUV": [float(U_[k]), float(V_[k])], "r3Hit": bool(H_[k]), "fixHit": nearest_watertight(Mesh([CUR[k]]), PIV, d)[0] is not None})
    SEAMS.append({"elevationDeg": el, "sharedEdge": [x.tolist() for x in xs], "triangles": rows})
    case("rays-real", "T1 az180 el %g: the two triangles of the shared edge" % el, "exactly one or both contain the ray in exact arithmetic; r3 misses both, the fix hits at least one",
         [r["r3Hit"] for r in rows], [r["fixHit"] for r in rows], len(rows) == 2 and any(r["exactInside"] for r in rows) and not any(r["r3Hit"] for r in rows) and any(r["fixHit"] for r in rows), seam=SEAMS[-1])
# ================================================================ 3. rays - full sweep vs delivered r3 and vs Codex's independent sweep
OLD = json.load(open(os.path.join(R3, "data", "sightline-r3.json"), encoding="utf-8")); NEW = json.load(open(os.path.join(WO, "sightline-r3.json"), encoding="utf-8"))
CXR = json.load(open(os.path.join(EV, "run-114531-856442", "rays.json"), encoding="utf-8"))["sweeps"]
def differs(a, b, ta, tb):
    if a["state"] != b["state"] or a["hullFirstObject"] != b["hullFirstObject"]: return True
    return (ta is None) != (tb is None) or (ta is not None and abs(ta - tb) > 1e-9)
chg, cls, vsc, nrows = [], 0, [], 0
for k in OLD["azimuth180Sweep"]:
    for a, b, c in zip(OLD["azimuth180Sweep"][k]["rows"], NEW["azimuth180Sweep"][k]["rows"], CXR[k]["rows"]):
        nrows += 1; assert a["el"] == b["el"] == c["el"]
        if differs(a, b, a["hullFirstDistanceM"], b["hullFirstDistanceM"]): chg.append({"key": k, "el": b["el"], "r3": [a["hullFirstDistanceM"], a["hullFirstObject"]], "fixed": [b["hullFirstDistanceM"], b["hullFirstObject"]]})
        cls += a["state"] != b["state"]
        ch = c["hull"] or {}; cd = {"state": c["state"], "hullFirstObject": ch.get("object")}
        if differs(b, cd, b["hullFirstDistanceM"], ch.get("distance")): vsc.append({"key": k, "el": b["el"], "fixed": [b["hullFirstDistanceM"], b["hullFirstObject"], b["state"]], "codex": [ch.get("distance"), ch.get("object"), c["state"]]})
want = sorted((k, e) for k in ("T1+A2", "T1+A2f", "T1+C2") for e in (-29.0, -27.0, -26.0))
case("rays-sweep", "rows changed by the fix (object, state or |dt| > 1e-9) over %d rows" % nrows, "exactly the 9 MAIN-189 rows: T1 x A2 / A2f / C2 x -29 / -27 / -26", None, sorted((c["key"], c["el"]) for c in chg), sorted((c["key"], c["el"]) for c in chg) == want, changedRows=chg)
case("rays-sweep", "classification (state) changes", 0, None, cls, cls == 0)
case("rays-sweep", "new-first-blocker bands", "unchanged", {k: v["bandDeg"] for k, v in OLD["azimuth180Sweep"].items()}, {k: v["bandDeg"] for k, v in NEW["azimuth180Sweep"].items()},
     all(OLD["azimuth180Sweep"][k]["bandDeg"] == NEW["azimuth180Sweep"][k]["bandDeg"] for k in OLD["azimuth180Sweep"]))
case("rays-sweep", "fixed sweep vs Codex's independent sweep (object, state, |dt| <= 1e-9)", "0 differences", len(chg), len(vsc), len(vsc) == 0, differences=vsc)
wd = [(a["hullFirstObject"] == b["hullFirstObject"] and a["podIsNewFirstBlocker"] == b["podIsNewFirstBlocker"] and abs((a["hullFirstDistanceM"] or 0) - (b["hullFirstDistanceM"] or 0)) <= 1e-9) for a, b in zip(OLD["witnessRays"], NEW["witnessRays"])]
case("rays-sweep", "Codex's six MAIN-187 witness rays", "unchanged", len(OLD["witnessRays"]), sum(wd), len(wd) == 6 and all(wd))
# ================================================================ 4. icon gap - synthetic fixtures
def fixture(n=48, rows=range(14, 29), bracket=(3, 7), body=(15, 23), gap=0, sides=("left",)):
    comp, b, m = (np.zeros((n, n), int) for _ in range(3))
    for y in rows:
        for sd in sides:
            def put(arr, lo, hi, v):
                x0, x1 = (lo, hi) if sd == "left" else (n - hi, n - lo); arr[y, x0:x1] = np.maximum(arr[y, x0:x1], v)
            if bracket: put(m, *bracket, 255); put(comp, *bracket, 255)
            if body: put(b, *body, 255); put(comp, *body, 255)
            if bracket and body and body[0] > bracket[1] and gap: put(comp, bracket[1], body[0], gap)
    return comp, b, m
R = range(14, 29)
FX = [("separated (Codex fixture)", dict(), (True, 0)), ("merged: gap filled 255 (Codex fixture)", dict(gap=255), (False, 255)),
      ("bridged: gap alpha 120 (< 200, not a stroke)", dict(gap=120), (False, 120)), ("threshold edge: gap alpha 16", dict(gap=16), (True, 16)),
      ("threshold edge: gap alpha 17", dict(gap=17), (False, 17)), ("overlapping: body stroke drawn into the bracket", dict(body=(5, 23)), (False, 255)),
      ("adjacent: no column between the strokes", dict(body=(7, 23)), (False, 255)), ("empty sample (Codex fixture)", dict(bracket=None, body=None), (False, None)),
      ("bracket only, no glyph body", dict(body=None), (False, None)), ("single valid pair (one row)", dict(rows=range(20, 21)), (False, 0)),
      ("glyph stroke still >= 200 at the half-image boundary, gap 60", dict(body=(15, 40), gap=60), (False, 60)),
      ("glyph stroke still >= 200 at the half-image boundary, gap 0", dict(body=(15, 40)), (True, 0)),
      ("bracket stroke still >= 200 at the half-image boundary, gap 50", dict(bracket=(12, 27), body=(30, 40), gap=50), (False, 50)),
      ("bracket touching the image edge, separated", dict(bracket=(0, 4)), (True, 0)), ("both sides, separated", dict(sides=("left", "right"), body=(15, 20)), (True, 0)),
      ("both sides, right side merged", None, (False, 255))]
for nm, kw, (ok_exp, worst_exp) in FX:
    if kw is None:
        comp, b, m = fixture(body=(15, 20)); c2, b2, m2 = fixture(body=(15, 20), gap=255, sides=("right",)); comp, b, m = np.maximum(comp, c2), np.maximum(b, b2), np.maximum(m, m2)
    else: comp, b, m = fixture(**{"rows": R, **kw})
    rows = kw.get("rows", R) if kw else R; old = valley_r3(comp, rows); new = gap_located(comp, b, m, rows)
    exp = ("pass" if ok_exp else "fail") + ("" if worst_exp is None else ", worst %d" % worst_exp) + ("" if new["status"] == "measured" or ok_exp else " (unknown)")
    case("gap-synthetic", nm, exp, {"valley": old, "r3Verdict": "pass" if old <= MAX_VALLEY else "fail"}, {k: new[k] for k in ("status", "pairs", "fusedPairs", "worst", "pass")},
         new["pass"] == ok_exp and new["worst"] == worst_exp, r3FalsePass=(old <= MAX_VALLEY) and not ok_exp)
# ================================================================ 5. icon gap - the real glyphs, PNG bytes, whole-tool negatives
J = json.load(open(os.path.join(WO, "icons", "r3-icons.json"), encoding="utf-8")); CX = json.load(open(os.path.join(EV, "run-114531-856442", "review.json"), encoding="utf-8"))["actualBracketGaps"]
CS = json.load(open(os.path.join(EV, "icons.json"), encoding="utf-8"))["bracketSeparation"]; REAL = []
for r in J["rows"]:
    if "bracketBodyGap" not in r: continue
    key = "icons/%d/%s.png" % (r["size"], r["key"]); a, b0 = r["bracketBodyGap"]["after"], r["bracketBodyGap"]["before"]; c = CX[key]
    mine = {(s["row"], s["side"]): s for s in a["samples"]}; theirs = {(s["row"], s["side"]): s for s in CS[key]["samples"]}
    same = [k for k in theirs if k in mine and (mine[k]["modifierEnd"], mine[k]["bodyStart"], mine[k]["valleyAlpha"]) == (theirs[k]["modifierEnd"], theirs[k]["bodyStart"], theirs[k]["valleyAlpha"])]
    extra = [mine[k] for k in mine if k not in theirs]; n = r["size"]
    REAL.append({"file": key, "delivered": r["delivered"], "r3LegacyValley": r["bracketBodyValleyR3Legacy"]["after"], "fixed": {x: a[x] for x in ("status", "pairs", "worst", "fusedPairs", "pass")},
                 "r1ZeroInsetFixed": {x: b0[x] for x in ("status", "pairs", "worst", "pass")}, "codex": {"pairs": c["pairs"], "worst": c["worstValleyAlpha"]},
                 "codexSamplesMatched": "%d / %d" % (len(same), len(theirs)), "extraPairsHere": len(extra), "extraPairsBodyBeyondHalf": sum(e["bodyStart"] >= n // 2 for e in extra),
                 "extraPairsWorst": max((e["valleyAlpha"] for e in extra), default=None)})
    case("gap-real", "%s worst valley vs Codex" % key, "= Codex worstValleyAlpha%s" % ("; delivered size must pass (<= 16)" if r["delivered"] else "; 24 px diagnostic only"),
         r["bracketBodyValleyR3Legacy"]["after"], a["worst"], a["worst"] == c["worstValleyAlpha"] and a["status"] == "measured" and len(same) == len(theirs) and (a["pass"] or not r["delivered"]))
p48 = next(x for x in REAL if x["file"] == "icons/48/dmg_propulsion_isolated.png")
case("gap-real", "48 px propulsion isolated: the r3 README's 'valley <= 4' claim", "corrected to 11 (still <= 16)", p48["r3LegacyValley"], p48["fixed"]["worst"], p48["fixed"]["worst"] == 11 and p48["fixed"]["pass"])
from PIL import Image
a48 = np.asarray(Image.open(os.path.join(R3, "icons", "48", "dmg_propulsion_isolated.png")).getchannel("A")).astype(int); r16 = a48[16][:24]
open_runs = runs_ge(a48[16][:24]); why = {"row16LeftOuterHalfRunsGe200": open_runs, "lastRunReachesHalf": bool(open_runs and open_runs[-1][1] == 24), "alphaRow16Cols0to12": r16[:13].tolist()}
case("gap-real", "48 px propulsion isolated row 16 (left): why r3 missed it", "glyph run still >= 200 at column 24 (half boundary) -> r3 never closed it -> row skipped", None, why, why["lastRunReachesHalf"])
pngs = sorted(glob.glob(os.path.join(WO, "icons", "*", "*.png"))); same = [sha(f) == sha(os.path.join(R3, "icons", os.path.relpath(f, os.path.join(WO, "icons")))) for f in pngs]
case("gap-real", "PNG bytes re-rendered by the fixed tool vs the r3 package (20 delivered + 15 diagnostic)", "35 / 35 identical", None, "%d / %d" % (sum(same), len(pngs)), len(pngs) == 35 and all(same))
b2 = [r["after"]["border2px"] for r in J["rows"] if r["delivered"]]; case("gap-real", "strict 2 px border of the 20 delivered files", "all 0", None, sorted(set(b2)), len(b2) == 20 and set(b2) == {0})
NEG = []
for nm, args, need255 in (("r3's rejected option: brackets inset 3.0 at stroke 4.2 (history/icons-brackets-inset3-w42-fused)", ["--inset-brackets", "3.0", "--bracket-weight", "4.2"], False),
                          ("brackets pushed into the glyphs: inset 6.5 at 3.6", ["--inset-brackets", "6.5"], True)):
    od = os.path.join(TF, "work", "neg", nm.split(":")[0].replace(" ", "-").replace("'", "")); p = subprocess.run([sys.executable, os.path.join(HERE, "gp007_r3_icons.py"), od, R1] + args, capture_output=True, text=True)
    last = (p.stderr.strip().splitlines() or [""])[-1]; NEG.append({"case": nm, "exit": p.returncode, "assertion": last})
    case("gap-tool", nm, "tool refuses (non-zero exit, gap assertion)" + (", worst 255 = fused" if need255 else ""), None, {"exit": p.returncode, "assertion": last},
         p.returncode != 0 and "AssertionError" in last and "'worst'" in last and ("'worst': 255" in last if need255 else True))
for f in sorted(glob.glob(os.path.join(R3, "history", "icons-brackets-inset3-w42-fused", "*", "*.png"))):
    rp = os.path.relpath(f, os.path.join(R3, "history", "icons-brackets-inset3-w42-fused")).replace("\\", "/"); px = int(rp.split("/")[0]); ah = np.asarray(Image.open(f).getchannel("A")).astype(int)
    NEG.append({"case": "r3 legacy valley on the rejected option's history file %s (composite only)" % rp, "r3LegacyValley": valley_r3(ah, range(int(px * .3), int(px * .62)))})
for f in sorted(glob.glob(os.path.join(R3, "history", "icons-brackets-inset3-w42-fused", "*", "*.png"))):
    rp = os.path.relpath(f, os.path.join(R3, "history", "icons-brackets-inset3-w42-fused")); od = os.path.join(TF, "work", "neg", "r3s-rejected-option", rp)
    if os.path.exists(od): case("gap-tool", "rejected option, file written before the refusal = r3 history bytes: %s" % rp.replace("\\", "/"), "identical", None, sha(od) == sha(f), sha(od) == sha(f))
# ================================================================ summary
fails = [r for r in RES if not r["pass"]]
json.dump({"task": "MAIN-189 r3-tool-fix regression", "inputs": {"k01_tris.npz": sha(NPZ), "k01.json": sha(JS), "reference-membership.json": sha(MEMB), "r3 SHA256SUMS.txt": sha(os.path.join(R3, "SHA256SUMS.txt")),
           "MAIN-189 numerical-regression.json": sha(os.path.join(EV, "numerical-regression.json"))}, "summary": {"cases": len(RES), "passed": len(RES) - len(fails), "failed": len(fails),
           "r3FalsePassesReproduced": sum(bool(r.get("r3FalsePass")) for r in RES)}, "realGlyphGaps": REAL, "seams": SEAMS, "negativeToolRuns": NEG, "cases": RES},
          open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("TESTS", len(RES), "passed", len(RES) - len(fails), "failed", len(fails)); sys.exit(1 if fails else 0)
