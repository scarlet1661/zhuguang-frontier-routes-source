# ART-GP-007 r3-tool-fix-r2 (Claude, Codex MAIN-189 tool-fix review 12:26): regression for the composite-presence guard of gap_located.
# Every case runs the tool-fix (r1) gap_located - loaded read-only from the frozen tool-fix staging - and the r2 one on the same input.
#   1 synthetic cases carried over from tool-fix (no regression)            2 locators normal, composite wrong (Codex's two + missing body + more)
#   3 the same negatives on the REAL 48 px propulsion geometry               4 CLI exit codes          5 real glyphs, PNG bytes, 2 px border
#   6 whole-tool refusals                                                    7 a deliberately failing run must exit 1 (--demo-fail)
# Usage: python test_gap_r2.py <r2 batch dir> <tool-fix staging> <r3 staging> <MAIN-189 evidence dir> <r1 icons dir> <out json> [--demo-fail]
import sys, os, json, glob, hashlib, subprocess, importlib.util, runpy, io, contextlib
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gp007_icon_gap import gap_located, MAX_VALLEY
DEMO = "--demo-fail" in sys.argv; ARGS = [a for a in sys.argv[1:] if a != "--demo-fail"]; BD, TF1, R3, EV, R1, OUTJ = ARGS[:6]
spec = importlib.util.spec_from_file_location("gap_toolfix_r1", os.path.join(TF1, "source", "gp007_icon_gap.py")); OLD = importlib.util.module_from_spec(spec); spec.loader.exec_module(OLD)
RES = []
def brief(r): return {k: r.get(k) for k in ("status", "pairs", "worst", "inconsistentPairs", "pass")}
def case(group, name, expect, old, new, ok, **kw):
    RES.append({"group": group, "case": name, "expected": expect, "toolFixR1": old, "r2": new, "pass": bool(ok), **kw}); print("PASS" if ok else "FAIL", group, "|", name, "|", old, "->", new, flush=True)
def both(group, name, comp, body, mod, rows, want_pass, want_status, want_worst="any"):
    o, n = OLD.gap_located(comp, body, mod, rows), gap_located(comp, body, mod, rows)
    ok = n["pass"] == want_pass and n["status"] == want_status and (want_worst == "any" or n["worst"] == want_worst)
    case(group, name, "%s, %s" % ("pass" if want_pass else "fail", want_status), brief(o), brief(n), ok, r1FalsePass=o["pass"] and not want_pass, reason=n.get("reason"))
# ================================================================ 1. tool-fix synthetic cases (unchanged expectations)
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
FX = [("separated", dict(), True, "measured", 0), ("merged: gap filled 255", dict(gap=255), False, "measured", 255), ("bridged: gap alpha 120", dict(gap=120), False, "measured", 120),
      ("threshold edge: gap alpha 16", dict(gap=16), True, "measured", 16), ("threshold edge: gap alpha 17", dict(gap=17), False, "measured", 17),
      ("overlapping: body stroke drawn into the bracket", dict(body=(5, 23)), False, "measured", 255), ("adjacent: no column between the strokes", dict(body=(7, 23)), False, "measured", 255),
      ("empty locators and composite", dict(bracket=None, body=None), False, "unknown", None), ("bracket only, no glyph body", dict(body=None), False, "unknown", None),
      ("single valid pair (one row)", dict(rows=range(20, 21)), False, "unknown", 0), ("glyph stroke >= 200 at the half-image boundary, gap 60", dict(body=(15, 40), gap=60), False, "measured", 60),
      ("glyph stroke >= 200 at the half-image boundary, gap 0", dict(body=(15, 40)), True, "measured", 0), ("bracket stroke over the half-image boundary, gap 50", dict(bracket=(12, 27), body=(30, 40), gap=50), False, "measured", 50),
      ("bracket touching the image edge", dict(bracket=(0, 4)), True, "measured", 0), ("both sides separated", dict(sides=("left", "right"), body=(15, 20)), True, "measured", 0)]
for nm, kw, wp, ws, ww in FX:
    if DEMO and nm != "separated": continue
    c, b, m = fixture(**{"rows": R, **kw}); both("carried-over", nm, c, b, m, kw.get("rows", R), (not wp) if DEMO else wp, ws, ww)     # --demo-fail inverts the first expectation on purpose
if DEMO: sys.exit(1 if any(not r["pass"] for r in RES) else 0)
# ================================================================ 2. locators normal, composite wrong (Codex's 48 x 48 fixture: body rows 14:29 cols 15:40, bracket cols 3:7)
B = np.zeros((48, 48), int); B[14:29, 15:40] = 255; M = np.zeros((48, 48), int); M[14:29, 3:7] = 255; U = np.maximum(B, M); Z = np.zeros((48, 48), int)
def edit(a, sl, v): a = a.copy(); a[sl] = v; return a
NEG = [("normal: composite = body + bracket", U, True, "measured", 0),
       ("Codex 1: composite blank (all 0)", Z, False, "inconsistent", None), ("Codex 2: composite = body only (bracket missing)", B, False, "inconsistent", None),
       ("composite = bracket only (body missing)", M, False, "inconsistent", None), ("bracket missing in ONE row of the composite", edit(U, (np.s_[20], np.s_[3:7]), 0), False, "inconsistent", None),
       ("body missing in ONE row of the composite", edit(U, (np.s_[22], np.s_[15:40]), 0), False, "inconsistent", None),
       ("bracket in the composite only alpha 150 (< 200, not a stroke)", edit(U, (np.s_[14:29], np.s_[3:7]), 150), False, "inconsistent", None),
       ("body in the composite only alpha 150", edit(U, (np.s_[14:29], np.s_[15:40]), 150), False, "inconsistent", None),
       ("composite bracket 2 columns inward, 6 clear columns left (separation is real)", np.maximum(B, edit(Z, (np.s_[14:29], np.s_[5:9]), 255)), True, "measured", 0),
       ("composite bracket widened inward until it touches the body", np.maximum(B, edit(Z, (np.s_[14:29], np.s_[5:15]), 255)), False, "measured", 255),
       ("composite bracket moved wholly out of its located run (cols 9:13)", np.maximum(B, edit(Z, (np.s_[14:29], np.s_[9:13]), 255)), False, "inconsistent", None),
       ("both strokes present, gap filled 255 (merged)", edit(U, (np.s_[14:29], np.s_[7:15]), 255), False, "measured", 255)]
for nm, comp, wp, ws, ww in NEG: both("composite-presence", nm, comp, B, M, R, wp, ws, "any" if ww is None else ww)
both("composite-presence", "mirrored: right-side locators, blank composite", Z, B[:, ::-1], M[:, ::-1], R, False, "inconsistent")
both("composite-presence", "locator body missing (Codex body_missing)", U, Z, M, R, False, "unknown")
try: o = brief(OLD.gap_located(np.zeros((64, 64), int), B, M, R))
except Exception as e: o = "%s: %s" % (type(e).__name__, e)
n = gap_located(np.zeros((64, 64), int), B, M, R); case("composite-presence", "composite 64 x 64, locators 48 x 48", "fail, inconsistent (sizes)", o, brief(n), n["status"] == "inconsistent" and not n["pass"], reason=n.get("reason"),
     r1FalsePass=isinstance(o, dict) and o["pass"])
# ================================================================ 3. the same negatives on the REAL 48 px propulsion-isolated geometry (locators from the tool's own parts())
TOOL = os.path.join(HERE, "gp007_r3_icons.py"); TMP = os.path.join(BD, "work", "neg", "runpy-icons"); argv0 = sys.argv
sys.argv = [TOOL, TMP, R1]
with contextlib.redirect_stdout(io.StringIO()): NS = runpy.run_path(TOOL, run_name="gp007_r3_icons_ns")
sys.argv = argv0; fn = dict(NS["COMP"])["propulsion"]; A_ = NS["A"]
g = NS["master"](fn, "brackets", A_.inset_underline, A_.inset_slash, A_.inset_brackets, A_.bracket_weight); pb, pm = NS["parts"](fn, "brackets", A_.inset_underline, A_.inset_slash, A_.inset_brackets, A_.bracket_weight)
al = lambda gg: np.asarray(gg.png(48).getchannel("A")).astype(int); RC, RB, RM = al(g), al(pb), al(pm); RR = range(int(48 * .3), int(48 * .62))
same = hashlib.sha256(np.asarray(g.png(48)).tobytes()).hexdigest() == hashlib.sha256(np.asarray(Image.open(os.path.join(R3, "icons", "48", "dmg_propulsion_isolated.png"))).tobytes()).hexdigest()
case("real-geometry", "48 px propulsion isolated: in-memory composite = r3 delivered pixels", "identical", None, same, same)
for nm, comp, wp, ws, ww in (("real composite (delivered pixels)", RC, True, "measured", 11), ("real locators, composite blank", np.zeros_like(RC), False, "inconsistent", "any"),
                             ("real locators, composite = body only (bracket missing)", RB, False, "inconsistent", "any"), ("real locators, composite = bracket only (body missing)", RM, False, "inconsistent", "any")):
    both("real-geometry", "48 px propulsion isolated: " + nm, comp, RB, RM, RR, wp, ws, ww)
# ================================================================ 4. CLI exit codes (fixture PNGs written to work/neg/cli)
CD = os.path.join(BD, "work", "neg", "cli"); os.makedirs(CD, exist_ok=True)
def png(name, a):
    p = os.path.join(CD, name + ".png"); im = Image.new("RGBA", a.shape[::-1], (255, 255, 255, 0)); im.putalpha(Image.fromarray(np.asarray(a, np.uint8))); im.save(p); return p
pB, pM = png("body", B), png("mod", M); CLI = []
for nm, comp, want in (("normal", U, 0), ("blank", Z, 1), ("body-only", B, 1), ("bracket-only", M, 1), ("merged", edit(U, (np.s_[14:29], np.s_[7:15]), 255), 1)):
    p = subprocess.run([sys.executable, os.path.join(HERE, "gp007_icon_gap.py"), png("comp-" + nm, comp), pB, pM, "14:29"], capture_output=True, text=True)
    CLI.append({"case": nm, "exit": p.returncode, "stdout": p.stdout.strip()}); case("cli", "gp007_icon_gap.py exit code: " + nm, want, None, p.returncode, p.returncode == want, stdout=p.stdout.strip())
p = subprocess.run([sys.executable, os.path.join(HERE, "gp007_icon_gap.py"), png("comp-64", np.zeros((64, 64))), pB, pM, "14:29"], capture_output=True, text=True)
case("cli", "gp007_icon_gap.py exit code: composite size differs", 1, None, p.returncode, p.returncode == 1, stdout=p.stdout.strip())
# ================================================================ 5. real glyphs (tool output), PNG bytes, border
J = json.load(open(os.path.join(BD, "work", "out", "icons", "r3-icons.json"), encoding="utf-8")); P1 = {(r["key"], r["size"]): r for r in json.load(open(os.path.join(TF1, "data", "r3-icons.json"), encoding="utf-8"))["rows"]}
CX = json.load(open(os.path.join(EV, "run-114531-856442", "review.json"), encoding="utf-8"))["actualBracketGaps"]
for r in J["rows"]:
    if "bracketBodyGap" not in r: continue
    a = r["bracketBodyGap"]["after"]; k = "icons/%d/%s.png" % (r["size"], r["key"]); o = P1[(r["key"], r["size"])]["bracketBodyGap"]["after"]
    case("real-glyphs", k, "measured, 0 inconsistent, worst = tool-fix = Codex%s" % ("; delivered must pass" if r["delivered"] else "; 24 px diagnostic"), brief(o), brief(a),
         a["status"] == "measured" and a["inconsistentPairs"] == 0 and a["worst"] == o["worst"] == CX[k]["worstValleyAlpha"] and a["pairs"] == o["pairs"] and (a["pass"] or not r["delivered"]))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest(); I2 = os.path.join(BD, "work", "out", "icons")
pngs = sorted(glob.glob(os.path.join(I2, "*", "*.png"))); ok = [sha(f) == sha(os.path.join(R3, "icons", os.path.relpath(f, I2))) for f in pngs]
case("real-glyphs", "35 PNG re-rendered by the r2 tool vs the r3 package", "35 / 35 identical", None, "%d / %d" % (sum(ok), len(pngs)), len(pngs) == 35 and all(ok))
b2 = [r["after"]["border2px"] for r in J["rows"] if r["delivered"]]; case("real-glyphs", "strict 2 px border of the 20 delivered files", "all 0", None, sorted(set(b2)), len(b2) == 20 and set(b2) == {0})
# ================================================================ 6. whole-tool refusals (unchanged from tool-fix)
TOOLNEG = []
for nm, args, need255 in (("rejected option: brackets inset 3.0 at stroke 4.2", ["--inset-brackets", "3.0", "--bracket-weight", "4.2"], False), ("brackets pushed into the glyphs: inset 6.5", ["--inset-brackets", "6.5"], True)):
    p = subprocess.run([sys.executable, TOOL, os.path.join(BD, "work", "neg", nm.split(":")[0].replace(" ", "-")), R1] + args, capture_output=True, text=True); last = (p.stderr.strip().splitlines() or [""])[-1]
    TOOLNEG.append({"case": nm, "exit": p.returncode, "assertion": last})
    case("tool-refusal", nm, "exit 1, gap assertion" + (", worst 255" if need255 else ""), None, {"exit": p.returncode, "assertion": last}, p.returncode == 1 and "AssertionError" in last and ("'worst': 255" in last if need255 else "'worst'" in last))
# ================================================================ 7. a failing run must exit non-zero
p = subprocess.run([sys.executable, os.path.abspath(__file__), *ARGS[:6], "--demo-fail"], capture_output=True, text=True); fl = [x for x in p.stdout.splitlines() if x.startswith("FAIL")]
case("exit-code", "this test with one expectation inverted on purpose (--demo-fail)", "exit 1 with a FAIL line", None, {"exit": p.returncode, "failLine": fl[:1]}, p.returncode == 1 and len(fl) == 1)
fails = [r for r in RES if not r["pass"]]
json.dump({"task": "MAIN-189 tool-fix-r2: composite-presence guard of gap_located", "consistencyRule": "every located bracket / body stroke (alpha >= 200 in its locator) must also be >= 200 somewhere inside the same run of the composite, and comp / body / mod must have one size; otherwise status inconsistent = fail",
           "inputs": {"tool-fix gp007_icon_gap.py (r1, frozen)": sha(os.path.join(TF1, "source", "gp007_icon_gap.py")), "r3 SHA256SUMS.txt": sha(os.path.join(R3, "SHA256SUMS.txt")),
                      "tool-fix SHA256SUMS.txt": sha(os.path.join(TF1, "SHA256SUMS.txt")), "MAIN-189 run-114531-856442/review.json": sha(os.path.join(EV, "run-114531-856442", "review.json"))},
           "summary": {"cases": len(RES), "passed": len(RES) - len(fails), "failed": len(fails), "toolFixR1FalsePassesReproduced": sum(bool(r.get("r1FalsePass")) for r in RES)},
           "cli": CLI, "toolRefusals": TOOLNEG, "cases": RES}, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("TESTS", len(RES), "passed", len(RES) - len(fails), "failed", len(fails)); sys.exit(1 if fails else 0)
