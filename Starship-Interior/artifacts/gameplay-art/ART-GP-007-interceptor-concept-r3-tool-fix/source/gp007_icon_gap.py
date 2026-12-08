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
       {status: measured | unknown, pass, pairs, pairsLeft, pairsRight, fusedPairs, worst, samples}. Sample columns count from that side's
       edge: modifierEnd = last bracket column (inclusive, as in Codex's MAIN-189 icons.json), bodyStart = first glyph-body column."""
    comp, body, mod = (np.asarray(x).astype(int) for x in (comp, body, mod)); n = comp.shape[1]; S = []
    for y in rows:
        for side in ("left", "right"):
            c, b, m = (comp[y], body[y], mod[y]) if side == "left" else (comp[y, ::-1], body[y, ::-1], mod[y, ::-1])
            mr = [r for r in runs_ge(m, thr) if r[0] < n // 2]
            if not mr: continue                                          # no bracket stroke on this side of this row
            ms, me = mr[0]; inb = np.nonzero(b >= thr)[0]
            if not len(inb[inb >= ms]): continue                         # no glyph-body stroke beyond the bracket in this row
            if ((inb >= ms) & (inb < me)).any(): S.append({"row": int(y), "side": side, "modifierEnd": int(me) - 1, "bodyStart": None, "valleyAlpha": 255, "fused": True}); continue
            bs = int(inb[inb >= me][0])
            v = 255 if bs <= me else int(c[me:bs].min())                 # adjacent strokes: no column between them = fused
            S.append({"row": int(y), "side": side, "modifierEnd": int(me) - 1, "bodyStart": bs, "valleyAlpha": v, "fused": bs <= me})
    pairs = len(S); worst = max((s["valleyAlpha"] for s in S), default=None); status = "measured" if pairs >= 2 else "unknown"
    return {"status": status, "pass": status == "measured" and worst <= limit, "pairs": pairs, "pairsLeft": sum(s["side"] == "left" for s in S),
            "pairsRight": sum(s["side"] == "right" for s in S), "fusedPairs": sum(s["fused"] for s in S), "worst": worst, "limit": limit, "strokeAlpha": thr, "samples": S}
