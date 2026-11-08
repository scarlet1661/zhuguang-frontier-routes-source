# ART-GP-012 (Claude, MAIN398): checks on the RAW binary FBX in float64, no Blender import (parser from GP-011 coplanar_raw.py).
# Per file (4 parts x 3 LODs):
#   - one mesh model + geometry; GlobalSettings UnitScaleFactor 1; model Lcl Rotation (0,0,180), Translation 0, Scaling 1 (= GP-011 / K-01)
#   - material connection order = [M_ServiceTools_Shell, M_ServiceTools_Detail]; per-polygon material index in {0,1}; per-slot triangle
#     counts equal the Blender build report; slot usage identical across a part's LODs
#   - all polygons triangles; UE degenerate rule |(P1-P2)x(P0-P2)|^2 < 1e-8 (UE cm, float32); faces < 0.01 mm^2
#   - orientation: every connected shell closed (each edge used twice) with positive signed volume in the file's right-handed frame, and
#     no exported loop normal opposing its face (flipped faces)
#   - coplanar overlap in ANY orientation: triangle pairs whose vertices lie within 1e-6 m of each other's plane, clipped convexly in that
#     plane; overlap > 1 mm^2 is a hit (shared edges give zero area). Within every file and across each closed assembly (assembly.json).
#   - UE-local bounds (x, -y, z) equal the build report; the display triangles' UV rect equals display-surface.json and no other UV
#     enters it; all UVs inside [0,1]
# Usage: python st_check.py <work dir>      writes <work>/reports/fbx-check.json
import sys, os, json, math, struct, zlib, collections
import numpy as np
WORK = sys.argv[1]
B = json.load(open(os.path.join(WORK, 'data', 'build.json'), encoding='utf-8'))
A = json.load(open(os.path.join(WORK, 'data', 'assembly.json'), encoding='utf-8'))
DS = json.load(open(os.path.join(WORK, 'data', 'display-surface.json'), encoding='utf-8'))
SLOTS = ['M_ServiceTools_Shell', 'M_ServiceTools_Detail']; TOL = 1e-4                  # 1e-6 m in cm


def parse_fbx(path):
    b = open(path, 'rb').read(); assert b[:20] == b'Kaydara FBX Binary  ', path
    ver = struct.unpack_from('<I', b, 23)[0]; wide = ver >= 7500; hdr = 25 if wide else 13
    def prop(o):
        t = chr(b[o]); o += 1
        if t in 'YCIFDL':
            fmt = {'Y': '<h', 'C': '<?', 'I': '<i', 'F': '<f', 'D': '<d', 'L': '<q'}[t]; return struct.unpack_from(fmt, b, o)[0], o + struct.calcsize(fmt)
        if t in 'fdlib':
            n, enc, ln = struct.unpack_from('<III', b, o); o += 12; raw = b[o:o + ln]; o += ln
            if enc == 1: raw = zlib.decompress(raw)
            fmt = {'f': 'f', 'd': 'd', 'l': 'q', 'i': 'i', 'b': '?'}[t]; return list(struct.unpack('<%d%s' % (n, fmt), raw)), o
        if t in 'SR':
            n = struct.unpack_from('<I', b, o)[0]; o += 4; return b[o:o + n], o + n
        raise ValueError('FBX property type %r in %s' % (t, path))
    def node(o):
        if wide: end, nprop, plen = struct.unpack_from('<QQQ', b, o); o += 24
        else: end, nprop, plen = struct.unpack_from('<III', b, o); o += 12
        if end == 0: return None, o + 1
        nl = b[o]; name = b[o + 1:o + 1 + nl].decode('ascii', 'replace'); o += 1 + nl; props = []
        for _ in range(nprop): v, o = prop(o); props.append(v)
        kids = []
        while o < end - hdr:
            k, o2 = node(o)
            if k is None: break
            kids.append(k); o = o2
        return (name, props, kids), end
    top, o = [], 27
    while o < len(b) - hdr:
        n, o2 = node(o)
        if n is None: break
        top.append(n); o = o2
    return top, ver
def find(nodes, name): return [n for n in nodes if n[0] == name]
def child(n, name):
    k = find(n[2], name); return k[0] if k else None
def arr(n, name):
    k = child(n, name); return k[1][0] if k else None
def props70(n):
    p = find(n[2], 'Properties70')
    return {q[1][0].decode(): q[1][4:] for q in (p[0][2] if p else [])}


def load(path):
    top, ver = parse_fbx(path); objs = find(top, 'Objects')[0][2]; gs = props70(find(top, 'GlobalSettings')[0])
    geos = [g for g in find(objs, 'Geometry') if g[1][2] == b'Mesh']; models = [m for m in find(objs, 'Model') if m[1][2] == b'Mesh']
    assert len(geos) == 1 and len(models) == 1, path
    mats = {m[1][0]: m[1][1].split(b'\x00')[0].decode() for m in find(objs, 'Material')}
    mid = models[0][1][0]; mp = props70(models[0])
    conns = [c[1] for c in find(find(top, 'Connections')[0][2], 'C')]
    order = [mats[c[1]] for c in conns if c[0] == b'OO' and c[2] == mid and c[1] in mats]
    g = geos[0]; V = np.array(arr(g, 'Vertices'), np.float64).reshape(-1, 3); polys, cur = [], []
    for k in arr(g, 'PolygonVertexIndex'):
        if k < 0: cur.append(-k - 1); polys.append(cur); cur = []
        else: cur.append(k)
    lm = child(g, 'LayerElementMaterial'); mi = arr(lm, 'Materials')
    if child(lm, 'MappingInformationType')[1][0] == b'AllSame': mi = [mi[0]] * len(polys)
    ln = child(g, 'LayerElementNormal'); N = np.array(arr(ln, 'Normals'), np.float64).reshape(-1, 3)
    if child(ln, 'ReferenceInformationType')[1][0] == b'IndexToDirect': N = N[np.array(arr(ln, 'NormalsIndex'))]
    lu = child(g, 'LayerElementUV'); UV = np.array(arr(lu, 'UV'), np.float64).reshape(-1, 2)
    UI = arr(lu, 'UVIndex'); UVL = UV[np.array(UI)] if child(lu, 'ReferenceInformationType')[1][0] == b'IndexToDirect' else UV
    return {'version': ver, 'usf': gs.get('UnitScaleFactor', [None])[0], 'upAxis': gs.get('UpAxis', [None])[0], 'upSign': gs.get('UpAxisSign', [None])[0],
            'frontAxis': gs.get('FrontAxis', [None])[0], 'frontSign': gs.get('FrontAxisSign', [None])[0], 'coordAxis': gs.get('CoordAxis', [None])[0],
            'coordSign': gs.get('CoordAxisSign', [None])[0],
            'rot': [round(r, 6) for r in mp.get('Lcl Rotation', [0, 0, 0])], 'tr': [round(r, 6) for r in mp.get('Lcl Translation', [0, 0, 0])],
            'sc': [round(r, 6) for r in mp.get('Lcl Scaling', [1, 1, 1])], 'materials': order, 'V': V, 'polys': polys, 'mi': list(mi), 'N': N, 'UV': UVL, 'texObjs': len(find(objs, 'Texture')) + len(find(objs, 'Video')),
            'name': models[0][1][1].split(b'\x00')[0].decode()}


def ue(V): return np.stack([V[:, 0], -V[:, 1], V[:, 2]], 1)


def shells(polys, nv):
    par = list(range(nv))
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for p in polys:
        for q in p[1:]: par[f(q)] = f(p[0])
    comp = collections.defaultdict(list)
    for i, p in enumerate(polys): comp[f(p[0])].append(i)
    return list(comp.values())


def clip(s, c):
    for i in range(3):
        a, q = c[i], c[(i + 1) % 3]; inp, s = s, []
        if not inp: break
        side = lambda p: (q[0] - a[0]) * (p[1] - a[1]) - (q[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, r = inp[j], inp[(j + 1) % len(inp)]; sp, sr = side(p), side(r)
            if sr >= 0:
                if sp < 0: t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
                s.append(r)
            elif sp >= 0: t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
    return s
def area2(p): return .5 * abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) if len(p) > 2 else 0.0


def coplanar(T, labels, cell=2.0):
    """T: (n,3,3) float64 cm, any frame. Returns hits [(label a, label b, area mm^2)] for pairs overlapping > 1 mm^2 in a shared plane."""
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; c = np.cross(e1, e2); a = np.linalg.norm(c, axis=1); ok = a > 0
    n = np.zeros_like(c); n[ok] = c[ok] / a[ok, None]; lo, hi = T.min(1) - TOL, T.max(1) + TOL
    grid = collections.defaultdict(list)
    for k in np.nonzero(ok)[0]:
        g0, g1 = np.floor(lo[k] / cell).astype(int), np.floor(hi[k] / cell).astype(int)
        for gx in range(g0[0], g1[0] + 1):
            for gy in range(g0[1], g1[1] + 1):
                for gz in range(g0[2], g1[2] + 1): grid[(gx, gy, gz)].append(k)
    pairs = set()
    for cl in grid.values():
        if len(cl) < 2: continue
        cl = np.array(cl)
        for x in range(len(cl)):
            for y in cl[x + 1:]: pairs.add((min(cl[x], y), max(cl[x], y)))
    if not pairs: return [], 0, 0
    P = np.array(sorted(pairs)); i, j = P[:, 0], P[:, 1]
    box = np.all(lo[i] <= hi[j], 1) & np.all(lo[j] <= hi[i], 1); i, j = i[box], j[box]
    par = np.abs(np.einsum('ij,ij->i', n[i], n[j])) > 1 - 1e-9
    dj = np.abs(np.einsum('ikj,ij->ik', T[j] - T[i][:, :1], n[i])).max(1); di = np.abs(np.einsum('ikj,ij->ik', T[i] - T[j][:, :1], n[j])).max(1)
    cand = par & (dj <= TOL) & (di <= TOL); hits = []
    for a_, b_ in zip(i[cand], j[cand]):
        ax = int(np.argmax(np.abs(n[a_]))); keep = [d for d in range(3) if d != ax]
        A2 = [tuple(p[keep]) for p in T[a_]]; B2 = [tuple(p[keep]) for p in T[b_]]
        orient = lambda t: t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else (t[0], t[2], t[1])
        ar = area2(clip(list(orient(A2)), orient(B2))) / abs(n[a_][ax]) * 100.0          # cm^2 -> mm^2, true plane area
        if ar > 1.0: hits.append({'a': labels[a_], 'b': labels[b_], 'area_mm2': round(ar, 4), 'normal': [round(v, 4) for v in n[a_]]})
    return hits, int(len(i)), int(cand.sum())


REP = {'method': 'raw binary FBX, float64, no Blender import; coplanar = vertices within 1e-6 m of the other plane, convex clip in-plane, > 1 mm^2 '
                 '(any orientation, within each file and across each closed assembly); degenerate = UE rule in UE cm float32', 'files': {}, 'assemblies': {}}
PARTS = ['case_base', 'case_lid', 'diagnostic', 'insulated_tool']; FAIL = []
data = {}
for L in range(3):
    for p in PARTS:
        rel = A['parts'][p]['fbx'][L]; f = os.path.join(WORK, rel); d = load(f); data[(L, p)] = d
        V, polys, mi = d['V'], d['polys'], d['mi']; U = ue(V); tri = all(len(q) == 3 for q in polys)
        T = np.array([[V[q[0]], V[q[1]], V[q[2]]] for q in polys]); TU = np.array([[U[q[0]], U[q[1]], U[q[2]]] for q in polys])
        T32 = TU.astype(np.float32); c32 = np.cross(T32[:, 1] - T32[:, 2], T32[:, 0] - T32[:, 2]); deg = int((np.einsum('ij,ij->i', c32, c32) < 1e-8).sum())
        ar = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); tiny = int((ar < 1e-4).sum())
        sh = shells(polys, len(V)); open_edges, negvol = 0, []
        for s in sh:
            ec = collections.Counter()
            for k in s:
                q = polys[k]
                for e in range(3): ec[tuple(sorted((q[e], q[(e + 1) % 3])))] += 1
            open_edges += sum(1 for v in ec.values() if v != 2)
            vol = sum(np.dot(T[k][0], np.cross(T[k][1], T[k][2])) for k in s) / 6.0
            if vol <= 0: negvol.append(round(float(vol), 6))
        fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fn /= np.linalg.norm(fn, axis=1)[:, None]
        LN = d['N'].reshape(len(polys), 3, 3); flipped = int((np.einsum('ikj,ij->ik', LN, fn) < 0).any(1).sum())
        slotT = [mi.count(0), mi.count(1)]; want = B['lods']['LOD%d' % L]['parts'][p]['slotTriangles']
        blo, bhi = B['lods']['LOD%d' % L]['parts'][p]['boundsLocal']; lo, hi = U.min(0), U.max(0)
        bdev = float(max(np.abs(lo - np.array(blo)).max(), np.abs(hi - np.array(bhi)).max()))
        uvo = int(((d['UV'] < -1e-6) | (d['UV'] > 1 + 1e-6)).any(1).sum())
        hits, npairs, ncop = coplanar(TU, ['%s#%d' % (p, k) for k in range(len(polys))])
        r = {'fbx': rel, 'fbxVersion': d['version'], 'model': d['name'], 'unitScaleFactor': d['usf'], 'lclRotation': d['rot'], 'lclTranslation': d['tr'], 'lclScaling': d['sc'],
             'axes': {'up': [d['upAxis'], d['upSign']], 'front': [d['frontAxis'], d['frontSign']], 'coord': [d['coordAxis'], d['coordSign']]},
             'materials': d['materials'], 'textureOrVideoObjects': d['texObjs'], 'triangles': len(polys), 'allTriangles': tri, 'slotTriangles': slotT, 'slotTrianglesMatchBuild': slotT == want,
             'degenerateUE': deg, 'under0_01mm2': tiny, 'shells': len(sh), 'openEdges': open_edges, 'negativeVolumeShells': negvol, 'flippedFaces': flipped,
             'boundsUE': [[round(float(v), 4) for v in lo], [round(float(v), 4) for v in hi]], 'boundsDevFromBuildCm': round(bdev, 6), 'uvOutside01': uvo,
             'coplanar': {'candidatePairs': npairs, 'coplanarPairs': ncop, 'over1mm2': len(hits), 'hits': hits[:20]}}
        rot_ok = max(abs(a - b) for a, b in zip(d['rot'], (0.0, 0.0, 180.0))) < 1e-4      # file holds 180.000005 (float32), as accepted GP-011
        bad = [k for k, ok in (('usf', d['usf'] == 1.0), ('rot', rot_ok), ('tr', d['tr'] == [0, 0, 0]), ('sc', d['sc'] == [1, 1, 1]),
                               ('materials', d['materials'] == SLOTS), ('textures', d['texObjs'] == 0), ('mi', set(mi) <= {0, 1}), ('slots', slotT == want), ('tri', tri), ('deg', deg == 0), ('tiny', tiny == 0),
                               ('open', open_edges == 0), ('vol', not negvol), ('flip', flipped == 0), ('bounds', bdev < 1e-3), ('uv', uvo == 0), ('coplanar', not hits)) if not ok]
        r['fail'] = bad; FAIL += ['LOD%d %s: %s' % (L, p, b) for b in bad]; REP['files']['LOD%d/%s' % (L, p)] = r
# slot usage identical across LODs
for p in PARTS:
    use = {L: tuple(n > 0 for n in REP['files']['LOD%d/%s' % (L, p)]['slotTriangles']) for L in range(3)}
    if len(set(use.values())) != 1: FAIL.append('%s: slot usage differs across LODs %s' % (p, use))
REP['slotUsage'] = {p: [SLOTS[i] for i, u in enumerate(REP['files']['LOD0/%s' % p]['slotTriangles']) if u] for p in PARTS}
# display surface: the +Z display triangles' UV rect and exclusivity, per LOD
want = DS['uv']['fbxUV_vUp']; sl = DS['surfaceLocal']; REP['display'] = {}
for L in range(3):
    d = data[(L, 'diagnostic')]; U = ue(d['V']); disp, other = [], []
    for k, q in enumerate(d['polys']):
        P = U[q]; c = P.mean(0); n_ = np.cross(P[1] - P[0], P[2] - P[0]); n_ = n_ / np.linalg.norm(n_)
        isd = d['mi'][k] == 1 and abs(c[2] - sl['z']) < 1e-4 and sl['xRange'][0] - 1e-4 <= c[0] <= sl['xRange'][1] + 1e-4 and abs(c[1]) <= sl['yRange'][1] + 1e-4
        (disp if isd else other).append(k)
    uv = d['UV'].reshape(len(d['polys']), 3, 2); du = uv[disp].reshape(-1, 2); rect = [float(du[:, 0].min()), float(du[:, 1].min()), float(du[:, 0].max()), float(du[:, 1].max())]
    ou = uv[other]; inside = int((((ou[..., 0] > want[0] + 1e-6) & (ou[..., 0] < want[2] - 1e-6) & (ou[..., 1] > want[1] + 1e-6) & (ou[..., 1] < want[3] - 1e-6)).any(1)).sum())
    R3 = d['V'][np.array([d['polys'][k] for k in disp])]                       # winding normal in the file's right-handed frame (z = UE z)
    nz = [float(np.cross(P[1] - P[0], P[2] - P[0])[2] / np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0]))) for P in R3]
    fr = DS['faceRange']['LOD%d' % L]['triangleIndices']
    if sorted(fr) != sorted(disp): FAIL.append('LOD%d display face range %s != raw %s' % (L, fr, disp))
    REP['display']['LOD%d' % L] = {'triangles': len(disp), 'triangleIndices': disp, 'faceRangeMatches': sorted(fr) == sorted(disp), 'uvRect_vUp': [round(v, 6) for v in rect], 'expected_vUp': want,
                                   'rectMatches': bool(np.allclose(rect, want, atol=1e-5)), 'otherTrianglesInsideRect': inside, 'windingNormalZ': [round(v, 6) for v in nz]}
    if len(disp) != 2 or not np.allclose(rect, want, atol=1e-5) or inside or min(nz) < 0.999999: FAIL.append('LOD%d display UV / facing' % L)
# closed assemblies: parts at their packed translations (UE local of case_base), coplanar across everything
for L in range(3):
    TT, lab = [], []
    for p in PARTS:
        d = data[(L, p)]; U = ue(d['V']) + np.array(A['parts'][p]['packed']['translation'], np.float64)
        TT += [[U[q[0]], U[q[1]], U[q[2]]] for q in d['polys']]; lab += ['%s#%d' % (p, k) for k in range(len(d['polys']))]
    hits, npairs, ncop = coplanar(np.array(TT), lab)
    cross = [h for h in hits if h['a'].split('#')[0] != h['b'].split('#')[0]]
    REP['assemblies']['LOD%d closed' % L] = {'triangles': len(TT), 'candidatePairs': npairs, 'coplanarPairs': ncop, 'over1mm2': len(hits), 'acrossParts': len(cross), 'hits': hits[:20]}
    if hits: FAIL.append('LOD%d closed assembly coplanar' % L)
# three-axis witness: conversion UE = (raw x, -raw y, raw z) against the build's semantic extremes
W = {}
for p in PARTS:
    d = data[(0, p)]; V = d['V']; U = ue(V); w = {}
    for key, ax, sg in (('+X', 0, 1), ('-X', 0, -1), ('+Y', 1, 1), ('-Y', 1, -1), ('+Z', 2, 1)):
        k = int(np.argmax(sg * U[:, ax])); w[key] = {'raw': [round(float(v), 4) for v in V[k]], 'ue': [round(float(v), 4) for v in U[k]],
                                                     'buildUe': B['witness'][p][key], 'extremeMatches': abs(float(U[k][ax]) - B['witness'][p][key][ax]) < 1e-4}
        if not w[key]['extremeMatches']: FAIL.append('%s witness %s' % (p, key))
    W[p] = w
REP['witness'] = W
REP['fail'] = FAIL; REP['pass'] = not FAIL
os.makedirs(os.path.join(WORK, 'reports'), exist_ok=True)
json.dump(REP, open(os.path.join(WORK, 'reports', 'fbx-check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('ST_CHECK', 'PASS' if not FAIL else 'FAIL', FAIL[:20])
for k, r in REP['files'].items():
    print(' ', k, r['triangles'], r['slotTriangles'], 'deg', r['degenerateUE'], 'tiny', r['under0_01mm2'], 'shells', r['shells'], 'open', r['openEdges'], 'flip', r['flippedFaces'],
          'cop', r['coplanar']['coplanarPairs'], '>1mm2', r['coplanar']['over1mm2'], r['axes'], r['materials'] == SLOTS)
for k, r in REP['assemblies'].items(): print(' ', k, r['triangles'], 'coplanarPairs', r['coplanarPairs'], '>1mm2', r['over1mm2'], 'across', r['acrossParts'])
print(' display', json.dumps(REP['display']))
