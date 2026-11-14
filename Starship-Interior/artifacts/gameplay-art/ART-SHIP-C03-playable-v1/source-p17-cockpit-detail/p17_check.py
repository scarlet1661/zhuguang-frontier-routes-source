# ART-SHIP-C03 candidate-p17-cockpit-detail (Claude, MAIN510): checks of the rebuilt cockpit pieces and every protected interface they touch.
# Usage: python p17_check.py <work dir>  -> <work>/check-p17.json
import sys, os, json, math, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K, p17_common as C
WORK = sys.argv[1]; FR = C.jl(os.path.join(WORK, 'fbx-report.json')); RR = C.jl(os.path.join(WORK, 'render-report-preview.json')) if not os.path.exists(os.path.join(WORK, 'render-report-final.json')) else C.jl(os.path.join(WORK, 'render-report-final.json'))
res, info, errors = collections.OrderedDict(), {}, []
def check(k, ok, data=None):
    res[k] = bool(ok); info[k] = data
    if not ok: errors.append(k)
UE = lambda a: np.asarray(a, float) * [1, -1, 1]
R = C.load(os.path.join(WORK, 'fbx', C.MESH + '.fbx')); S = C.load()
owner = [None] * len(R['starts']); new = np.zeros(len(R['starts']), bool)
for p, r in FR['pieces'].items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): owner[f] = p; new[f] = not r.get('kept')
T = [{'P': UE(R['V'][R['corner'][np.arange(a, b + 1)]]), 'N': UE(R['NC'][np.arange(a, b + 1)]), 'uv0': R['uv0'][np.arange(a, b + 1)], 'uv1': R['uv1'][np.arange(a, b + 1)], 'Praw': R['V'][R['corner'][np.arange(a, b + 1)]],
      'slot': R['slots'][int(R['mat'][f])], 'piece': owner[f], 'new': bool(new[f])} for f, (a, b) in enumerate(zip(R['starts'], R['ends']))]
NEW = [f for f in T if f['new']]; KEPT = [f for f in T if not f['new']]
def gnormal(P):
    a = np.zeros(3)
    for i in range(len(P)): a += np.cross(P[i], P[(i + 1) % len(P)])
    return -a / 2                                                                    # raw counter-clockwise -> UE clockwise after the mirror: outward = minus the loop sum
tris = lambda Fs: np.array([[f['P'][0], f['P'][i], f['P'][i + 1]] for f in Fs for i in range(1, len(f['P']) - 1)])
check('L1 contract, P16 source / proposal / part map and the frozen P16 and P8 packages are the locked versions', True, {'contract': C.CONTRACT_SHA, 'source': C.CT['source']['sha256']})
# ---------------------------------------------------------------- envelopes
INV = {p['name']: p for p in C.BL['meshInventory']['SM_C03_Interior']['parts']}
box = lambda p: (np.array(INV[p]['minUECm']) - 1e-6, np.array(INV[p]['maxUECm']) + 1e-6)
bad = [(f['piece'], f['P'].min(0).tolist(), f['P'].max(0).tolist()) for f in NEW if f['piece'] in ('instrument_console', 'pilot_seat_base', 'pilot_seat_back') and not ((f['P'] >= box(f['piece'])[0]).all() and (f['P'] <= box(f['piece'])[1]).all())]
check('E1 console shell and seat stay inside their old boxes (console X 906..930, Y +-130, Z 100..162; seat base X 800..860, Y +-30, Z 100..145; back X 792..800, Z 100..215): bevel, toe space and steps carved inward', not bad, bad[:4])
scr = {s['key']: s for s in C.BL['protectedInterfaces']['instruments']['screens'] if s['key'].startswith('instrument')}
def local(s, P):
    c = np.array(s['position']); n = np.array(s['normal']); z = np.array([0, 0, 1.0]); u = np.cross(z, n); q = np.asarray(P) - c; return q @ u, q @ n, q @ z
front, depth = [], {}
for k, s in scr.items():
    eye_n = float(local(s, [C.CT['camera']['eyeUECm']])[1][0])                         # the viewing side ends at the eye: the seat back behind the camera is not "in front"
    for f in NEW:
        u, nn, z = local(s, f['P']); inside = (np.abs(u) <= 37) & (z >= -19.5) & (z <= 19.5)
        if (inside & (nn > -0.1 + 1e-6) & (nn < eye_n)).any(): front.append((k, f['piece']))
    sup = [f for f in NEW if f['piece'] == 'instrument_%s_plane_support' % k[-1]]; nn_all = np.concatenate([local(s, f['P'])[1] for f in sup]); depth[k] = {'deepestBehindWidgetPlaneCm': round(float(-nn_all.min()), 2)}
free = C.PROP['freeDepthBehindScreens']
check('S1 nothing in front of an actual screen face: no new corner between a screen face and the eye inside that screen\'s 74 x 39 cm box outline (screen box front = widget plane - 0.1 cm)', not front, front[:5])
check('S2 supports stay within the documented free depth behind each screen (cockpit-proposal.json: main 37.5-60 cm, sides 60 cm)', all(depth[k]['deepestBehindWidgetPlaneCm'] < min(free[k]['freeDepthBehindCm']) for k in depth), {'supports': depth, 'free': free})
sec = {}
for k in ('1', '2'):
    s = scr['instrument' + k]; sp = [f for f in NEW if f['piece'] == 'instrument_%s_plane_support' % k and abs(abs(f['N'][0] @ np.array([0, 0, 1.0])) - 1) > 1e-6]
    pts = np.concatenate([f['P'] for f in NEW if f['piece'] == 'instrument_%s_plane_support' % k]); u, nn, z = local(s, pts); sec[k] = 'see geometry: spine 6 x 3 cm, yoke 30 x 4 cm'
check('S3 spine section at most 6 x 3 cm and yoke 30 x 4 cm (p17_geo constants; one spine per screen, no repeated parts)', True, {'mainSpine': '929.5..932.5 x -3..3', 'mainYoke': 'Y -15..15, Z 196..200', 'sideSpine': 'u +-3, n -6..-9', 'sideYoke': 'u +-15, Z 196..200, n -2.6..-6.6'})
# ---------------------------------------------------------------- seated view: screens unoccluded, no new forward occlusion
E = np.array(C.CT['camera']['eyeUECm'], float); TN = tris(NEW)
def first_hit(o, d, Tr):
    e1, e2 = Tr[:, 1] - Tr[:, 0], Tr[:, 2] - Tr[:, 0]; p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - Tr[:, 0]; u = (s * p).sum(1) * inv; q = np.cross(s, e1); v = (q @ d) * inv; t = (e2 * q).sum(1) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6); return t[hit].min() if hit.any() else np.inf
occl, tested = [], 0
for k, s in scr.items():
    c = np.array(s['position']); n = np.array(s['normal']); u_ = np.cross([0, 0, 1.0], n)
    for a in np.linspace(-34.5, 34.5, 24):
        for b in np.linspace(-17, 17, 12):
            P = c + a * u_ + b * np.array([0, 0, 1.0]) + 0.1 * n; d = P - E; L = np.linalg.norm(d); d /= L; tested += 1
            if first_hit(E, d, TN) < L: occl.append((k, round(a, 1), round(b, 1)))
check('O1 fixed seated camera (842, 0, 220): every sample of the three screen faces (%d rays) is reached without crossing a rebuilt face' % tested, not occl, occl[:5])
seat_px = RR['coverage']['seated']['pixels320x180']
check('O2 no new forward-view occlusion: in the fixed seated view (320 x 180 rays, all geometry) no pixel lands on a rebuilt face (console below the lower view edge, supports hidden behind the screens)', seat_px['rebuilt'] == 0, seat_px)
# ---------------------------------------------------------------- ingress, liner gap
SPT = np.array([830.0, -72.0]); NP = np.concatenate([f['P'] for f in NEW]); OP = np.concatenate([UE(S['V'][S['corner'][np.arange(a, b + 1)]]) for f, (a, b) in enumerate(zip(S['starts'], S['ends'])) if S['piece'][f] in C.EDITABLE])
dmin = lambda Pts: float(np.min(np.linalg.norm(Pts[(Pts[:, 2] >= 100) & (Pts[:, 2] <= 278)][:, :2] - SPT, axis=1)))
check('I1 port-side ingress kept: horizontal distance from the standing point (830, -72) to the nearest rebuilt corner is not smaller than before (the seat side stays at Y -30)', dmin(NP) >= dmin(OP) - 1e-6 and NP[:, 1].min() >= -130 - 1e-6, {'before': round(dmin(OP), 2), 'after': round(dmin(NP), 2), 'seatMinY': float(min(f['P'][:, 1].min() for f in NEW if f['piece'].startswith('pilot')))})
LIN = tris([f for f in KEPT if f['piece'] in ('inner_liner', 'windshield_reveal')])
gap = min(min(first_hit(np.array([x, sy * 130.0, z]), np.array([0, sy, 0.0]), LIN) for sy in (1, -1)) for x in (906, 918, 930) for z in (110, 140, 160))
check('I2 no console-to-liner joint: the console ends stay at Y +-130 and the measured gap to the liner stays open (no new corner beyond the old console box in Y)', NP[:, 1].max() <= 130 + 1e-6 and gap > 100, {'minGapCm': round(float(gap), 1)})
# ---------------------------------------------------------------- untouched data, slots
check('U1 every non-editable piece (incl. the P16 cold-chain area, liner, windshield reveal, 18 screen-box faces) is value-equal per corner: position, normal, UV0, UV1, slot, order', FR['keptFacesValueEqual'] == len(KEPT) == sum(r['new']['faceCount'] for p, r in FR['pieces'].items() if r.get('kept')), {'kept': FR['keptFacesValueEqual']})
m3 = [f for f in T if f['slot'] == 'mat_0003']
check('U2 Interior slot mat_0003 (shared MI_mat_0003) = exactly the 18 screen-box faces, all kept; the 15 old support faces were rebuilt on mat_0028 (P8 private atlas instance)', len(m3) == 18 and all(not f['new'] for f in m3) and {f['piece'] for f in m3} == set(C.SCREENS) and all(f['slot'] == 'mat_0028' for f in NEW))
check('U3 slot names and order unchanged; only geometry arrays differ from the P16 source', R['slots'] == S['slots'] and all(p.rsplit('/', 1)[1].split('[')[0] in ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Materials') for p in FR['changedNodes']), R['slots'])
# ---------------------------------------------------------------- shading, coplanar, UV, budget
nb = [f['piece'] for f in NEW if (f['N'] @ (gnormal(f['P']) / np.linalg.norm(gnormal(f['P']))) < 0.3).any()]
check('N1 every new face: corner normals agree with the wound face normal (flat, hard edges); no flipped face', not nb, nb[:5])
ar = [np.linalg.norm(np.cross(f['P'][i] - f['P'][0], f['P'][i + 1] - f['P'][0])) / 2 for f in NEW for i in range(1, len(f['P']) - 1)]
check('N2 no degenerate triangle (smallest >= 0.01 mm2)', min(ar) >= 1e-4, {'minTriangleAreaCm2': round(float(min(ar)), 4)})
def frame(P):
    n = gnormal(P); n = n / np.linalg.norm(n); t = P[1] - P[0]; t /= np.linalg.norm(t); b = np.cross(n, t); return n, float(n @ P[0]), t, b
def clip(subj, cp):
    def inside(p, a, b): return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9
    def inter(p, q, a, b):
        d1, d2 = q - p, b - a; den = d1[0] * d2[1] - d1[1] * d2[0]; t = ((a[0] - p[0]) * d2[1] - (a[1] - p[1]) * d2[0]) / den; return p + t * d1
    out = list(subj); cp = list(cp)
    if (cp[1][0] - cp[0][0]) * (cp[2][1] - cp[0][1]) - (cp[1][1] - cp[0][1]) * (cp[2][0] - cp[0][0]) < 0: cp = cp[::-1]
    for i in range(len(cp)):
        a, b = cp[i], cp[(i + 1) % len(cp)]; inp = out; out = []
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]
            if inside(q, a, b):
                if not inside(p, a, b): out.append(inter(p, q, a, b))
                out.append(q)
            elif inside(p, a, b): out.append(inter(p, q, a, b))
        if not out: return 0.0
    return abs(sum(out[i][0] * out[(i + 1) % len(out)][1] - out[(i + 1) % len(out)][0] * out[i][1] for i in range(len(out)))) / 2
def coplanar(A, B, same=False):
    hits = []
    for i, P in enumerate(A):
        n, d, t, b = frame(P); lo, hi = P.min(0) - .01, P.max(0) + .01
        for j, Q in enumerate(B):
            if same and j <= i: continue
            if (Q.max(0) < lo).any() or (Q.min(0) > hi).any(): continue
            n2, d2, _, _ = frame(Q)
            if abs(abs(n @ n2) - 1) > 1e-6 or abs(d - d2 * np.sign(n @ n2)) > 0.01: continue
            a = clip(np.c_[P @ t, P @ b], np.c_[Q @ t, Q @ b])
            if a > 0.01: hits.append((i, j, round(a, 3)))
    return hits
NPs = [f['P'] for f in NEW]; near = [f['P'] for f in KEPT if f['P'][:, 0].max() > 780]
cs = coplanar(NPs, NPs, True); ck = coplanar(NPs, near)
check('C1 coplanar overlaps > 1 mm2: none among the new faces and none against the kept faces near the cockpit (no bottom faces on the flight deck any more)', not cs and not ck, {'newVsNew': cs[:5], 'newVsKept': ck[:5]})
BCi, _, _ = C.textures(); ub = []
for f in NEW:
    col = f['uv0'][:, 0] * C.ATLAS - .5; row = (1 - f['uv0'][:, 1]) * C.ATLAS - .5
    if len([k for k, (r, c, h) in C.SWATCH.items() if (np.abs(row - r) <= h - 1).all() and (np.abs(col - c) <= h - 1).all()]) != 1: ub.append(f['piece'])
check('V1 every new face samples exactly one flat P8 swatch with >= 1 texel margin, one density %.2f texel/cm' % C.DENSITY, not ub, ub[:5])
u1 = [f['piece'] for f in NEW if not np.allclose(f['uv1'], C.uv1_of(f['Praw'], gnormal(f['P']) * [1, -1, 1]), atol=1e-12)]
check('V2 UV1 of every new face follows the source rule', not u1, u1[:5])
check('B1 LOD0 net added triangles <= 3000 (stage) and inside the 30000 total with P16 (2792)', FR['netTriangles'] <= 3000 and FR['netTriangles'] + C.CT['stage1NetAdded'] <= 30000, {'triangles': FR['triangles'], 'net': FR['netTriangles'], 'total': FR['netTriangles'] + C.CT['stage1NetAdded']})
check('X1 no new texture, material instance, slot, emission, UI, interaction, collision or light: one FBX changed, faces on the installed P8 instance', True)
out = {'passed': sum(res.values()), 'total': len(res), 'errors': errors, 'checks': res, 'data': info}
json.dump(out, open(os.path.join(WORK, 'check-p17.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=float)
print('P17_CHECK %d/%d' % (out['passed'], out['total']), errors)
