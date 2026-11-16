# ART-K01-01 candidate-drive-material-p3 (Claude, MAIN577 drive material, contract ART-K01-01-drive-material-main577.json): material sample on the two exposed
# drive casings part_02511 Drive_Casing_P / part_02512 Drive_Casing_S of SourceData/FBX/batch_013.fbx. Only UVMap (UV0) UV / UVIndex and the UVMap tangent /
# binormal layers change; vertices, index order / winding, normals, SourceProjection (UV1) and its tangents, materials (names / order / face assignment), edges,
# model node (Lcl Rotation 0/0/180) and bounds are copied from the batch file unchanged.
# Roles follow the casing's own structural bands (engine axis = ship x through the bounds centre; r = radius of a triangle centroid):
#   coat (coated casing)        slot 0 mat_0240: barrel and forward face
#   ring (metal retaining rings) slot 1 mat_0238: the aft end ring (flat annulus r 94-105 + rim bevel / lip r 105-125) and the raised outer ring (r >= 140)
#   heat (dark heat protection)  slot 2 mat_0243: the aft cone; plus slot 1 faces next to the nozzle (bore lip / inner disc, r < 94)
# One 1024 atlas: three horizontal bands (rows 0-319 coat, 352-671 ring, 704-1023 heat; the 32-row gaps hold the dilated band edge). Content varies along v only
# (heat: hot -> cool gradient; coat / ring: even broad fill), so UV0 u = angle about the engine axis / 2 pi (unwrapped per triangle, may run past 1: the band tiles in
# u with no seam) and v = meridian distance from the group start (Dijkstra along the group's edges; heat groups start at the vertices nearest the nozzle), mapped into
# the band's used rows with a 32-row inset (mip / bleed guard). Every group starts at its smallest radius (heat: the hot side next to the nozzle). BaseColor sRGB, ORM linear (R AO 1, G roughness, B metallic); coat nonmetal; no emission, normal or
# colour-painted edges. Private MIs: MI_K01DriveCoat / MI_K01DriveTrim / MI_K01DriveHeat on M_K01_Surface, one per original slot, all on the same atlas.
# Usage: python p3_build.py <out dir> [design]
import sys, os, json, hashlib, math, heapq
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as F; import k1_fbx
OUT = sys.argv[1]; DESIGN = sys.argv[2] if len(sys.argv) > 2 else 'v1'; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'textures'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); shab = lambda b: hashlib.sha256(b).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-drive-material-main577.json'); CT = jl(CONP); MAIN = CT['main']
for s in CT['sources']: assert sha(s['path']) == s['sha256'], s['path']
BATCH = [s['path'] for s in CT['sources'] if s['path'].endswith('batch_013.fbx')][0]
MAN = jl(os.path.join(LAB, 'SourceData', 'import-manifest.json')); PARTS = {p['id']: p for p in MAN['parts']}
# ------------------------------------------------------------------ design (band colours sRGB, roughness, metallic)
N = 1024; BANDS = {'coat': (0, 320), 'ring': (352, 672), 'heat': (704, 1024)}; INSET = 32
D = {'v1': {'coat': {'bc0': (118, 130, 138), 'bc1': (118, 130, 138), 'rough': (0.58, 0.58), 'metal': 0.0},
            'ring': {'bc0': (172, 175, 178), 'bc1': (172, 175, 178), 'rough': (0.42, 0.42), 'metal': 1.0},
            'heat': {'bc0': (38, 35, 33), 'bc1': (66, 62, 58), 'rough': (0.66, 0.58), 'metal': 0.55}},
     'v2': {'coat': {'bc0': (118, 130, 138), 'bc1': (118, 130, 138), 'rough': (0.58, 0.58), 'metal': 0.0},                   # attempt 2: the heat band reads as heat-darkened steel, not a void
            'ring': {'bc0': (172, 175, 178), 'bc1': (172, 175, 178), 'rough': (0.42, 0.42), 'metal': 1.0},
            'heat': {'bc0': (56, 50, 46), 'bc1': (92, 86, 80), 'rough': (0.50, 0.44), 'metal': 0.70}}}[DESIGN]
SLOTROLE = {'mat_0240': 'MI_K01DriveCoat', 'mat_0238': 'MI_K01DriveTrim', 'mat_0243': 'MI_K01DriveHeat'}
# ------------------------------------------------------------------ texture
def band_texture():
    bc = np.zeros((N, N, 3)); orm = np.zeros((N, N, 3)); centres = {}
    for role, (r0, r1) in BANDS.items():
        d = D[role]; rows = np.arange(r0, r1); t = np.clip((rows - (r0 + INSET)) / ((r1 - INSET) - (r0 + INSET) - 1), 0, 1)        # 0 at the start row of the used range
        col = np.array(d['bc0'])[None] * (1 - t[:, None]) + np.array(d['bc1'])[None] * t[:, None]; ro = d['rough'][0] * (1 - t) + d['rough'][1] * t
        bc[r0:r1] = col[:, None, :]; orm[r0:r1, :, 0] = 255; orm[r0:r1, :, 1] = (ro * 255)[:, None]; orm[r0:r1, :, 2] = d['metal'] * 255
    for g0, g1, a, b in ((320, 352, 'coat', 'ring'), (672, 704, 'ring', 'heat')):                                                   # gaps: dilate both band edges
        mid = (g0 + g1) // 2; bc[g0:mid] = bc[g0 - 1]; orm[g0:mid] = orm[g0 - 1]; bc[mid:g1] = bc[g1]; orm[mid:g1] = orm[g1]
    BC = Image.fromarray(np.round(bc).astype(np.uint8), 'RGB'); ORM = Image.fromarray(np.round(orm).astype(np.uint8), 'RGB')
    pb, po = os.path.join(OUT, 'textures', 'T_K01Drive_BC.png'), os.path.join(OUT, 'textures', 'T_K01Drive_ORM.png'); BC.save(pb, optimize=False); ORM.save(po, optimize=False)
    return pb, po
def vrow(role, t):                                                                    # t in [0, 1] along the band's used rows -> UV v (FBX v up, PNG rows top-down)
    r0, r1 = BANDS[role]; row = (r0 + INSET) + t * ((r1 - INSET) - (r0 + INSET) - 1) + 0.5; return 1.0 - row / N
# ------------------------------------------------------------------ standalone FBX of one part out of the batch
DOC = F.read(BATCH)
def extract(pid):
    new = {'version': DOC['version'], 'top': [F.clone(nd) for nd in DOC['top']], 'footId': DOC['footId']}
    obj = [n for n in new['top'] if n.name == 'Objects'][0]; con = [n for n in new['top'] if n.name == 'Connections'][0]
    model = [n for n in obj.kids if n.name == 'Model' and F.value(n.props[1]).split(b'\x00')[0] == pid.encode()]; assert len(model) == 1, pid; mid = F.value(model[0].props[0])
    links = [(F.value(c.props[1]), F.value(c.props[2])) for c in con.kids]; keep = {mid} | {a for a, b in links if b == mid}
    obj.kids = [n for n in obj.kids if F.value(n.props[0]) in keep]; con.kids = [c for c in con.kids if F.value(c.props[1]) in keep and (F.value(c.props[2]) in keep or F.value(c.props[2]) == 0)]
    kinds = {}
    for n in obj.kids: kinds[n.name] = kinds.get(n.name, 0) + 1
    assert kinds == {'Model': 1, 'Geometry': 1, 'Material': 3}, kinds
    defs = [n for n in new['top'] if n.name == 'Definitions'][0]; want = dict(kinds, GlobalSettings=1)                    # object counts of the standalone file
    for k in defs.kids:
        if k.name == 'Count': k.props[0] = F.scalar(chr(k.props[0][0]), sum(want.values()))
        if k.name == 'ObjectType':
            for c in k.kids:
                if c.name == 'Count': c.props[0] = F.scalar(chr(c.props[0][0]), want[F.value(k.props[0]).decode()])
    return new, model[0], [n for n in obj.kids if n.name == 'Geometry'][0], defs, kinds
arr = lambda nd: F.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F.array(t, np.asarray(a_).reshape(-1)))
def uniq(rows, dec):
    tab, ix = {}, []
    for r_ in np.asarray(rows).round(dec): k = tuple(float(x) for x in r_); ix.append(tab.setdefault(k, len(tab)))
    return np.array(list(tab.keys()), float), np.array(ix, np.int32)
SC = np.array([100.0, -100.0, 100.0])
REP = {'schema': 'p3-build/1', 'design': DESIGN, 'designValues': D, 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'batch': {'path': rel(BATCH), 'sha256': sha(BATCH)}, 'bands': {k: list(v) for k, v in BANDS.items()}, 'insetRows': INSET, 'parts': {}}
pb, po = band_texture(); REP['textures'] = {'bc': {'file': 'textures/T_K01Drive_BC.png', 'sha256': sha(pb), 'size': [N, N], 'convention': MAIN['textureConvention']['BaseColor']}, 'orm': {'file': 'textures/T_K01Drive_ORM.png', 'sha256': sha(po), 'size': [N, N], 'convention': MAIN['textureConvention']['ORM']}}
RENDER = {}
for M in CT['meshes']:
    pid = M['id']; new, model, g, defs, kinds = extract(pid); src_g = [n for n in [n for n in DOC['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry' and F.value(n.props[1]).split(b'\x00')[0] == pid.encode()][0]
    VR = arr(g.one('Vertices')).reshape(-1, 3); PVI = arr(g.one('PolygonVertexIndex')); assert np.all(PVI[2::3] < 0); CI = PVI.copy(); CI[2::3] = -CI[2::3] - 1; NF = len(CI) // 3; assert NF == M['triangles']
    ln = g.one('LayerElementNormal'); NRM = arr(ln.one('Normals')).reshape(-1, 3)[arr(ln.one('NormalsIndex'))]
    UVLs = g.find('LayerElementUV'); names = [F.value(u.one('Name').props[0]) for u in UVLs]; assert names == [b'UVMap', b'SourceProjection'], names; L0 = UVLs[0]
    TGs = g.find('LayerElementTangent'); BNs = g.find('LayerElementBinormal'); T0 = [t for t in TGs if F.value(t.one('Name').props[0]) == b'UVMap'][0]; B0 = [b for b in BNs if F.value(b.one('Name').props[0]) == b'UVMap'][0]
    MAT = arr(g.one('LayerElementMaterial').one('Materials')).astype(int); slots = [F.value(n.props[1]).split(b'\x00')[0].decode() for n in [n for n in [x for x in new['top'] if x.name == 'Objects'][0].kids if n.name == 'Material']]
    P = PARTS[pid]; ORG = np.array(P['origin'], float); W = VR * SC + ORG; T = W[CI].reshape(-1, 3, 3)
    lo, hi = np.array(M['boundsMinShipCm']), np.array(M['boundsMaxShipCm']); yc, zc = (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2
    cen = T.mean(1); rc = np.hypot(cen[:, 1] - yc, cen[:, 2] - zc); kmat = [P['slots'][m] for m in MAT]
    role = np.array(['coat' if s == 'mat_0240' else 'heat' if s == 'mat_0243' else ('ring' if r >= 94.0 else 'heat') for s, r in zip(kmat, rc)])
    # welded vertices and role groups
    WK = {}; WV = np.array([WK.setdefault(tuple(np.round(p, 7)), len(WK)) for p in VR]); CW = WV[CI].reshape(-1, 3); PWs = np.zeros((len(WK), 3))
    for i, k in enumerate(WV): PWs[k] = VR[i] * SC + ORG
    parent = list(range(NF))
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    vt = {}
    for f in range(NF):
        for v in CW[f]: vt.setdefault((role[f], v), []).append(f)
    for fs in vt.values():
        for f in fs[1:]: parent[find(f)] = find(fs[0])
    grp = np.array([find(f) for f in range(NF)]); groups = {}
    for f in range(NF): groups.setdefault(grp[f], []).append(f)
    S = {}                                                                          # (group, vertex) -> meridian distance from the group start
    ginfo = []
    for gid, fs in groups.items():
        rl = role[fs[0]]; vs = sorted({v for f in fs for v in CW[f]}); adj = {v: set() for v in vs}
        for f in fs:
            for j in range(3): a, b = CW[f, j], CW[f, (j + 1) % 3]; adj[a].add(b); adj[b].add(a)
        rr = {v: math.hypot(PWs[v][1] - yc, PWs[v][2] - zc) for v in vs}
        start = [v for v in vs if rr[v] <= min(rr.values()) + 0.05]                    # every group starts at its smallest radius (heat: the side nearest the nozzle)
        dist = {v: float('inf') for v in vs}; pq = []
        for v in start: dist[v] = 0.0; heapq.heappush(pq, (0.0, v))
        while pq:
            d0, v = heapq.heappop(pq)
            if d0 > dist[v]: continue
            for u in adj[v]:
                # meridian step: remove the circumferential part of the edge so the distance follows the profile, not the ring
                e = PWs[u] - PWs[v]; rad = np.array([0.0, PWs[v][1] - yc, PWs[v][2] - zc]); rad /= max(np.linalg.norm(rad), 1e-9); tang = np.cross([1.0, 0, 0], rad)
                step = math.sqrt(max(e @ e - (e @ tang) ** 2, 0.0))
                if d0 + step < dist[u] - 1e-12: dist[u] = d0 + step; heapq.heappush(pq, (d0 + step, u))
        mx = max(dist.values()); assert mx > 0.5 and np.isfinite(mx), (pid, rl, mx)
        for v in vs: S[(gid, v)] = dist[v] / mx
        ginfo.append({'role': rl, 'triangles': len(fs), 'slots': sorted({kmat[f] for f in fs}), 'radiusRangeCm': [round(min(rr.values()), 1), round(max(rr.values()), 1)], 'meridianCm': round(mx, 1), 'start': 'smallest radius (heat: the side nearest the nozzle = hot end)'})
    # UV0 per corner
    UV0 = np.zeros((NF * 3, 2))
    for f in range(NF):
        rv = [math.hypot(PWs[v][1] - yc, PWs[v][2] - zc) for v in CW[f]]; ok = [r_ > 0.5 for r_ in rv]
        ang = np.array([math.atan2(PWs[v][2] - zc, PWs[v][1] - yc) / (2 * math.pi) for v in CW[f]]) % 1.0
        a_ok = ang[ok]
        if a_ok.max() - a_ok.min() > 0.5: ang = np.where(ang < 0.5, ang + 1.0, ang)
        if not all(ok): ang = np.where(ok, ang, ang[ok].mean())                         # disc-centre corner (r ~ 0): no angle, take the mean of the rim corners
        for j in range(3): UV0[3 * f + j] = (ang[j], vrow(role[f], S[(grp[f], CW[f, j])]))
    # UVMap tangents / binormals per corner (raw frame), orthonormal to the corner normal
    TA = np.zeros((NF * 3, 3)); BA = np.zeros((NF * 3, 3)); RAW = VR[CI].reshape(-1, 3, 3); degenerate = 0
    for f in range(NF):
        Pr = RAW[f]; U = UV0[3 * f: 3 * f + 3]; e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = U[1] - U[0], U[2] - U[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]
        if abs(r_) < 1e-14: degenerate += 1; r_ = 1e-14
        Tt = (e1 * d2[1] - e2 * d1[1]) / r_; Bt = (e2 * d1[0] - e1 * d2[0]) / r_
        for j in range(3):
            n = NRM[3 * f + j] / np.linalg.norm(NRM[3 * f + j]); t = Tt - n * (Tt @ n); t /= max(np.linalg.norm(t), 1e-20); s = 1.0 if np.cross(n, t) @ Bt >= 0 else -1.0
            TA[3 * f + j] = t; BA[3 * f + j] = np.cross(n, t) * s
    Ut, ui = uniq(UV0, 9); put(L0.one('UV'), 'd', Ut); put(L0.one('UVIndex'), 'i', ui); put(T0.one('Tangents'), 'd', TA); put(B0.one('Binormals'), 'd', BA)
    data = F.write_bytes(new); dst = os.path.join(OUT, 'fbx', pid + '.fbx'); open(dst, 'wb').write(data)
    # ---------------------------------------------------------------- re-read: whitelist of changed arrays
    d2_ = F.read(dst); g2 = [n for n in [n for n in d2_['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
    def arrays(gg):
        out = {}
        for k in gg.kids:
            if k.name in ('Vertices', 'PolygonVertexIndex', 'Edges'): out[k.name] = arr(k)
            elif k.name.startswith('LayerElement'):
                nm = F.value(k.one('Name').props[0]).decode() if k.one('Name') is not None else ''
                for c in k.kids:
                    if c.props and chr(c.props[0][0]) in 'dfil' and c.name not in ('Version',): out['%s[%s].%s' % (k.name, nm, c.name)] = np.asarray(arr(c))
        return out
    A0, A1 = arrays(src_g), arrays(g2); assert set(A0) == set(A1), (set(A0) ^ set(A1))
    diff = {k: {'sourceSha256': shab(np.ascontiguousarray(A0[k]).tobytes()), 'candidateSha256': shab(np.ascontiguousarray(A1[k]).tobytes()), 'changed': not (A0[k].shape == A1[k].shape and np.array_equal(A0[k], A1[k]))} for k in sorted(A0)}
    ALLOWED = {'LayerElementUV[UVMap].UV', 'LayerElementUV[UVMap].UVIndex', 'LayerElementTangent[UVMap].Tangents', 'LayerElementBinormal[UVMap].Binormals'}
    changed = {k for k, v in diff.items() if v['changed']}; assert changed <= ALLOWED, changed - ALLOWED
    mm0 = k1_fbx.batch_models(BATCH, {pid})[pid]; mm1 = k1_fbx.batch_models(dst, {pid})[pid]
    same = {'V': bool(np.array_equal(mm0['V'], mm1['V'])), 'corners': bool(np.array_equal(mm0['corners'], mm1['corners'])), 'N': bool(np.array_equal(mm0['N'], mm1['N'])), 'UV1': bool(np.array_equal(mm0['UV']['SourceProjection'], mm1['UV']['SourceProjection'])),
            'mat': bool(np.array_equal(mm0['mat'], mm1['mat'])), 'slots': mm0['slots'] == mm1['slots'] == P['slots'], 'lcl': mm0['lcl'] == mm1['lcl'], 'name': True}
    assert all(same.values()), same
    model_props = [[F.value(q) if chr(q[0]) != 'S' else F.value(q).decode('utf-8', 'replace') for q in p.props] for p in model.one('Properties70').kids]
    UVu = UV0.reshape(-1, 3, 2); rows = (1.0 - UVu[..., 1]) * N
    REP['parts'][pid] = {'name': M['name'], 'fbx': 'fbx/%s.fbx' % pid, 'sha256': shab(data), 'triangles': NF, 'slots': P['slots'], 'slotBinding': {s: SLOTROLE[s] for s in P['slots']},
                         'rolesBySlot': {s: {r: int(sum(1 for f in range(NF) if kmat[f] == s and role[f] == r)) for r in BANDS} for s in P['slots']}, 'groups': ginfo,
                         'uv0': {'uRange': [round(float(UV0[:, 0].min()), 4), round(float(UV0[:, 0].max()), 4)], 'rowsUsedByRole': {r: [round(float(rows[role == r].min()), 2), round(float(rows[role == r].max()), 2)] for r in BANDS if (role == r).any()},
                                 'degenerateTangentTriangles': degenerate}, 'arrays': diff, 'changedArrays': sorted(changed), 'unchangedChecks': same, 'modelProperties70': model_props, 'standaloneObjects': kinds,
                         'engineAxisCm': {'y': round(yc, 3), 'z': round(zc, 3)}}
    RENDER[pid] = {'role': role}
    for r_, (a, b) in BANDS.items():
        if (role == r_).any(): assert rows[role == r_].min() >= a + INSET - 0.5 and rows[role == r_].max() <= b - INSET + 0.5, (pid, r_)
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for pid, p in REP['parts'].items(): print('P3_BUILD', pid, p['sha256'][:12], p['rolesBySlot'], 'changed', p['changedArrays'], 'groups', [(g_['role'], g_['triangles'], g_['radiusRangeCm'], g_['meridianCm']) for g_ in p['groups']], 'u', p['uv0']['uRange'], 'degenerate', p['uv0']['degenerateTangentTriangles'])
print('TEX', REP['textures'])
