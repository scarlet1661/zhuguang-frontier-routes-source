# 砾环 whole mother rock v6 (Claude): CUT planes + irregular hull chunks on top of the 721 station-side stage (N1-N3, roof lip, pad inlay kept).
# Concept: the whole mother rock is ONE thick slab between two parallel fracture planes that dip SOUTH (main fracture family):
#   top   : the big receding fracture face on the south side (replaces the upper south rim and its engraved grooves) - two panels, fold at x -150;
#   bottom: the same dip cuts the north-bottom edge, so the north shoulder's big face runs on under the belly.
# The high mass is the central ridge, thickened towards the north by a few irregular chunks (gaps between them keep intact old rock); at the rear
# the ridge is cut off obliquely and a stepped-out block sits beside the rear mouth, with a near lip on the mouth's north rim. The straight south
# belly crease is broken by an oblique cut and a hanging chunk; the flat south wall gets one oblique facet. Front (734 m): an irregular buttress on
# the mouth's north flank (inner face clear of the mouth wall, y >= 172).
# Limits kept: rock AABB (6 extreme vertices untouched), passage box X -500..500 Y -45..45 Z -5..35 free, no rock added inside the tunnel air.
# Usage: python r5_params.py <out json>
import os, sys, json, math
import numpy as np
def plane(n, p, keep):
    n = np.array(n, float); n /= np.linalg.norm(n); d = float(n @ np.array(p, float))
    if n @ np.array(keep, float) > d: n, d = -n, -d
    return [*n.tolist(), d]
box = lambda x0, x1, y0, y1, z0, z1: [[-1, 0, 0, -x0], [1, 0, 0, x1], [0, -1, 0, -y0], [0, 1, 0, y1], [0, 0, -1, -z0], [0, 0, 1, z1]]
rng = np.random.default_rng(7210)
def blob(c, r, n=16, flat=None):
    """irregular chunk: n points scattered over an ellipsoid shell (radii r) around c, each pulled in by 0..35 %; flat=(axis, value, side) clips
    points to a half-space (e.g. a flat top) - the convex hull (Blender) has many irregular facets"""
    P = []
    while len(P) < n:
        v = rng.normal(size=3); v /= np.linalg.norm(v); P.append(np.array(c) + v * np.array(r) * rng.uniform(0.65, 1.0))
    P = np.array(P)
    if flat:
        ax, val, side = flat; P[:, ax] = np.minimum(P[:, ax], val) if side == 'max' else np.maximum(P[:, ax], val)
    return P
def clamp(P, x=(-431.5, 370.5), y=(-330.5, 339.0), z=(-247.5, 245.5)):
    P = np.array(P, float); P[:, 0] = np.clip(P[:, 0], *x); P[:, 1] = np.clip(P[:, 1], *y); P[:, 2] = np.clip(P[:, 2], *z); return np.round(P, 3).tolist()
B = []
def add(name, P, **kw): B.append(dict(name=name, kind='add', points=clamp(P, **kw)))
def cut(name, planes): B.append(dict(name=name, kind='cut', planes=planes))
# ---- main fracture family (dip south): top-south faces and the parallel bottom-north face
cut('south fracture front', [plane((-0.05, -0.64, 1.0), (0, -40, 240), (0, -200, 400))] + box(-150, 400, -400, 60, -400, 400))
cut('south fracture rear', [plane((0.10, -0.70, 1.0), (-150, -40, 232), (-150, -200, 400))] + box(-500, -150, -400, 60, -400, 400))
cut('north bottom fracture', [plane((-0.05, -0.64, 1.0), (60, 300, -58), (60, 400, -400))] + box(-200, 400, 60, 400, -400, 40))
# ---- central ridge thickened towards the north: three irregular chunks with gaps (intact old rock between them)
# v7: chunks larger, flatter, buried deeper (a broad hump growing out of the ridge, not boulders on top); bottoms >= z 150 over the cavity
# v8: ONE buried mass per panel (front x -150..292, rear x -290..-150): bottom points sit 6 m inside the base top surface (sampled by vertical
# rays), top points 8 m above the shoulder plane; the shoulder plane cut then trims every top to ONE continuous north shoulder fracture face
# (two panels folding at x -150, the same fold as the south faces) -> asymmetric roof: steep receding south face, broad thick north shoulder.
BV = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'base721.npz')); BT = BV['V'][BV['F']]
def topz(x, y):
    a, b, c = BT[:, 0], BT[:, 1], BT[:, 2]; d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    with np.errstate(all='ignore'):
        l1 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d; l2 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
    l3 = 1 - l1 - l2; ok = (np.abs(d) > 1e-9) & (l1 >= 0) & (l2 >= 0) & (l3 >= 0); z = l1 * a[:, 2] + l2 * b[:, 2] + l3 * c[:, 2]
    return float(z[ok].max()) if ok.any() else None
def shoulder_mass(name, n, p0, xs, ys):
    n = np.array(n, float); n /= np.linalg.norm(n); P = []
    for x in xs:
        for y in ys:
            zt = topz(x, y)
            if zt is None or zt < 110: continue
            if x > 200 and y > 120: continue      # v10: keep the air pocket behind the 721 roof overhang (x 245-265, y 160-170, z 118-138) open
            zp = p0[2] - (n[0] * (x - p0[0]) + n[1] * (y - p0[1])) / n[2]
            if zp <= zt - 2: continue
            j = rng.uniform(-6, 6, 2); P.append((x + j[0], y + j[1], zt - 6.0)); P.append((x + j[0], y + j[1], zp + 8.0))
    add(name, P, x=(-404.0, 292.0), y=(20.0, 336.0), z=(104.0, 245.0)); return len(P)
NF, PF = (0.06, 0.315, 0.949), (100, 25, 234); NR, PR = (-0.08, 0.36, 0.93), (-150, 25, 222)
shoulder_mass('north shoulder mass front', NF, PF, np.linspace(-150, 292, 9), np.linspace(25, 330, 8))
shoulder_mass('north shoulder mass rear', NR, PR, np.linspace(-290, -150, 4), np.linspace(25, 300, 7))
cut('north shoulder face front', [plane(NF, PF, (100, 100, 400))] + box(-150, 400, 20, 400, 150, 400))
cut('north shoulder face rear', [plane(NR, PR, (-150, 100, 400))] + box(-500, -150, 20, 400, 150, 400))
# ---- rear: ridge cut off obliquely across the whole crest, a low wide block stepped out beside the rear mouth, near lip outside the opening
cut('rear ridge break', [plane((-0.75, -0.15, 0.64), (-300, 0, 170), (-500, 0, 400))] + box(-500, -200, -160, 340, -400, 400))
add('rear lip', [(-431, 98, -4), (-431, 150, -8), (-430, 100, 112), (-428, 160, 104), (-392, 97, 125), (-390, 165, 115), (-395, 98, -18),
                 (-380, 160, -24), (-420, 97, 55), (-405, 170, 50), (-370, 130, 60)], y=(96.5, 339.0))
cut('rear lower facet', [plane((-0.60, -0.35, -0.72), (-400, -150, -120), (-500, -300, -300))] + box(-500, -330, -400, 0, -400, -40))
# ---- belly: the straight south crease broken by an oblique cut (strike 35 deg to X) + one hanging chunk; one oblique facet on the south wall
cut('south crease oblique', [plane((0.40, -0.55, -0.73), (120, -100, -215), (200, -300, -400))] + box(-120, 400, -400, -20, -400, -50))
add('crease chunk', blob((-110, -95, -228), (70, 45, 16), 14), x=(-200.0, 370.5), z=(-247.5, -150.0))
cut('south wall facet', [plane((0.35, -0.85, -0.38), (120, -300, -20), (300, -400, -200))] + box(-60, 400, -400, -150, -400, 60))
# ---- front-south corner (shoulder view: the three parallel dark lines on the right wall, ledge undersides at x 290-347, y -185..-250, z 75-130):
# one clean leaning facet through the ledge roots (normal follows the corner's own lean, offset 355 m); kept clear of N1-N3 / roof block (y <= -150)
cut('front-south corner facet', [plane((0.66, -0.46, 0.59), (355 / 0.66, 0, 0), (600, -400, 300))] + box(240, 400, -400, -150, 30, 150))
# ---- front (734 m view): irregular buttress on the mouth's north flank
add('north front buttress', np.vstack([blob((330, 215, -50), (32, 40, 120), 20), [(275, 180, 60), (270, 250, 70), (270, 185, -170), (260, 250, -170)]]), x=(-431.5, 366.0), y=(174.0, 339.0), z=(-185.0, 100.0))
json.dump(dict(note='whole mother rock v6; base = 721 station-side stage geometry; adds unioned then cuts subtracted', blocks=B), open(sys.argv[1], 'w'), indent=1)
print('ok', len(B))
