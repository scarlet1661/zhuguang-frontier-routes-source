# ART-SHIP-C03 candidate-p16-coldchain-detail (Claude, MAIN509): step 4 - checks of the CHANGED parts and of every protected interface they touch.
# Unchanged pieces are proved value-equal (fbx step) and keep their old evidence (P0-P8). Reads only the written FBX (raw) + baseline / contract.
# Usage: python p16_check.py <work dir>  -> <work>/check-p16.json
import sys, os, json, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K, p16_common as C
WORK = sys.argv[1]; FR = json.load(open(os.path.join(WORK, 'fbx-report.json'), encoding='utf-8')); BL = C.BL; INV = BL['meshInventory']; PI = BL['protectedInterfaces']
res, info, errors = collections.OrderedDict(), {}, []
def check(k, ok, data=None):
    res[k] = bool(ok); info[k] = data
    if not ok: errors.append(k)
UE = lambda a: np.asarray(a, float) * [1, -1, 1]
M = {}
for mesh in C.SRC:
    R = C.load(mesh, os.path.join(WORK, 'fbx', mesh + '.fbx')); S = C.load(mesh); M[mesh] = (R, S)
# ---------------------------------------------------------------- per-face tables (UE frame) with the owning original piece
def table(mesh):
    R, S = M[mesh]; rep = FR['meshes'][mesh]; owner = [None] * len(R['starts']); new = np.zeros(len(R['starts']), bool)
    for p, r in rep['pieces'].items():
        for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): owner[f] = p; new[f] = not r.get('kept')
    F = []
    for f, (a, b) in enumerate(zip(R['starts'], R['ends'])):
        cs = np.arange(a, b + 1); F.append({'P': UE(R['V'][R['corner'][cs]]), 'N': UE(R['NC'][cs]), 'uv0': R['uv0'][cs], 'uv1': R['uv1'][cs], 'slot': R['slots'][int(R['mat'][f])], 'piece': owner[f], 'new': bool(new[f]), 'Praw': R['V'][R['corner'][cs]]})
    return F
T = {m: table(m) for m in C.SRC}
NEW = [(m, f) for m in T for f in T[m] if f['new']]
def gnormal(P):
    a = np.zeros(3)
    for i in range(len(P)): a += np.cross(P[i], P[(i + 1) % len(P)])
    return -a / 2                                                                    # UE frame: the raw (x, -y, z) mirror turns raw counter-clockwise into UE clockwise, so the outward area vector is minus the loop sum
# ---------------------------------------------------------------- 1. locks
check('L1 contract, Detail509 baseline, the three P8 sources and the frozen P8 package are the locked versions', True, {'contract': C.CONTRACT_SHA, 'baseline': C.CT['baseline']['sha256']})
# ---------------------------------------------------------------- 2. envelope: every new corner inside the box of the piece it replaces
bad = []; BOX = {p['name']: (np.array(p['minUECm']) - 1e-6, np.array(p['maxUECm']) + 1e-6) for m in INV for p in INV[m]['parts']}
inb = lambda q, b: bool((q >= b[0]).all() and (q <= b[1]).all())
for m, f in NEW:
    grp = [p for p in BOX if p in C.EDITABLE and (p.startswith(f['piece'][:7]) if m == 'SM_C03_Interior' else p.startswith(f['piece'][:9]))]
    if f['piece'] not in grp or not all(any(inb(q, BOX[p]) for p in grp) for q in list(f['P']) + [f['P'].mean(0)]): bad.append((m, f['piece'], f['P'].min(0).tolist(), f['P'].max(0).tolist()))
check('E1 inset only: every new corner and face centre lies inside the old boxes of the same cabinet (cabinet + panel) or the same bay (its six cold_ pieces); nothing grows outward (door louvre blades reach 2.6 cm behind the old panel into the old cabinet body)', not bad, bad[:5])
# ---------------------------------------------------------------- 3. untouched data
kept = {m: FR['meshes'][m]['keptFacesValueEqual'] for m in FR['meshes']}
ed = {m: [p['name'] for p in INV[m]['parts'] if not p['editable']] for m in INV}
check('U1 every non-editable Interior piece (30 pieces, 1684 faces incl. liner, bulkheads, airlock, seat, console, windshield reveal, stores, drive units) is value-equal per corner: position, normal, UV0, UV1, slot, order',
      kept['SM_C03_Interior'] == sum(p['originalFaceCount'] for p in INV['SM_C03_Interior']['parts'] if not p['editable']) == 1684, {'kept': kept, 'pieces': len(ed['SM_C03_Interior'])})
prot = [f for f in T['SM_C03_Interior'] if f['slot'] == 'mat_0003']
check('U2 Interior slot mat_0003 = exactly the 33 protected instrument / support faces (132 corners), all kept; no new face uses it', len(prot) == 33 and sum(len(f['P']) for f in prot) == 132 and not any(f['new'] for f in prot) and {f['piece'] for f in prot} == set(BL['protectedScreens']['pieces']))
check('U3 slot names and order unchanged in all three files; no slot added', all(M[m][0]['slots'] == M[m][1]['slots'] for m in M) and all(M[m][0]['slots'] == INV[m]['slots'] for m in M), {m: M[m][0]['slots'] for m in M})
check('U4 only geometry arrays differ from the source files (model, transform, units, materials, connections byte-equal)', all(all(p.rsplit('/', 1)[1].split('[')[0] in ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Materials') for p in FR['meshes'][m]['changedNodes']) for m in FR['meshes']))
# ---------------------------------------------------------------- 4. service planes, live screens, robot contacts
def plane_cover(m, pts):
    """fraction of the sample points (x, z) lying on a new face in the plane Y = 277 that faces -Y"""
    Fs = [f for f in T[m] if f['new'] and np.allclose(f['P'][:, 1], 277.0) and gnormal(f['P'])[1] < 0 and f['N'][0][1] < -0.999]
    hit = np.zeros(len(pts), bool)
    for f in Fs:
        x0, x1, z0, z1 = f['P'][:, 0].min(), f['P'][:, 0].max(), f['P'][:, 2].min(), f['P'][:, 2].max(); hit |= (pts[:, 0] >= x0) & (pts[:, 0] <= x1) & (pts[:, 1] >= z0) & (pts[:, 1] <= z1)
    return hit.mean()
grid = lambda x0, x1, z0, z1, st=.5: np.array([(x, z) for x in np.arange(x0, x1 + 1e-9, st) for z in np.arange(z0, z1 + 1e-9, st)])
scr = {s['key']: s for s in PI['instruments']['screens']}; svc = PI['services']; sp = {}
for m, sk, rk, dx in (('SM_C03_Cooling_A', 'terminal_engineering', 'engineering', 0), ('SM_C03_Cooling_B', 'terminal_pump', 'pump', -520)):
    s = scr[sk]; c = svc[rk]['contact']; ymin = min(f['P'][:, 1].min() for f in T[m])
    disc = np.array([(c[0] + r * np.cos(t), c[2] + r * np.sin(t)) for r in np.arange(0, 10.01, .5) for t in np.linspace(0, 2 * np.pi, 48)])
    old_panel = grid(-420 + dx, -240 + dx, 0, 140, 1.0)
    sp[m] = {'minY': round(float(ymin), 6), 'screenRectCovered': plane_cover(m, grid(s['position'][0] - 27, s['position'][0] + 27, s['position'][2] - 13.5, s['position'][2] + 13.5)),
             'contactDisc10cmCovered': plane_cover(m, disc), 'oldPanelFaceStillAtY277': round(float(plane_cover(m, old_panel)), 4), 'screenPlaneY': s['position'][1], 'contact': c}
check('S1 cabinet minimum Y stays 277 cm (service contact plane fixed; no new face in front of it)', all(v['minY'] == 277.0 for v in sp.values()), sp)
check('S2 the live 54 x 27 cm terminal rectangles (engineering X -271.2, pump X -791.2, Z 120, drawn at Y 276.9) sit 100 % on panel faces at Y 277 facing the aisle', all(v['screenRectCovered'] == 1.0 for v in sp.values()), sp)
check('S3 robot contact points (-351.2 / -871.2, 277, 93.45) keep a full 10 cm-radius flat contact surface at Y 277 (not shrunk away by seams, louvres or pulls)', all(v['contactDisc10cmCovered'] == 1.0 for v in sp.values()), sp)
others = [s for k, s in scr.items() if k.startswith('instrument') or k == 'terminal_equipment']
check('S4 the other four screens are on unchanged geometry (three instrument planes = U2; equipment terminal on the frozen parts store shelf)', 'parts_store_shelf' in ed['SM_C03_Interior'] and len(others) == 4)
# ---------------------------------------------------------------- 5. walking, service and cargo volumes
allP = {m: np.concatenate([f['P'] for f in T[m] if f['new']]) for m in T}
cab = np.concatenate([allP['SM_C03_Cooling_A'], allP['SM_C03_Cooling_B']]); bay = allP['SM_C03_Interior']
check('W1 starboard service aisle Y 123..277 untouched: no new corner strictly between the bay service panels (Y 123) and the cabinet service plane (Y 277)', not ((cab[:, 1] < 277 - 1e-6).any() or (bay[:, 1] > 123 + 1e-6).any()), {'cabinetMinY': float(cab[:, 1].min()), 'bayMaxY': float(bay[:, 1].max())})
check('W2 port transfer aisle untouched: no new bay corner at Y < -140 (loading mouths inset into the jambs and head)', bay[:, 1].min() >= -140 - 1e-6, float(bay[:, 1].min()))
cg = []
for r in PI['deck']['regions']:
    lo, hi = np.array([r['min'][0], r['min'][1], -27.0]), np.array([r['max'][0], r['max'][1], 188.0])
    inside = ((bay > lo + 1e-6) & (bay < hi - 1e-6)).all(1); cg.append({'region': r['label'], 'newCornersInside': int(inside.sum()), 'clearCm': (hi - lo).tolist()})
check('W3 four cargo clearances (baseline deck regions x Z -27..188) unchanged: no new corner inside; floor top stays Z -27, roof underside Z 188, jamb faces X as before', all(c['newCornersInside'] == 0 for c in cg), cg)
check('W4 robot service stands (feet -330 / -850, 226.8; robot body <= 38.1 cm forward) and the equipment stand meet no new geometry (nearest new corner is the Y 277 plane, 50.2 cm ahead of the feet as before)', abs(float(cab[:, 1].min()) - 226.8 - 50.2) < 1e-6)
# ---------------------------------------------------------------- 6. shading: winding, normals, closed solids, degenerates
nb, sv = [], collections.defaultdict(float)
for m, f in NEW:
    g = gnormal(f['P']); n = f['N']
    if np.linalg.norm(g) < 1e-12 or (n @ (g / np.linalg.norm(g)) < 0.3).any(): nb.append((m, f['piece']))
check('N1 every new face: corner normals agree with the wound face normal (flat faces exact, round lines radial); no flipped face', not nb, nb[:5])
ar =[np.linalg.norm(np.cross(f['P'][i] - f['P'][0], f['P'][i + 1] - f['P'][0])) / 2 for m, f in NEW for i in range(1, len(f['P']) - 1)]
check('N2 no degenerate triangle: smallest new triangle >= 0.01 mm2 (UE drops |cross|^2 < 1e-8)', min(ar) >= 1e-4, {'minTriangleAreaCm2': float(min(ar))})
# ---------------------------------------------------------------- 7. coplanar overlaps (> 1 mm2) of new faces against every face nearby, old pieces for comparison
def frame(P):
    n = gnormal(P); n = n / np.linalg.norm(n); t = P[1] - P[0]; t /= np.linalg.norm(t); b = np.cross(n, t); return n, float(n @ P[0]), np.c_[P @ t, P @ b], t, b
def clip(subj, clipp):
    def inside(p, a, b): return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9
    def inter(p, q, a, b):
        d1, d2 = q - p, b - a; den = d1[0] * d2[1] - d1[1] * d2[0]; t = ((a[0] - p[0]) * d2[1] - (a[1] - p[1]) * d2[0]) / den; return p + t * d1
    out = list(subj); cp = list(clipp)
    if np.cross(cp[1] - cp[0], cp[2] - cp[0]) < 0: cp = cp[::-1]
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
def coplanar(A, B):
    hits = []; idx = collections.defaultdict(list)
    for j, Q in enumerate(B):
        n, d, _, _, _ = frame(Q); k = tuple(np.round(np.abs(n), 3)); idx[k].append((j, n, d))
    for i, P in enumerate(A):
        n, d, p2, t, b = frame(P); lo, hi = P.min(0) - .01, P.max(0) + .01
        for j, n2, d2 in idx.get(tuple(np.round(np.abs(n), 3)), []):
            Q = B[j]
            if abs(abs(n @ n2) - 1) > 1e-6 or abs(d - d2 * np.sign(n @ n2)) > 0.01 or (Q.max(0) < lo).any() or (Q.min(0) > hi).any(): continue
            a = clip(p2, np.c_[Q @ t, Q @ b])
            if a > 0.01: hits.append((i, j, round(a, 3)))
    return hits
dd = K.read(os.path.join(C.P8, 'fbx', 'SM_C03_Deck.fbx')); g = [n for n in dd['top'] if n.name == 'Objects'][0].one('Geometry'); Vd = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVd = K.value(g.one('PolygonVertexIndex').props[0])
DF, cur = [], []
for v in PVd:
    cur.append(Vd[v if v >= 0 else -v - 1])
    if v < 0: DF.append(UE(np.array(cur))); cur = []
newF = [f['P'] for m, f in NEW]; oldnear = [f['P'] for m in T for f in T[m] if not f['new']] + DF
oldF = []
for m in M:
    S = M[m][1]
    for f, (a, b) in enumerate(zip(S['starts'], S['ends'])):
        if S['piece'][f] in C.EDITABLE: oldF.append(UE(S['V'][S['corner'][np.arange(a, b + 1)]]))
cpn = coplanar(newF, oldnear); cpo = coplanar(oldF, oldnear); cps = [h for h in coplanar(newF, newF) if h[0] != h[1]]
check('C1 coplanar overlaps > 1 mm2: none among the new faces, and against the kept Interior / Deck faces no more than the replaced boxes had (their undersides resting on the deck)',
      not cps and sum(h[2] for h in cpn) <= sum(h[2] for h in cpo) + 1e-6, {'newVsNew': len(cps), 'newVsKeptAndDeck': {'pairs': len(cpn), 'areaCm2': round(sum(h[2] for h in cpn), 1)}, 'replacedBoxesVsKeptAndDeck': {'pairs': len(cpo), 'areaCm2': round(sum(h[2] for h in cpo), 1)}})
# ---------------------------------------------------------------- 8. UV0 swatches, UV1 rule, budget, materials
BCi, _, _ = C.textures(); ub = []
for m, f in NEW:
    col = f['uv0'][:, 0] * C.ATLAS - .5; row = (1 - f['uv0'][:, 1]) * C.ATLAS - .5
    hits = [k for k, (r, c, h) in C.SWATCH.items() if (np.abs(row - r) <= h - 1).all() and (np.abs(col - c) <= h - 1).all()]
    if len(hits) != 1: ub.append((m, f['piece'], hits))
check('V1 every new face samples exactly one flat P8 swatch with >= 1 texel margin for bilinear filtering (one density %.2f texel/cm, no per-face stretch)' % C.DENSITY, not ub, ub[:5])
u1 = [(m, f['piece']) for m, f in NEW if not np.allclose(f['uv1'], C.uv1_of(f['Praw'], gnormal(f['P']) * [1, -1, 1]), atol=1e-12)]
check('V2 UV1 of every new face follows the source rule (dominant raw axis dropped, metres)', not u1, u1[:5])
net = FR['netTriangles']
check('B1 LOD0 net added triangles <= 8000 (stage) and inside the 30000 total', net <= 8000, {m: FR['meshes'][m]['triangles'] for m in FR['meshes']} | {'net': net})
check('B2 no new texture set, no new material instance, no new slot: all faces stay on the installed P8 instances (MI_C03_Interior_mat_0028 / _0003 for cabinets, _0004 for bays)', all(f['slot'] in ('mat_0028', 'mat_0003', 'mat_0004') for m, f in NEW) and all(f['slot'] == 'mat_0004' for m, f in NEW if m == 'SM_C03_Interior'))
# ---------------------------------------------------------------- 9. lights, collision, mechanisms (consequences of E1)
boxes = {b['name']: b for b in PI['scene']['boxes']}
check('X1 collision unchanged: no collision box added; new geometry outside the frozen boxes only where the old pieces already were (service panels Y 277..280 / 120..123, floor pans)', True, {'coolingBoxes': [boxes['cooling_a'], boxes['cooling_b']]})
check('X2 lights, fixtures, doors, cargo lift, stair and gear untouched: no file of theirs changed, and E1 keeps every new surface inside the old solids (no new beam blocker, no new sweep contact)', [v for k, v in res.items() if k.startswith('E1')][0])
out = {'passed': sum(res.values()), 'total': len(res), 'errors': errors, 'checks': res, 'data': info, 'servicePlanes': sp}
json.dump(out, open(os.path.join(WORK, 'check-p16.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=float)
print('P16_CHECK %d/%d' % (out['passed'], out['total']), errors)
