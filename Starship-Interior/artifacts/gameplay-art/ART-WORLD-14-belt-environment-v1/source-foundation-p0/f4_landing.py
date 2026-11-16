# ART-WORLD-14 candidate-foundation-p0 (Claude, MAIN574 backup): where the decks, the runtime pad and the installed cut face land on the mother rock.
# For each footprint (deck 008 / 009 and cut face 004 from the installed triangles; the runtime pad from Foundation574/runtime-pad.json) a 1 m grid of points
# at the item's lowest z is cast straight down onto the rock's upward-facing triangles (exact barycentric hit, highest hit wins). Reported per item: share of
# the footprint with rock within 10 cm (seated), within 1 m, the gap range, and the share with no rock below at all. Also the screen size of the largest
# gap at the native approach exterior (same eye / focal as f4_render.py), which decides whether a pedestal would be visible at normal distance.
# Usage: python f4_landing.py <f4 build dir> <m1 dir> <out json>
import sys, os, json, math
import numpy as np
LD, M1, OUTJ = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
CT = json.load(open(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-mother-rock-main574.json'), encoding='utf-8-sig'))
PADP = [s['path'] for s in CT['sources'] if s['path'].endswith('runtime-pad.json')][0]; PAD = json.load(open(PADP, encoding='utf-8-sig'))
R = np.load(os.path.join(LD, 'candidate-render.npz'))['tris'].astype(float); Z = np.load(os.path.join(M1, 'scene', 'scene.npz'), allow_pickle=True)
FR = json.load(open(os.path.join(LD, 'ship-frame.json'), encoding='utf-8')); EX = FR['views']['approach-exterior']
n = np.cross(R[:, 1] - R[:, 0], R[:, 2] - R[:, 0]); up = R[n[:, 2] > 1e-9]; A, B, C = up[:, 0], up[:, 1], up[:, 2]
lo2, hi2 = up[:, :, :2].min(1), up[:, :, :2].max(1)
def top(x, y):                                                        # highest rock surface z under (x, y), or None
    c = np.where((lo2[:, 0] <= x) & (hi2[:, 0] >= x) & (lo2[:, 1] <= y) & (hi2[:, 1] >= y))[0]; best = None
    for i in c:
        a, b, cc = A[i], B[i], C[i]; d = (b[1] - cc[1]) * (a[0] - cc[0]) + (cc[0] - b[0]) * (a[1] - cc[1])
        l1 = ((b[1] - cc[1]) * (x - cc[0]) + (cc[0] - b[0]) * (y - cc[1])) / d; l2 = ((cc[1] - a[1]) * (x - cc[0]) + (a[0] - cc[0]) * (y - cc[1])) / d; l3 = 1 - l1 - l2
        if min(l1, l2, l3) >= -1e-9:
            z = l1 * a[2] + l2 * b[2] + l3 * cc[2]; best = z if best is None or z > best else best
    return best
def foot(tris):                                                       # grid points under an installed row: the LOWEST surface hit at each (x, y) (winding-independent:
    pts = []; lo, hi = tris[:, :, :2].min((0, 1)), tris[:, :, :2].max((0, 1))   # the placed scene triangles carry the mirrored raw winding)
    for x in np.arange(math.ceil(lo[0] / 100) * 100, hi[0] + 1, 100.0):
        for y in np.arange(math.ceil(lo[1] / 100) * 100, hi[1] + 1, 100.0):
            zs = []
            for a, b, c in tris:
                d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
                if abs(d) < 1e-6: continue
                l1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d; l2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d
                if min(l1, l2, 1 - l1 - l2) >= -1e-9: zs.append(l1 * a[2] + l2 * b[2] + (1 - l1 - l2) * c[2])
            if zs: pts.append((x, y, min(zs)))
    return pts
E0 = R[:, 0]; E1 = R[:, 1] - R[:, 0]; E2 = R[:, 2] - R[:, 0]
def hidden(p, eye):                                                   # does the rock cut the segment p -> eye (Moller-Trumbore, all triangles)?
    d = eye - p; L = np.linalg.norm(d); d = d / L; h = np.cross(d, E2); a = np.einsum('ij,ij->i', E1, h); ok = np.abs(a) > 1e-9
    f = np.where(ok, 1.0 / np.where(ok, a, 1.0), 0.0); s = p - E0; u = f * np.einsum('ij,ij->i', s, h); q = np.cross(s, E1); v = f * (q @ d); t = f * np.einsum('ij,ij->i', E2, q)
    return bool(np.any(ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1.0) & (t < L - 1.0)))
def stats(pts):
    g = []; none = 0
    for x, y, z in pts:
        t = top(x, y)
        if t is None: none += 1
        else: g.append(z - t)
    g = np.array(g); N = len(pts); far = np.array([p for p, gg in zip(pts, [top(p[0], p[1]) for p in pts]) if gg is not None])
    eye, f = np.array(EX['eyeUeCm']), np.array(EX['forward']); fpx = 640 / math.tan(math.radians(EX['fovH']) / 2); dist = float(((far - eye) @ f).mean()) if len(far) else None
    gp = [(x, y, z, z - top(x, y)) for x, y, z in pts if top(x, y) is not None]; gp = [q for q in gp if q[3] > 10][::7]       # every 7th gap point (> 10 cm), mid-gap
    occ = [hidden(np.array([x, y, z - gg / 2]), eye) for x, y, z, gg in gp]
    return {'gapSamplesChecked': len(occ), 'gapSamplesHiddenByRockFromApproachExteriorShare': round(sum(occ) / len(occ), 3) if occ else None,'points': N, 'seatedWithin10cmShare': round(float((g <= 10).sum() / N), 3), 'within1mShare': round(float((g <= 100).sum() / N), 3), 'noRockBelowShare': round(none / N, 3),
            'gapCm': [round(float(g.min()), 1), round(float(np.median(g)), 1), round(float(g.max()), 1)] if len(g) else None,
            'largestGapPxAtApproachExterior': round(float(g.max()) / dist * fpx, 2) if len(g) and dist else None, 'meanDepthFromApproachExteriorM': round(dist / 100, 1) if dist else None}
out = {}
for row in ('belt_mine/008', 'belt_mine/009', 'belt_mine/004'): out[row] = stats(foot(Z['b_tris'][Z['b_inst'] == row].astype(float)))
pb = PAD.get('boundsCm') or PAD.get('bounds') or PAD
lo, hi = np.array(pb['min'] if 'min' in pb else pb[0], float), np.array(pb['max'] if 'max' in pb else pb[1], float)
out['runtimePad'] = stats([(x, y, lo[2]) for x in np.arange(lo[0], hi[0] + 1, 100.0) for y in np.arange(lo[1], hi[1] + 1, 100.0)]); out['runtimePad']['boundsCm'] = [lo.tolist(), hi.tolist()]
json.dump({'rule': '1 m grid on each footprint at its own underside z, cast straight down onto the rock top; gap = underside - rock top', 'items': out},
          open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1)
print(json.dumps(out, indent=1))
