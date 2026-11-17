# ART-K01-01 candidate-nose-surface-p5 (Claude, MAIN587 nose surface, contract ART-K01-01-nose-surface-main587.json): material sample on the existing dark edging of the
# K-01 nose: parts part_02460 / part_02461 / part_02462 of SourceData/FBX/batch_013.fbx, each written as a standalone single-part FBX.
#   faces : a SUBSET of the contract's allowed polygons - only allowed faces on the dark slot mat_0237 that form closed physical pieces. An allowed component is dropped when
#           it touches a same-slot face outside the allowed list across a flat edge (crease < 20 deg): changing it would end the new material in the middle of one surface.
#           The light mat_0239 faces of the allowed list are NOT changed for the same reason (their plane continues aft of x = 920 cm outside the allowed domain).
#   roles : 'trim'  = the narrow dark strips under the light corner panels (part_02461 / part_02462), 'field' = the lower chin corner pieces (part_02460).
#   slot  : one private slot mat_k01nose appended after the two original slots of each part (Material node cloned, its OO connection placed after the two existing
#           material connections, Definitions counts updated); only the selected faces move to slot 2.
#   UV0   : every selected component gets a planar projection on its own principal plane (a small share of its third axis is sheared in so no triangle collapses), one
#           density for all, shelf-packed into the role's region of one 1024 atlas; the content of a region is one even material (role in the map), so chart orientation
#           and stretch cannot show. Every other corner keeps its UV0 value and index; the UV table is extended (existing entries untouched).
#   atlas : BaseColor sRGB + ORM linear (R AO 1, G roughness, B metallic): field = quiet dark coated surface (nonmetal) with restrained broad value variation (+-3 %),
#           trim = even satin edge material. No painted light / shadow, lines, bolts, wear or lettering.
# Everything else (positions, index order / winding, edges, normals, UV1 + its tangents, the other faces' slots, model node) is copied from the batch file and checked.
# Usage: python n5_build.py <out dir> [design]
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as F; import k1_fbx
OUT = sys.argv[1]; DESIGN = sys.argv[2] if len(sys.argv) > 2 else 'v1'
for d_ in ('fbx', 'textures', 'data'): os.makedirs(os.path.join(OUT, d_), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); shab = lambda b: hashlib.sha256(b).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-nose-surface-main587.json'); CT = jl(CONP)
for s in CT['sources']: assert sha(s['path']) == s['sha256'], s['path']
for p_ in CT['parts']: assert sha(p_['native']['path']) == p_['native']['sha256'], p_['id']
BATCH = [s['path'] for s in CT['sources'] if s['path'].endswith('batch_013.fbx')][0]; MAN = jl(os.path.join(LAB, 'SourceData', 'import-manifest.json')); PARTS = {p['id']: p for p in MAN['parts']}
D = {'v1': {'field': {'bc': (64, 70, 72), 'rough': 0.62, 'metal': 0.0, 'variation': 0.03}, 'trim': {'bc': (110, 114, 118), 'rough': 0.40, 'metal': 0.9, 'variation': 0.0}},
     'v2': {'field': {'bc': (64, 70, 72), 'rough': 0.62, 'metal': 0.0, 'variation': 0.03}, 'trim': {'bc': (134, 138, 138), 'rough': 0.38, 'metal': 0.0, 'variation': 0.0}}}[DESIGN]
ROLE = {'part_02460': 'field', 'part_02461': 'trim', 'part_02462': 'trim'}; DARK, NEWSLOT, N = 'mat_0237', 'mat_k01nose', 1024
REGION = {'field': (32, 32, 992, 608), 'trim': (32, 704, 992, 992)}; GAP = 12; FLATDEG = 20.0      # x0, y0, x1, y1 (px, rows top-down); the rows between hold the dilated edges
SC = np.array([100.0, -100.0, 100.0]); arr = lambda nd: F.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F.array(t, np.asarray(a_).reshape(-1)))
DOC = F.read(BATCH)
def extract(pid):                                                                       # standalone FBX of one part out of the batch (MAIN577 p3 recipe)
    new = {'version': DOC['version'], 'top': [F.clone(nd) for nd in DOC['top']], 'footId': DOC['footId']}
    obj = [n for n in new['top'] if n.name == 'Objects'][0]; con = [n for n in new['top'] if n.name == 'Connections'][0]
    model = [n for n in obj.kids if n.name == 'Model' and F.value(n.props[1]).split(b'\x00')[0] == pid.encode()]; assert len(model) == 1, pid; mid = F.value(model[0].props[0])
    links = [(F.value(c.props[1]), F.value(c.props[2])) for c in con.kids]; keep = {mid} | {a for a, b in links if b == mid}
    obj.kids = [n for n in obj.kids if F.value(n.props[0]) in keep]; con.kids = [c for c in con.kids if F.value(c.props[1]) in keep and (F.value(c.props[2]) in keep or F.value(c.props[2]) == 0)]
    kinds = {}
    for n in obj.kids: kinds[n.name] = kinds.get(n.name, 0) + 1
    assert kinds == {'Model': 1, 'Geometry': 1, 'Material': 2}, kinds
    return new, obj, con, model[0], mid, kinds
# ------------------------------------------------------------------ pass 1: geometry, selection, components, charts
G = {}
for prt in CT['parts']:
    pid = prt['id']; new, obj, con, model, mid, kinds = extract(pid); g = [n for n in obj.kids if n.name == 'Geometry'][0]; mats = [n for n in obj.kids if n.name == 'Material']
    slots = [F.value(m.props[1]).split(b'\x00')[0].decode() for m in mats]; assert slots == prt['slots'] == PARTS[pid]['slots'], (pid, slots)
    VR = arr(g.one('Vertices')).reshape(-1, 3); PVI = arr(g.one('PolygonVertexIndex')); assert np.all(PVI[2::3] < 0); CI = PVI.copy(); CI[2::3] = -CI[2::3] - 1; NF = len(CI) // 3; assert NF == prt['triangles'] and len(VR) == prt['vertices']
    ln = g.one('LayerElementNormal'); NRM = arr(ln.one('Normals')).reshape(-1, 3)[arr(ln.one('NormalsIndex'))]; assert len(NRM) == 3 * NF
    MATL = g.one('LayerElementMaterial'); MAT = arr(MATL.one('Materials')).astype(np.int32).copy(); assert len(MAT) == NF
    ORG = np.array(prt['originCm'], float); assert np.allclose(ORG, PARTS[pid]['origin'], atol=1e-3); W = VR * SC + ORG; T = W[CI].reshape(-1, 3, 3); TRI = CI.reshape(-1, 3)
    allowed = np.zeros(NF, bool); allowed[prt['allowedSourcePolygons']] = True; assert allowed.sum() == prt['allowedMaximumTriangles'] and np.all(T[allowed][..., 0] >= 920 - 0.05) and np.all(T[allowed][..., 2] <= 135 + 0.05)
    fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); AR = 0.5 * np.linalg.norm(fn, axis=1); cn = (NRM.reshape(-1, 3, 3) * np.array([1, -1, 1])).mean(1); fn = np.where((np.einsum('ij,ij->i', fn, cn) < 0)[:, None], -fn, fn); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    WK = {}; WV = np.array([WK.setdefault(tuple(np.round(p, 2)), len(WK)) for p in W]); CW = WV[TRI]; e2f = {}
    for f in range(NF):
        for j in range(3): e2f.setdefault(tuple(sorted((int(CW[f, j]), int(CW[f, (j + 1) % 3])))), []).append(f)
    di = slots.index(DARK); cand = np.where(allowed & (MAT == di))[0]; par = {int(f): int(f) for f in cand}
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for fs in e2f.values():
        fs = [f for f in fs if f in par]
        for h in fs[1:]: par[find(h)] = find(fs[0])
    comps = {}
    for f in cand: comps.setdefault(find(int(f)), []).append(int(f))
    kept, dropped = [], []
    for fs in sorted(comps.values(), key=lambda fs: fs[0]):
        open_edges = [(f, h) for f in fs for j in range(3) for h in e2f[tuple(sorted((int(CW[f, j]), int(CW[f, (j + 1) % 3]))))] if h != f and not allowed[h] and MAT[h] == di and math.degrees(math.acos(float(np.clip(fn[f] @ fn[h], -1, 1)))) < FLATDEG]
        (dropped if open_edges else kept).append({'faces': fs, 'flatNeighboursOutside': sorted({int(h) for _, h in open_edges})})
    light = np.where(allowed & (MAT != di))[0]; lightopen = sorted({int(h) for f in light for j in range(3) for h in e2f[tuple(sorted((int(CW[f, j]), int(CW[f, (j + 1) % 3]))))] if not allowed[h] and MAT[h] == MAT[f] and math.degrees(math.acos(float(np.clip(fn[f] @ fn[h], -1, 1)))) < FLATDEG})
    for c in kept:                                                                       # chart: principal plane of the component (cm), third axis sheared in
        fs = np.array(c['faces']); P = T[fs].reshape(-1, 3); ctr = P.mean(0); _, _, vt = np.linalg.svd(P - ctr, full_matrices=False); a1, a2, a3 = vt[0], vt[1], vt[2]
        q = np.stack([(P - ctr) @ a1 + 0.35 * ((P - ctr) @ a3), (P - ctr) @ a2 + 0.20 * ((P - ctr) @ a3)], -1).reshape(-1, 3, 2); c['q'] = q - q.reshape(-1, 2).min(0); c['size'] = c['q'].reshape(-1, 2).max(0)
        c['areaM2'] = float(AR[fs].sum() / 1e4); c['boundsCm'] = [P.min(0).round(1).tolist(), P.max(0).round(1).tolist()]; c['meanNormal'] = (fn[fs] * AR[fs, None]).sum(0); c['meanNormal'] = (c['meanNormal'] / np.linalg.norm(c['meanNormal'])).round(3).tolist()
    G[pid] = dict(new=new, obj=obj, con=con, model=model, mid=mid, g=g, mats=mats, slots=slots, VR=VR, CI=CI, NF=NF, NRM=NRM, MATL=MATL, MAT=MAT, T=T, AR=AR, allowed=allowed, kept=kept, dropped=dropped, lightAllowed=len(light), lightOpen=lightopen, kinds=kinds, di=di)
# ------------------------------------------------------------------ one density for all charts, shelf-pack per role region
def pack(dens):
    pos = {}
    for role, (x0, y0, x1, y1) in REGION.items():
        items = sorted(((pid, i, c) for pid in G for i, c in enumerate(G[pid]['kept']) if ROLE[pid] == role), key=lambda t: -t[2]['size'][1]); x, y, rowh = x0, y0, 0.0
        for pid, i, c in items:
            w, h = c['size'] * dens
            if x + w > x1: x = x0; y += rowh + GAP; rowh = 0.0
            if x + w > x1 or y + h > y1: return None
            pos[(pid, i)] = (x, y); x += w + GAP; rowh = max(rowh, h)
    return pos
DENS = 4.0
while pack(DENS) is None: DENS *= 0.97
POS = pack(DENS)
# ------------------------------------------------------------------ atlas (role in the map)
bc = np.zeros((N, N, 3)); orm = np.zeros((N, N, 3)); rng = np.random.RandomState(587); yy, xx = np.mgrid[0:N, 0:N]
ymid = (REGION['field'][3] + REGION['trim'][1]) // 2
for role, rows in (('field', slice(0, ymid)), ('trim', slice(ymid, N))):
    d = D[role]; var = np.zeros((N, N))
    for _ in range(7): cx, cy, r_, s_ = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(120, 260), rng.uniform(-1, 1); var += s_ * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r_ ** 2))
    var = var / max(np.abs(var).max(), 1e-9) * d['variation']; bc[rows] = (np.array(d['bc'], float)[None, None] * (1 + var[..., None]))[rows]; orm[rows] = (255.0, d['rough'] * 255, d['metal'] * 255)
pb, po = os.path.join(OUT, 'textures', 'T_K01Nose_BC.png'), os.path.join(OUT, 'textures', 'T_K01Nose_ORM.png')
Image.fromarray(np.clip(np.round(bc), 0, 255).astype(np.uint8), 'RGB').save(pb); Image.fromarray(np.clip(np.round(orm), 0, 255).astype(np.uint8), 'RGB').save(po)
# ------------------------------------------------------------------ pass 2: write each part
REP = {'schema': 'n5-build/1', 'design': DESIGN, 'designValues': D, 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'batch': {'path': rel(BATCH), 'sha256': sha(BATCH)}, 'newSlot': NEWSLOT, 'atlasRegionsPx': REGION, 'chartDensityPxPerCm': round(DENS, 4),
       'selectionRule': 'allowed faces on %s whose connected component has no flat (< %.0f deg) edge to a same-slot face outside the allowed list; allowed faces on the light slot are not changed' % (DARK, FLATDEG), 'parts': {},
       'textures': {'bc': {'file': 'textures/T_K01Nose_BC.png', 'sha256': sha(pb), 'size': [N, N], 'settings': 'sRGB / Default BC1'}, 'orm': {'file': 'textures/T_K01Nose_ORM.png', 'sha256': sha(po), 'size': [N, N], 'settings': 'linear / Masks, R AO G roughness B metallic'}}}
CAND = {'parts': {}, 'materials': {'K01Nose': {'bc': 'textures/T_K01Nose_BC.png', 'orm': 'textures/T_K01Nose_ORM.png'}}}
for prt in CT['parts']:
    pid = prt['id']; X = G[pid]; new, obj, con, g, mats, mid, NF, VR, CI, NRM, MAT = X['new'], X['obj'], X['con'], X['g'], X['mats'], X['mid'], X['NF'], X['VR'], X['CI'], X['NRM'], X['MAT']
    ids = {F.value(n.props[0]) for n in obj.kids}; nid = int(hashlib.sha256((NEWSLOT + '|MAIN587|' + pid).encode()).hexdigest()[:8], 16)
    while nid in ids: nid += 1
    nm = F.clone(mats[-1]); nm.props[0] = F.scalar('L', nid); nm.props[1] = F.string(NEWSLOT.encode() + b'\x00\x01Material'); obj.kids.insert(obj.kids.index(mats[-1]) + 1, nm)
    last = max(i for i, c in enumerate(con.kids) if F.value(c.props[2]) == mid and F.value(c.props[1]) in {F.value(m.props[0]) for m in mats}); nc = F.clone(con.kids[last]); nc.props[1] = F.scalar('L', nid); con.kids.insert(last + 1, nc)
    want = dict(X['kinds'], GlobalSettings=1); want['Material'] += 1; defs = [n for n in new['top'] if n.name == 'Definitions'][0]
    for k in defs.kids:
        if k.name == 'Count': k.props[0] = F.scalar(chr(k.props[0][0]), sum(want.values()))
        if k.name == 'ObjectType':
            for c in k.kids:
                if c.name == 'Count': c.props[0] = F.scalar(chr(c.props[0][0]), want[F.value(k.props[0]).decode()])
    U0L = [u for u in g.find('LayerElementUV') if F.value(u.one('Name').props[0]) == b'UVMap'][0]; T0L = [t for t in g.find('LayerElementTangent') if F.value(t.one('Name').props[0]) == b'UVMap'][0]; B0L = [b for b in g.find('LayerElementBinormal') if F.value(b.one('Name').props[0]) == b'UVMap'][0]
    assert [F.value(u.one('Name').props[0]) for u in g.find('LayerElementUV')] == [b'UVMap', b'SourceProjection']
    UVT = arr(U0L.one('UV')).reshape(-1, 2); UVI = arr(U0L.one('UVIndex')).astype(np.int64); TAN = arr(T0L.one('Tangents')).reshape(-1, 3).copy(); BIN = arr(B0L.one('Binormals')).reshape(-1, 3).copy()
    FS, newuv, cinfo = [], [], []
    for i, c in enumerate(X['kept']):
        x, y = POS[(pid, i)]; px = c['q'] * DENS + np.array([x, y]); uv = np.stack([px[..., 0] / N, 1.0 - px[..., 1] / N], -1); FS += c['faces']; newuv.append(uv.reshape(-1, 2)); x0, y0, x1, y1 = REGION[ROLE[pid]]
        assert px[..., 0].min() >= x0 - 1e-6 and px[..., 0].max() <= x1 + 1e-6 and px[..., 1].min() >= y0 - 1e-6 and px[..., 1].max() <= y1 + 1e-6
        cinfo.append({'role': ROLE[pid], 'triangles': len(c['faces']), 'areaM2': round(c['areaM2'], 3), 'boundsShipCm': c['boundsCm'], 'meanNormalShip': c['meanNormal'], 'atlasRectPx': [round(float(v), 1) for v in (px[..., 0].min(), px[..., 1].min(), px[..., 0].max(), px[..., 1].max())]})
    newuv = np.concatenate(newuv); corners = np.array([3 * f + j for f in FS for j in range(3)]); assert len(set(FS)) == len(FS)
    UVT2 = np.concatenate([UVT, newuv]); UVI2 = UVI.copy(); UVI2[corners] = len(UVT) + np.arange(len(corners)); RAW = VR[CI].reshape(-1, 3, 3)
    for i, f in enumerate(FS):
        Pr = RAW[f]; U = newuv[3 * i: 3 * i + 3]; e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = U[1] - U[0], U[2] - U[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]; assert abs(r_) > 1e-10, (pid, f, r_)
        Tt = (e1 * d2[1] - e2 * d1[1]) / r_; Bt = (e2 * d1[0] - e1 * d2[0]) / r_
        for j in range(3):
            c = 3 * f + j; n = NRM[c] / np.linalg.norm(NRM[c]); t = Tt - n * (Tt @ n); t /= np.linalg.norm(t); sgn = 1.0 if np.cross(n, t) @ Bt >= 0 else -1.0; TAN[c] = t; BIN[c] = np.cross(n, t) * sgn
    SI = len(X['slots']); MAT2 = MAT.copy(); MAT2[FS] = SI
    put(U0L.one('UV'), 'd', UVT2); put(U0L.one('UVIndex'), 'i', UVI2.astype(np.int32)); put(T0L.one('Tangents'), 'd', TAN); put(B0L.one('Binormals'), 'd', BIN); put(X['MATL'].one('Materials'), 'i', MAT2)
    data = F.write_bytes(new); dst = os.path.join(OUT, 'fbx', pid + '.fbx'); open(dst, 'wb').write(data)
    # ---------------------------------------------------------------- re-read: array / corner whitelist against the batch geometry
    src_g = [n for n in [n for n in DOC['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry' and F.value(n.props[1]).split(b'\x00')[0] == pid.encode()][0]
    g2 = [n for n in [n for n in F.read(dst)['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
    def arrays(gg):
        out = {}
        for k in gg.kids:
            if k.name in ('Vertices', 'PolygonVertexIndex', 'Edges'): out[k.name] = np.asarray(arr(k))
            elif k.name.startswith('LayerElement'):
                nmn = F.value(k.one('Name').props[0]).decode() if k.find('Name') else ''
                for c in k.kids:
                    if c.props and chr(c.props[0][0]) in 'dfil' and c.name != 'Version': out['%s[%s].%s' % (k.name, nmn, c.name)] = np.asarray(arr(c))
        return out
    A0, A1 = arrays(src_g), arrays(g2); assert set(A0) == set(A1)
    diff = {k: {'sourceSha256': shab(np.ascontiguousarray(A0[k]).tobytes()), 'candidateSha256': shab(np.ascontiguousarray(A1[k]).tobytes()), 'changed': not (A0[k].shape == A1[k].shape and np.array_equal(A0[k], A1[k]))} for k in sorted(A0)}
    WL = {'LayerElementUV[UVMap].UV', 'LayerElementUV[UVMap].UVIndex', 'LayerElementTangent[UVMap].Tangents', 'LayerElementBinormal[UVMap].Binormals', 'LayerElementMaterial[].Materials'}
    changed = {k for k, v in diff.items() if v['changed']}; assert changed <= WL, changed - WL
    other = np.setdiff1d(np.arange(NF * 3), corners); ofaces = np.setdiff1d(np.arange(NF), FS); u0, u1 = A0['LayerElementUV[UVMap].UV'].reshape(-1, 2), A1['LayerElementUV[UVMap].UV'].reshape(-1, 2); i0, i1 = A0['LayerElementUV[UVMap].UVIndex'], A1['LayerElementUV[UVMap].UVIndex']
    uvs = u1[i1].reshape(-1, 3, 2)[FS]; ua, ub = uvs[:, 1] - uvs[:, 0], uvs[:, 2] - uvs[:, 0]; uva = np.abs(ua[:, 0] * ub[:, 1] - ua[:, 1] * ub[:, 0]) / 2
    corner = {'uvTablePrefixIdentical': bool(np.array_equal(u1[:len(u0)], u0)), 'unselectedUvIndexIdentical': bool(np.array_equal(i0[other], i1[other])), 'unselectedUvValuesIdentical': bool(np.array_equal(u0[i0[other]], u1[i1[other]])),
              'unselectedTangentsIdentical': bool(np.array_equal(A0['LayerElementTangent[UVMap].Tangents'].reshape(-1, 3)[other], A1['LayerElementTangent[UVMap].Tangents'].reshape(-1, 3)[other])),
              'unselectedBinormalsIdentical': bool(np.array_equal(A0['LayerElementBinormal[UVMap].Binormals'].reshape(-1, 3)[other], A1['LayerElementBinormal[UVMap].Binormals'].reshape(-1, 3)[other])),
              'unselectedFaceSlotsIdentical': bool(np.array_equal(A0['LayerElementMaterial[].Materials'][ofaces], A1['LayerElementMaterial[].Materials'][ofaces])), 'selectedFacesOnNewSlot': bool(np.all(A1['LayerElementMaterial[].Materials'][FS] == SI)),
              'selectedFacesWereOnDarkSlot': bool(np.all(A0['LayerElementMaterial[].Materials'][FS] == X['di'])), 'selectedFacesAllAllowed': bool(np.all(X['allowed'][FS])), 'selectedUvInsideUnitSquare': bool(uvs.min() >= 0 and uvs.max() <= 1), 'minSelectedUvTriangleArea': float(uva.min())}
    assert all(v for v in corner.values() if isinstance(v, bool)) and corner['minSelectedUvTriangleArea'] > 1e-9, corner
    m0 = k1_fbx.batch_models(BATCH, {pid})[pid]; m1 = k1_fbx.batch_models(dst, {pid})[pid]
    same = {'V': bool(np.array_equal(m0['V'], m1['V'])), 'corners': bool(np.array_equal(m0['corners'], m1['corners'])), 'N': bool(np.array_equal(m0['N'], m1['N'])), 'UV1': bool(np.array_equal(m0['UV']['SourceProjection'], m1['UV']['SourceProjection'])),
            'slots': m1['slots'] == X['slots'] + [NEWSLOT], 'lcl': m0['lcl'] == m1['lcl'], 'triangles': int((m1['sizes'] - 2).sum()) == NF == prt['triangles']}
    assert all(same.values()), same
    REP['parts'][pid] = {'fbx': 'fbx/%s.fbx' % pid, 'sha256': shab(data), 'triangles': NF, 'vertices': len(VR), 'slots': m1['slots'], 'role': ROLE[pid], 'newSlot': {'index': SI, 'name': NEWSLOT, 'materialId': nid, 'faces': len(FS)},
                         'selectedPolygons': sorted(FS), 'allowedPolygons': int(X['allowed'].sum()), 'allowedOnLightSlotNotChanged': {'count': X['lightAllowed'], 'flatNeighboursOutsideAllowed': X['lightOpen']},
                         'droppedDarkComponents': [{'faces': c['faces'], 'flatNeighboursOutsideAllowed': c['flatNeighboursOutside']} for c in X['dropped']], 'components': cinfo, 'arrays': diff, 'changedArrays': sorted(changed), 'cornerChecks': corner, 'unchangedChecks': same,
                         'standaloneObjects': dict(X['kinds'], Material=3)}
    CAND['parts'][pid] = {'fbx': 'fbx/%s.fbx' % pid, 'slotMaterials': dict({s: 'SRC' for s in X['slots']}, **{NEWSLOT: 'K01Nose'})}
REP['totals'] = {'selectedFaces': sum(p['newSlot']['faces'] for p in REP['parts'].values()), 'allowedFaces': sum(p['allowedPolygons'] for p in REP['parts'].values()), 'addedTriangles': 0}
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump(CAND, open(os.path.join(OUT, 'data', 'candidate.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
for pid, p in REP['parts'].items(): print('N5_BUILD', pid, p['sha256'][:12], p['slots'], 'selected', p['newSlot']['faces'], 'of allowed', p['allowedPolygons'], 'comps', [(c['triangles'], c['areaM2']) for c in p['components']], 'dropped', [len(c['faces']) for c in p['droppedDarkComponents']], 'light not changed', p['allowedOnLightSlotNotChanged']['count'], 'open', len(p['allowedOnLightSlotNotChanged']['flatNeighboursOutsideAllowed']), 'changed', len(p['changedArrays']))
print('density px/cm', REP['chartDensityPxPerCm'], 'totals', REP['totals'], 'tex', REP['textures']['bc']['sha256'][:12], REP['textures']['orm']['sha256'][:12])
