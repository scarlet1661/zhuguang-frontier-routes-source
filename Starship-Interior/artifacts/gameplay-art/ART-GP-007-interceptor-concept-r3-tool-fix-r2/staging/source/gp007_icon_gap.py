# ART-GP-007 r3-tool-fix (Claude, MAIN-189 item 2): bracket-to-glyph gap check for the "isolated" component icons.
#   valley_r3   - the r3 check, verbatim, kept ONLY for the before / after evidence. It scanned the outer half of a row for >= 200 runs of the
#                 delivered alpha and took the minimum between the first two. Three false passes: a bracket fused with the glyph is ONE run
#                 (no second run -> row skipped -> 0); an empty sample has no runs (-> 0); a stroke still >= 200 at the half-image boundary is
#                 never closed, so it is dropped (-> 0). It also returned 0 when no row had a pair at all.
#   gap_located - the fix. The strokes are LOCATED from the two parts rendered separately through the same master pipeline (glyph body alone,
#                 bracket modifier alone, same Lanczos size), with the SAME >= 200 stroke rule; the valley is then the minimum of the
#                 DELIVERED alpha strictly between the bracket stroke's inner end and the first glyph-body stroke beyond it, per row and side.
#                 Runs are closed at the row end (no half-image cut); the bracket run must start in that side's outer half but may run on.
#                 Body stroke inside the bracket run, or no column between them -> fused (255). Fewer than two measured pairs -> "unknown",
#                 which is a FAIL, never 0. The <= 16 threshold, the strict 2 px border rule and the > 8 refusal guard are not touched here.
# tool-fix-r2 (Codex MAIN-189 tool-fix review, 12:26): the locator masks were trusted without checking that the located strokes are really
#                 in the composite, so a blank composite, or one missing its bracket or its body, read as a perfect gap (measured, 0). Now
#                 every sample also needs the composite to be >= 200 somewhere inside the located bracket run AND somewhere inside the
#                 located body run (same stroke rule, no new threshold); one missing stroke, or comp / body / mod of different sizes, makes
#                 the whole check "inconsistent" = FAIL. Consistency requirement: the locators must describe the composite being checked.
# CLI: python gp007_icon_gap.py <comp.png> <body.png> <mod.png> <row0:row1>  -> JSON summary on stdout, exit 0 = pass, 1 = fail / unknown /
#      inconsistent (alpha channel, or the grey value for L images).
import numpy as np
STROKE = 200            # unchanged from r3: what counts as a drawn stroke
MAX_VALLEY = 16         # unchanged from r3: bracket must stay visibly apart from the glyph
def valley_r3(a, rows):
    """worst (highest) alpha between the first two >= 200 runs from the left and from the right edge, over the given rows"""
    worst = 0
    for y in rows:
        for row in (a[y], a[y, ::-1]):
            runs, cur = [], None
            for x, v in enumerate(row[: len(row) // 2]):
                if v >= 200 and cur is None: cur = x
                if v < 200 and cur is not None: runs.append((cur, x)); cur = None
            if len(runs) >= 2: worst = max(worst, int(row[runs[0][1]:runs[1][0]].min()))
    return worst
def runs_ge(row, thr=STROKE):
    """[start, end) runs of row >= thr, closed at the row end"""
    m = np.concatenate(([0], (np.asarray(row) >= thr).astype(np.int8), [0])); d = np.diff(m)
    return list(zip(np.nonzero(d == 1)[0].tolist(), np.nonzero(d == -1)[0].tolist()))
def gap_located(comp, body, mod, rows, thr=STROKE, limit=MAX_VALLEY):
    """comp = delivered alpha, body / mod = alpha of the glyph body / bracket modifier rendered alone (same size). Returns
       {status: measured | unknown | inconsistent, pass, pairs, pairsLeft, pairsRight, fusedPairs, inconsistentPairs, worst, samples}.
       Sample columns count from that side's edge: modifierEnd = last bracket column (inclusive, as in Codex's MAIN-189 icons.json),
       bodyStart = first glyph-body column; compHasModifier / compHasBody = the located stroke is >= thr in the composite."""
    comp, body, mod = (np.asarray(x).astype(int) for x in (comp, body, mod)); S = []
    if not comp.shape == body.shape == mod.shape:
        return {"status": "inconsistent", "pass": False, "reason": "comp / body / mod sizes differ: %s %s %s" % (comp.shape, body.shape, mod.shape), "pairs": 0, "pairsLeft": 0,
                "pairsRight": 0, "fusedPairs": 0, "inconsistentPairs": 0, "worst": None, "limit": limit, "strokeAlpha": thr, "samples": S}
    n = comp.shape[1]
    for y in rows:
        for side in ("left", "right"):
            c, b, m = (comp[y], body[y], mod[y]) if side == "left" else (comp[y, ::-1], body[y, ::-1], mod[y, ::-1])
            mr = [r for r in runs_ge(m, thr) if r[0] < n // 2]
            if not mr: continue                                          # no bracket stroke on this side of this row
            ms, me = mr[0]; inb = np.nonzero(b >= thr)[0]
            if not len(inb[inb >= ms]): continue                         # no glyph-body stroke beyond the bracket in this row
            r0, r1 = next(r for r in runs_ge(b, thr) if r[1] > ms)       # the located body run (the one meeting / beyond the bracket)
            has = {"compHasModifier": bool(c[ms:me].max() >= thr), "compHasBody": bool(c[r0:r1].max() >= thr)}
            if ((inb >= ms) & (inb < me)).any(): S.append({"row": int(y), "side": side, "modifierEnd": int(me) - 1, "bodyStart": None, "valleyAlpha": 255, "fused": True, **has}); continue
            bs = int(inb[inb >= me][0])
            v = 255 if bs <= me else int(c[me:bs].min())                 # adjacent strokes: no column between them = fused
            S.append({"row": int(y), "side": side, "modifierEnd": int(me) - 1, "bodyStart": bs, "valleyAlpha": v, "fused": bs <= me, **has})
    pairs = len(S); worst = max((s["valleyAlpha"] for s in S), default=None); bad = [s for s in S if not (s["compHasModifier"] and s["compHasBody"])]
    status = "inconsistent" if bad else ("measured" if pairs >= 2 else "unknown")
    out = {"status": status, "pass": status == "measured" and worst <= limit, "pairs": pairs, "pairsLeft": sum(s["side"] == "left" for s in S),
           "pairsRight": sum(s["side"] == "right" for s in S), "fusedPairs": sum(s["fused"] for s in S), "inconsistentPairs": len(bad), "worst": worst, "limit": limit, "strokeAlpha": thr, "samples": S}
    if bad: out["reason"] = "located stroke missing from the composite: bracket %d, body %d sample(s)" % (sum(not s["compHasModifier"] for s in bad), sum(not s["compHasBody"] for s in bad))
    return out
if __name__ == "__main__":
    import sys, json
    from PIL import Image
    def alpha(p):
        im = Image.open(p); return np.asarray(im.getchannel("A") if "A" in im.getbands() else im.convert("L"))
    a0, a1 = (int(x) for x in sys.argv[4].split(":")); r = gap_located(*(alpha(p) for p in sys.argv[1:4]), range(a0, a1)); r.pop("samples")
    print(json.dumps(r, ensure_ascii=False)); sys.exit(0 if r["pass"] else 1)
