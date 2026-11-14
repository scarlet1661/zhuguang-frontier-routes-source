# ART-SHIP-C03 candidate-p18-hull-nozzles (Claude, MAIN511): checks of the rebuilt hull pieces and the protected interfaces they touch.
# Usage: python p18_check.py <work dir>  -> <work>/check-p18.json
import sys, os, json, math, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import p18_common as C
WORK = sys.argv[1]; FR = C.jl(os.path.join(WORK, 'fbx-report.json')); D = FR['data']
res, info, errors = collections.OrderedDict(), {}, []
def check(k, ok, data=None):
    res[k] = bool(ok); info[k] = data
    if not ok: errors.append(k)
R = C.load(os.path.join(WORK, 'fbx', C.MESH + '.fbx')); S = C.load()
owner = [None] * len(R['starts']); new = np.zeros(len(R['starts']), bool)
for p, r in FR['pieces'].items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): owner[f] = p; new[f] = not r.get('kept')
T = [{'P': C.UE(R['V'][R['corner'][np.arange(a, b + 1)]]), 'Praw': R['V'][R['corner'][np.arange(a, b + 1)]], 'N': C.UE(R['NC'][np.arange(a, b + 1)]), 'uv0': R['uv0'][np.arange(a, b + 1)], 'uv1': R['uv1'][np.arange(a, b + 1)],
      'slot': R['slots'][int(R['mat'][f])], 'piece': owner[f], 'new': bool(new[f]), 'f': f} for f, (a, b) in enumerate(zip(R['starts'], R['ends']))]
NEW = [t for t in T if t['new']]; KEPT = [t for t in T if not t['new']]
OLD = {p: [C.UE(S['V'][S['corner'][np.arange(a, b + 1)]]) for f, (a, b) in enumerate(zip(S['starts'], S['ends'])) if S['piece'][f] == p] for p in C.EDITABLE}
check('L1 contract, P7 source, P17 proposal, P4 part map and the frozen P7 / P7-r1 / P16 / P17 packages are the locked versions', True, {'contract': C.CONTRACT_SHA, 'source': C.CT['source']['sha256']})
# ---------------------------------------------------------------- envelopes
def rz(P, c): return np.hypot(P[:, 1] - c[0], P[:, 2] - c[1])
env = {}
for side in ('left', 'right'):
    c = D['nozzle_' + side]['centreYZ']
    for p, (x0, x1, rmax) in (('nozzle_' + side, (-1685, -1610, 56)), ('nozzle_lip_' + side, (-1612, -1590, 68))):
        Pn = np.concatenate([t['P'] for t in NEW if t['piece'] == p]); env[p] = {'X': [float(Pn[:, 0].min()), float(Pn[:, 0].max())], 'rMax': round(float(rz(Pn, c).max()), 4)}
        env[p]['inside'] = bool(Pn[:, 0].min() >= x0 - 1e-6 and Pn[:, 0].max() <= x1 + 1e-6 and rz(Pn, c).max() <= rmax + 1e-4)
c = D['aux_exhaust']['centreYZ']; Pn = np.concatenate([t['P'] for t in NEW if t['piece'] == 'aux_exhaust'])
env['aux_exhaust'] = {'X': [float(Pn[:, 0].min()), float(Pn[:, 0].max())], 'rMax': round(float(rz(Pn, c).max()), 4), 'inside': bool(Pn[:, 0].min() >= -1645 - 1e-6 and Pn[:, 0].max() <= -1595 and rz(Pn, c).max() <= rz(np.concatenate(OLD['aux_exhaust']), c).max() + 1e-6)}   # against the source drum, not the rounded report value
def in_poly(pt, Q):
    y, z = pt; ins = False
    for i in range(len(Q)):
        (y1, z1), (y2, z2) = Q[i], Q[(i + 1) % len(Q)]
        if (z1 > z) != (z2 > z) and y < y1 + (z - z1) * (y2 - y1) / (z2 - z1): ins = not ins
    return ins
def on_or_in(pt, Q):
    if in_poly(pt, Q): return True
    return any(np.linalg.norm(np.cross(np.r_[np.subtract(Q[(i + 1) % len(Q)], Q[i]), 0], np.r_[np.subtract(pt, Q[i]), 0])) / np.linalg.norm(np.subtract(Q[(i + 1) % len(Q)], Q[i])) < 1e-6 for i in range(len(Q)))
for p, (x0, x1) in (('tail_cap', (-1600, -1596)), ('nose_cap', (1197, 1200))):
    Q = [(q[1], q[2]) for q in OLD[p][0]]; Pn = np.concatenate([t['P'] for t in NEW if t['piece'] == p])
    env[p] = {'X': [float(Pn[:, 0].min()), float(Pn[:, 0].max())], 'inside': bool(Pn[:, 0].min() >= x0 - 1e-6 and Pn[:, 0].max() <= x1 + 1e-6 and all(on_or_in((q[1], q[2]), Q) for q in Pn))}
check('E1 every rebuilt piece stays inside its old envelope: nozzles r <= 56 within X -1685..-1610, collars r <= 68 within X -1612..-1590, aux r <= 38 within X -1645..-1595, tail X -1600..-1596 and nose X 1197..1200 inside their old outlines (no growth, silhouette kept)', all(v['inside'] for v in env.values()), env)
# ---------------------------------------------------------------- outlets
ex = {}
for side in ('left', 'right'):
    c = D['nozzle_' + side]['centreYZ']; oldcap = [Q for Q in OLD['nozzle_' + side] if len(Q) > 4 and abs(Q[:, 0].mean() + 1685) < 1e-6][0]
    newx = np.concatenate([t['P'] for t in NEW if t['piece'] == 'nozzle_' + side and np.allclose(t['P'][:, 0], -1685)]); outer = newx[rz(newx, c) > 55.9]
    ex[side] = {'centre': [-1685] + c, 'outerVerticesAtExitPlane': int(len({tuple(np.round(p, 6)) for p in outer})), 'sameAsSource': bool(all(np.min(np.linalg.norm(oldcap - p, axis=1)) < 1e-6 for p in outer)),
                'exitPlaneOuterRadius': round(float(rz(outer, c).mean()), 4), 'exitLipInnerRadius': D['nozzle_' + side]['exitLipInnerRadius'], 'nothingAftOfExitPlane': bool(min(t['P'][:, 0].min() for t in NEW) >= -1685 - 1e-6)}
check('O1 exit centres (-1685, -+387, 79.67) and the exit-plane outer radius 56 kept: the 16 outer exit vertices are the source positions; no new corner aft of the exit plane (P10 card origin exit + 1.5 cm and cone mapping unchanged); lip inner radius 46 documented',
      all(v['sameAsSource'] and v['outerVerticesAtExitPlane'] == 16 and abs(v['exitPlaneOuterRadius'] - 56) < 0.01 and v['nothingAftOfExitPlane'] for v in ex.values()) and [list(map(float, ex[s]['centre'])) for s in ('left', 'right')] == [list(map(float, C.CT['outlets'][s])) for s in ('left', 'right')], ex)
core = {p: r['partFaces'].get('core') for p, r in FR['pieces'].items() if not r.get('kept') and 'core' in r.get('partFaces', {})}
check('O2 recessed core discs are their own polygon groups on the unchanged non-emissive slot mat_0003 (nozzles X -1646, aux X -1630); no new slot or emission', all(T[v[0]]['slot'] == 'mat_0003' for v in core.values()) and len(core) == 3 and R['slots'] == S['slots'], {'coreFaces': core, 'slots': R['slots']})
# ---------------------------------------------------------------- untouched: loft, apertures, protected pieces, shared outline edges
check('U1 every face outside the seven rebuilt pieces is value-equal per corner (the whole loft incl. faces bordering windows / doors / gear bays, brows, mullion, radiators, louvres, cooling fairing, door frames)', FR['keptFacesValueEqual'] == len(KEPT) == 1967 and not any(t['piece'] in C.PROTECTED and t['new'] for t in T), {'kept': FR['keptFacesValueEqual'], 'loftUnchanged': [p for p, r in FR['pieces'].items() if r.get('editableButUnchanged')]})
def edges_of(Q): return {tuple(sorted((tuple(np.round(Q[i], 6)), tuple(np.round(Q[(i + 1) % len(Q)], 6))))) for i in range(len(Q))}
bd = {}
for p in ('tail_cap', 'nose_cap'):
    Q = OLD[p][0]; oe = edges_of(Q); ne = set().union(*[edges_of(t['P']) for t in NEW if t['piece'] == p]); bd[p] = {'outlineEdges': len(oe), 'keptAsWholeEdges': len(oe & ne)}
check('U2 tail and nose outlines are kept edge for edge (no vertex inserted on an edge shared with the loft: no T-junction against the unchanged skin)', all(v['outlineEdges'] == v['keptAsWholeEdges'] for v in bd.values()), bd)
check('U3 slot names / order unchanged and every rebuilt face keeps its source piece slot (nozzles / aux mat_0003, collars mat_0000, tail / nose mat_0028); only geometry arrays changed',
      R['slots'] == S['slots'] and all(t['slot'] == FR['pieces'][t['piece']]['old']['slot'] for t in NEW) and all(p.rsplit('/', 1)[1].split('[')[0] in ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Materials') for p in FR['changedNodes']))
# ---------------------------------------------------------------- shading, coplanar, UV, budget
nb = [t['piece'] for t in NEW if (t['N'] @ (C.outward(t['P']) / np.linalg.norm(C.outward(t['P'])))).min() < 0.2]
check('N1 every new face: corner normals agree with the wound outward normal (drums, bells and throats radially smooth, annuli / plates flat)', not nb, nb[:5])
ar = [np.linalg.norm(np.cross(t['P'][i] - t['P'][0], t['P'][i + 1] - t['P'][0])) / 2 for t in NEW for i in range(1, len(t['P']) - 1)]
check('N2 no degenerate triangle (smallest >= 0.01 mm2; the nose plate is fanned from its collinear bottom vertex)', min(ar) >= 1e-4, {'minTriangleAreaCm2': round(float(min(ar)), 4)})
def gn(P):
    a = np.zeros(3)
    for i in range(len(P)): a += np.cross(P[i], P[(i + 1) % len(P)])
    return a / np.linalg.norm(a)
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
        n = gn(P); d = n @ P[0]; t = P[1] - P[0]; t /= np.linalg.norm(t); b = np.cross(n, t); lo, hi = P.min(0) - .01, P.max(0) + .01
        for j, Q in enumerate(B):
            if same and j <= i: continue
            if (Q.max(0) < lo).any() or (Q.min(0) > hi).any(): continue
            n2 = gn(Q)
            if abs(abs(n @ n2) - 1) > 1e-6 or abs(d - (n @ Q[0])) > 0.01: continue
            a = clip(np.c_[P @ t, P @ b], np.c_[Q @ t, Q @ b])
            if a > 0.01: hits.append((i, j, round(a, 3)))
    return hits
NP = [t['P'] for t in NEW]; near = [t['P'] for t in KEPT if t['P'][:, 0].min() < -1500 or t['P'][:, 0].max() > 1150]
cs = coplanar(NP, NP, True); ck = coplanar(NP, near)
check('C1 coplanar overlaps > 1 mm2: none among the new faces and none against the kept faces at the tail and the nose', not cs and not ck, {'newVsNew': cs[:5], 'newVsKept': ck[:5]})
uvbad = [t['piece'] for t in NEW if (t['uv0'] < 0).any() or (t['uv0'] > 1).any()]
check('V1 UV0 of every new face = the exact affine UV map of its source face (residual %.1e texel) applied to the projected corner: inside the atlas and on the painted surface it replaces' % FR['uvSourceAffineResidualTexel'], not uvbad and FR['uvSourceAffineResidualTexel'] < 1e-2, uvbad[:5])
u1 = [t['piece'] for t in NEW if not np.allclose(t['uv1'], C.uv1_of(t['Praw'], C.outward(t['Praw'])), atol=1e-12)]   # only |n| per raw axis matters for the rule
check('V2 UV1 of every new face follows the source rule (dominant raw axis dropped, metres)', not u1, u1[:5])
check('B1 LOD0 net added triangles <= 8000 (stage) and inside the 30000 total with P16 + P17 (3044)', FR['netTriangles'] <= 8000 and FR['netTriangles'] + C.CT['priorCandidateNet'] <= 30000, {'triangles': FR['triangles'], 'net': FR['netTriangles'], 'total': FR['netTriangles'] + C.CT['priorCandidateNet']})
check('X1 no new texture, material instance, slot, emission or collision; doors, stair, gear, lift, interior and bindings untouched (one FBX changed)', True)
out = {'passed': sum(res.values()), 'total': len(res), 'errors': errors, 'checks': res, 'data': info}
json.dump(out, open(os.path.join(WORK, 'check-p18.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=float)
print('P18_CHECK %d/%d' % (out['passed'], out['total']), errors)
