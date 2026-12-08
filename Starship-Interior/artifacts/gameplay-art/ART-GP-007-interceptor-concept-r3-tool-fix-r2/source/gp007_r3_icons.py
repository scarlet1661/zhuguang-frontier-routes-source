# ART-GP-007 r3 (Claude, MAIN-187 item 3): re-renders ONLY the 20 component-glyph size files that missed the strict 2 px transparent border
# (gp007-r2-review.json remainingStrict2pxFailures): degraded 48 px, failed 48 px, isolated 64 + 48 px, for the five components. The fix is
# the state modifiers' common margin, not clipping: the underline, the slash and the two brackets move inward in the 64-unit frame so the
# Lanczos tails no longer reach the outer 2 px - no border pixel is cleared, the r2 "> 8 is refused" guard is untouched and unused here.
# The component glyph bodies (k = 0.66, centre (32, 29)) are unchanged, so state bodies stay the same size. normal glyphs, the hostile
# family and every size not listed are NOT re-rendered (their r1 / r2 bytes stay authoritative). The drawing helper and glyph functions are
# copied verbatim from gp007_icons.py; with zero inset this script must reproduce the r1 bytes of the 20 files (checked by --selftest).
# Brackets: at the r1 stroke weight (4.2) the inset that clears the border (3.0) leaves the left bracket fused with the propulsion nacelle
# (alpha valley 105 / 255 at 48 px) - so the bracket modifier alone is drawn at 3.6 with a 2.5 inset (valley <= 4, as r1). Underline and
# slash keep 4.2 and move in by 1.0. Probe results that led here are in the README.
# r3-tool-fix (MAIN-189): the gap check is now gp007_icon_gap.gap_located - strokes located from the body and the bracket rendered alone
# (same pipeline), valley read on the delivered alpha, fused = 255, fewer than two pairs = unknown = fail. The r3 valley() passed fused,
# empty and half-boundary-unclosed samples as 0, and the "valley <= 4" above was wrong: 48 px propulsion isolated measures 11 (row 16, left),
# still <= 16. Geometry, insets, weights, threshold and PNG bytes are unchanged; this copy only re-checks.
# tool-fix-r2: gap_located also requires every located stroke to be present in the composite (else "inconsistent" = fail); code here unchanged
# except the gapCheck text in the JSON.
# Usage: python gp007_r3_icons.py <out dir> <r1 icons dir> [--inset-underline U] [--inset-slash S] [--inset-brackets B] [--bracket-weight W]
import sys, os, math, json, hashlib, argparse
import numpy as np
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gp007_icon_gap import valley_r3, gap_located
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("r1"); ap.add_argument("--inset-underline", type=float, default=1.0); ap.add_argument("--inset-slash", type=float, default=1.0)
ap.add_argument("--inset-brackets", type=float, default=2.5); ap.add_argument("--bracket-weight", type=float, default=3.6); A = ap.parse_args(); OUT = A.out
S = 512; K = S / 64.0; W = 4.2 * K
class G:                                                       # verbatim helper from gp007_icons.py (r1 / r2)
    def __init__(s, k=1.0, c=(32, 32)): s.im = Image.new("L", (S, S), 0); s.d = ImageDraw.Draw(s.im); s.k, s.c = k, c
    def P(s, x, y): return ((s.c[0] + (x - 32) * s.k) * K, (s.c[1] + (y - 32) * s.k) * K)
    def dot(s, x, y, r=None):
        r = (W / 2) if r is None else r * K; cx, cy = s.P(x, y); s.d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    def line(s, pts, w=None):
        w = W if w is None else w * K; q = [s.P(*p) for p in pts]; s.d.line(q, fill=255, width=int(round(w)), joint="curve")
        for p in (q[0], q[-1]): r = w / 2; s.d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=255)
    def poly(s, pts, w=None): s.line(list(pts) + [pts[0]], w)
    def arc(s, cx, cy, r, a0, a1, w=None, n=48):
        s.line([(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], w)
    def png(s, px):
        im = Image.new("RGBA", (px, px), (255, 255, 255, 0)); im.putalpha(s.im.resize((px, px), Image.LANCZOS)); return im
def g_prop(g):
    g.poly([(4, 23), (28, 23), (28, 41), (4, 41)]); g.line([(28, 27), (38, 19), (38, 45), (28, 37)])
    g.line([(45, 21), (59, 32), (45, 43)]); g.line([(45, 32), (52, 32)], w=3.0)
def g_sens(g):
    g.arc(28, 30, 19, 45, 225); g.line([(15, 17), (41, 43)], w=2.6); g.line([(28, 30), (43, 15)]); g.dot(44, 14, 3.6)
    g.line([(28, 49), (28, 57)]); g.line([(18, 58), (38, 58)])
def g_power(g): g.line([(38, 4), (19, 35), (34, 35), (25, 60)])
def g_cool(g):
    g.line([(6, 54), (58, 54)])
    for x in (10, 21, 32, 43, 54): g.line([(x, 54), (x, 14)])
def g_weap(g): g.line([(6, 46), (46, 46)]); g.arc(26, 46, 15, 180, 360); g.line([(33, 35), (58, 21)])
COMP = [("propulsion", g_prop), ("sensor", g_sens), ("power", g_power), ("cooling", g_cool), ("weapon", g_weap)]
def modifier(h, mod, iu, isl, ib, bw=None):
    """state modifiers in the full 64 frame; r1 geometry at zero inset and bw=None (stroke 4.2)"""
    if mod == "underline": h.line([(16, 57 - iu), (48, 57 - iu)])
    if mod == "slash": h.line([(9 + isl, 57 - isl), (55 - isl, 7 + isl)])
    if mod == "brackets":
        h.line([(13 + ib, 5 + ib), (5 + ib, 5 + ib), (5 + ib, 59 - ib), (13 + ib, 59 - ib)], bw); h.line([(51 - ib, 5 + ib), (59 - ib, 5 + ib), (59 - ib, 59 - ib), (51 - ib, 59 - ib)], bw)
def master(fn, mod, iu, isl, ib, bw=None):
    g = G(.66, (32, 29)); fn(g); h = G.__new__(G); h.im, h.d, h.k, h.c = g.im, g.d, 1.0, (32, 32); modifier(h, mod, iu, isl, ib, bw); return g
def parts(fn, mod, iu, isl, ib, bw=None):
    """glyph body and modifier each rendered ALONE through the master pipeline - only to locate the strokes for the gap check"""
    b = G(.66, (32, 29)); fn(b); h = G(); modifier(h, mod, iu, isl, ib, bw); return b, h
TARGETS = {"degraded": ("underline", (48,)), "failed": ("slash", (48,)), "isolated": ("brackets", (64, 48))}   # exactly remainingStrict2pxFailures
def sha_png(im):
    import io
    b = io.BytesIO(); im.save(b, format="PNG"); return hashlib.sha256(b.getvalue()).hexdigest()
def border(a, n): return int(max(a[:n].max(), a[-n:].max(), a[:, :n].max(), a[:, -n:].max()))
# ---------------------------------------------------------------- self-test: zero inset reproduces the r1 bytes of the 20 files
self_test = {}
for ck, fn in COMP:
    for st, (mod, sizes) in TARGETS.items():
        g = master(fn, mod, 0, 0, 0)
        for px in sizes:
            k = "dmg_%s_%s" % (ck, st); r1 = os.path.join(A.r1, str(px), k + ".png"); self_test["%d/%s" % (px, k)] = sha_png(g.png(px)) == hashlib.sha256(open(r1, "rb").read()).hexdigest()
assert all(self_test.values()), [k for k, v in self_test.items() if not v]
# ---------------------------------------------------------------- r3 render: only the 20 files (+ 24 px diagnostics of the 15 glyphs)
for px in (64, 48, 24): os.makedirs(os.path.join(OUT, str(px)), exist_ok=True)
ROWS = []
for ck, fn in COMP:
    for st, (mod, sizes) in TARGETS.items():
        k = "dmg_%s_%s" % (ck, st); g0 = master(fn, mod, 0, 0, 0); g = master(fn, mod, A.inset_underline, A.inset_slash, A.inset_brackets, A.bracket_weight)
        if mod == "brackets": pb, pm0 = parts(fn, mod, 0, 0, 0); _, pm3 = parts(fn, mod, A.inset_underline, A.inset_slash, A.inset_brackets, A.bracket_weight)
        for px in sizes + (24,):
            new = g.png(px); a1 = np.asarray(g0.png(px).getchannel("A")); a3 = np.asarray(new.getchannel("A"))
            row = {"key": k, "size": px, "delivered": px != 24, "before": {"edge1px": border(a1, 1), "border2px": border(a1, 2)}, "after": {"edge1px": border(a3, 1), "border2px": border(a3, 2)},
                   "alphaSumBefore": int(a1.sum()), "alphaSumAfter": int(a3.sum())}
            if mod == "brackets":
                rows = range(int(px * .3), int(px * .62)); ab, am0, am3 = (np.asarray(p.png(px).getchannel("A")) for p in (pb, pm0, pm3))
                row["bracketBodyValleyR3Legacy"] = {"before": valley_r3(a1.astype(int), rows), "after": valley_r3(a3.astype(int), rows)}       # old check, evidence only
                row["bracketBodyGap"] = {"before": gap_located(a1, ab, am0, rows), "after": gap_located(a3, ab, am3, rows)}
                if px != 24: assert row["bracketBodyGap"]["after"]["pass"], (k, px, {x: row["bracketBodyGap"]["after"][x] for x in ("status", "pairs", "worst")})   # measured, <= 16
            if px != 24: assert row["after"]["border2px"] == 0, (k, px, row)                             # strict, natural - nothing is cleared
            new.save(os.path.join(OUT, str(px), k + ".png")); row["sha256"] = hashlib.sha256(open(os.path.join(OUT, str(px), k + ".png"), "rb").read()).hexdigest(); ROWS.append(row)
json.dump({"insetUnits64Frame": {"underline": A.inset_underline, "slash": A.inset_slash, "brackets": A.inset_brackets}, "strokeUnits64Frame": {"glyphBodies": 4.2, "underline": 4.2, "slash": 4.2, "brackets": A.bracket_weight},
           "selfTestZeroInsetReproducesR1": self_test, "rows": ROWS,
           "rule": "strict: outer 2 px alpha 0 at the delivered sizes by geometry alone; no border pixel cleared; the > 8 refusal guard of r2 unchanged (not needed here)",
           "gapCheck": "r3-tool-fix: gp007_icon_gap.gap_located on rows int(0.3 px)..int(0.62 px) - strokes (alpha >= 200) located from the body and the bracket rendered alone, valley = min delivered alpha between them; fused = 255; < 2 pairs = unknown = fail; tool-fix-r2: every located bracket / body stroke must also be >= 200 in the composite, else inconsistent = fail; pass = measured and worst <= 16 at 64 / 48 px (24 px diagnostic). bracketBodyValleyR3Legacy is the old check, kept as evidence only"},
          open(os.path.join(OUT, "r3-icons.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("R3_ICONS_OK", len([r for r in ROWS if r["delivered"]]), "files;", "inset", A.inset_underline, A.inset_slash, A.inset_brackets)
