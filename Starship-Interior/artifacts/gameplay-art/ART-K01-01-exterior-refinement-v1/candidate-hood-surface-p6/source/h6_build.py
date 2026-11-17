# ART-K01-01 candidate-hood-surface-p6 (Claude, MAIN588 hood surface, contract ART-K01-01-hood-surface-main588.json): material sample on the complete K-01 hood - the one
# connected plate of part_02463 (SourceData/FBX/batch_013.fbx), source polygons 303-417 (115 faces, 4.54 m2, all on mat_0239), written as a standalone single-part FBX.
#   faces : exactly the contract list. The list is a closed physical piece: no edge of it is shared with any other face of the part (checked).
#   slot  : one private slot mat_k01hood588 appended after the two original slots (Material node cloned, its OO connection placed after the two existing material
#           connections, Definitions counts updated); only the 115 faces move to slot 2.
#   UV0   : one planar chart on the hood's own plane (u = ship y in the plane, v = up the slope; the tiny edge chamfers get a small share of their depth sheared in so
#           no triangle collapses), ~2.75 px/cm in one 1024 atlas with a 32 px margin. Every other corner keeps its UV0 value and index (UV table extended).
#   atlas : BaseColor sRGB + ORM linear (R AO 1, G roughness, B metallic 0). Two broad coating zones cut by distance from the plate's own outline:
#           field = the quiet light hull coating (matched to the installed look of this plate, restrained broad value variation), matte;
#           frame = a wide band along the whole outline in a darker tone of the same cool grey family, satin (clearly lower roughness), inner corners rounded.
#           One antialiased step between them; texels outside the outline carry the frame values (no bleed at any mip). No lines, bevel light / shadow, bolts,
#           wear, lettering, hatches or emission. No normal map: the plate is flat and nothing here needs one.
# Everything else (positions, index order / winding, edges, normals, UV1 + its tangents, the other 1107 faces' slots / UV0 / tangents, model node) is copied and checked.
# Usage: python h6_build.py <out dir> [design]
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as F; import k1_fbx
OUT = sys.argv[1]; DESIGN = sys.argv[2] if len(sys.argv) > 2 else 'v1'
for d_ in ('fbx', 'textures', 'data'): os.makedirs(os.path.join(OUT, d_), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); shab = lambda b: hashlib.sha256(b).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-hood-surface-main588.json'); CT = jl(CONP); assert len(CT['parts']) == 1; PRT = CT['parts'][0]; PID = PRT['id']
for s in CT['sources']: assert sha(s['path']) == s['sha256'], s['path']
for k in ('measurement', 'backingClearance'): assert sha(CT[k]['path']) == CT[k]['sha256'], k
assert sha(PRT['native']['path']) == PRT['native']['sha256'] and os.path.normcase(os.path.join(CT['output']['root'], CT['output']['source'])) == os.path.normcase(HERE)
BATCH = [s['path'] for s in CT['sources'] if s['path'].endswith('batch_013.fbx')][0]; MAN = jl(os.path.join(LAB, 'SourceData', 'import-manifest.json')); MP = [p for p in MAN['parts'] if p['id'] == PID][0]
LIGHT = (164, 167, 162)                                                                 # the plate's installed light coating as this material renders it (fitted on the CPU pair, see README)
D = {'v1': {'what': 'light matte field inside a wide darker satin frame', 'field': {'bc': LIGHT, 'rough': 0.62, 'variation': 0.02}, 'frame': {'bc': (128, 136, 139), 'rough': 0.30}, 'frameCm': 24.0, 'topCm': 24.0, 'cornerRadiusCm': 9.0},
     'v2': {'what': 'broad matte darker coating field below the windshield inside a wide border of the installed light coating, satin', 'field': {'bc': (104, 112, 116), 'rough': 0.82, 'variation': 0.02}, 'frame': {'bc': LIGHT, 'rough': 0.42},
            'frameCm': 24.0, 'topCm': 8.0, 'cornerRadiusCm': 12.0}}[DESIGN]
NEWSLOT, N, MARGIN = 'mat_k01hood588', 1024, 32; SC = np.array([100.0, -100.0, 100.0]); arr = lambda nd: F.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F.array(t, np.asarray(a_).reshape(-1)))
DOC = F.read(BATCH)
# ------------------------------------------------------------------ standalone FBX of the part out of the batch (MAIN577 p3 recipe)
new = {'version': DOC['version'], 'top': [F.clone(nd) for nd in DOC['top']], 'footId': DOC['footId']}
obj = [n for n in new['top'] if n.name == 'Objects'][0]; con = [n for n in new['top'] if n.name == 'Connections'][0]
model = [n for n in obj.kids if n.name == 'Model' and F.value(n.props[1]).split(b'\x00')[0] == PID.encode()]; assert len(model) == 1; mid = F.value(model[0].props[0])
links = [(F.value(c.props[1]), F.value(c.props[2])) for c in con.kids]; keep = {mid} | {a for a, b in links if b == mid}
obj.kids = [n for n in obj.kids if F.value(n.props[0]) in keep]; con.kids = [c for c in con.kids if F.value(c.props[1]) in keep and (F.value(c.props[2]) in keep or F.value(c.props[2]) == 0)]
kinds = {}
for n in obj.kids: kinds[n.name] = kinds.get(n.name, 0) + 1
assert kinds == {'Model': 1, 'Geometry': 1, 'Material': 2}, kinds
g = [n for n in obj.kids if n.name == 'Geometry'][0]; mats = [n for n in obj.kids if n.name == 'Material']; slots = [F.value(m.props[1]).split(b'\x00')[0].decode() for m in mats]; assert slots == PRT['slots'] == MP['slots'], slots
VR = arr(g.one('Vertices')).reshape(-1, 3); PVI = arr(g.one('PolygonVertexIndex')); assert np.all(PVI[2::3] < 0); CI = PVI.copy(); CI[2::3] = -CI[2::3] - 1; NF = len(CI) // 3; assert NF == PRT['triangles'] and len(VR) == PRT['vertices']
ln = g.one('LayerElementNormal'); NRM = arr(ln.one('Normals')).reshape(-1, 3)[arr(ln.one('NormalsIndex'))]; assert len(NRM) == 3 * NF
MATL = g.one('LayerElementMaterial'); MAT = arr(MATL.one('Materials')).astype(np.int32).copy(); assert len(MAT) == NF
ORG = np.array(PRT['originCm'], float); assert np.allclose(ORG, MP['origin'], atol=1e-3); W = VR * SC + ORG; T = W[CI].reshape(-1, 3, 3); TRI = CI.reshape(-1, 3)
FS = list(PRT['allowedSourcePolygons']); assert FS == list(range(303, 418)) and len(FS) == PRT['allowedMaximumTriangles'] == 115 and np.all(MAT[FS] == slots.index('mat_0239'))
lo, hi = T[FS].reshape(-1, 3).min(0), T[FS].reshape(-1, 3).max(0); assert np.allclose(lo, PRT['selectedBoundsCm'][0], atol=0.05) and np.allclose(hi, PRT['selectedBoundsCm'][1], atol=0.05)
fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); AR = 0.5 * np.linalg.norm(fn, axis=1); cn = (NRM.reshape(-1, 3, 3) * np.array([1, -1, 1])).mean(1); fn = np.where((np.einsum('ij,ij->i', fn, cn) < 0)[:, None], -fn, fn); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
assert abs(AR[FS].sum() / 1e4 - PRT['componentAreaM2']) < 2e-3
WK = {}; WV = np.array([WK.setdefault(tuple(np.round(p, 2)), len(WK)) for p in W]); CW = WV[TRI]; e2f = {}
for f in range(NF):
    for j in range(3): e2f.setdefault(tuple(sorted((int(CW[f, j]), int(CW[f, (j + 1) % 3])))), []).append(f)
fset = set(FS); outside_nb = sorted({h for f in FS for j in range(3) for h in e2f[tuple(sorted((int(CW[f, j]), int(CW[f, (j + 1) % 3]))))] if h not in fset}); assert not outside_nb, outside_nb      # closed physical piece
par = {f: f for f in FS}
def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for fs in e2f.values():
    fs = [f for f in fs if f in par]
    for h in fs[1:]: par[find(h)] = find(fs[0])
assert len({find(f) for f in FS}) == 1                                                  # one connected plate
# ------------------------------------------------------------------ plane chart
n0 = fn[max(FS, key=lambda f: AR[f])]; big = [f for f in FS if float(fn[f] @ n0) > 0.999]; nP = (fn[big] * AR[big, None]).sum(0); nP /= np.linalg.norm(nP); assert all(float(fn[f] @ nP) > 0.999 for f in big) and AR[big].sum() / AR[FS].sum() > 0.97      # one flat plate + small chamfers
uA = np.array([0.0, 1.0, 0.0]); uA = uA - nP * (uA @ nP); uA /= np.linalg.norm(uA); vA = np.cross(nP, uA); vA = vA if vA[2] > 0 else -vA; ctr = T[big].reshape(-1, 3).mean(0)
def chart(p): d = p - ctr; dep = d @ nP; return np.stack([d @ uA + 0.35 * dep, d @ vA + 0.20 * dep], -1)      # cm in the plate plane (+ sheared depth for the chamfers)
Q = chart(T[FS]); qlo, qhi = Q.reshape(-1, 2).min(0), Q.reshape(-1, 2).max(0); DENS = (N - 2 * MARGIN) / float((qhi - qlo).max())
px = lambda q: np.stack([MARGIN + (q[..., 0] - qlo[0]) * DENS, MARGIN + (qhi[1] - q[..., 1]) * DENS], -1)     # image px (rows top-down, +v up)
E = {}
for i, f in enumerate(FS):
    for j in range(3): k = tuple(sorted((int(CW[f, j]), int(CW[f, (j + 1) % 3])))); E.setdefault(k, []).append((Q[i, j], Q[i, (j + 1) % 3]))
BND = [v[0] for v in E.values() if len(v) == 1]; assert len(BND) >= 4
# ------------------------------------------------------------------ atlas: two broad coating zones by distance from the plate's own outline
mask = Image.new('L', (N, N), 0); dr = ImageDraw.Draw(mask)
for i in range(len(FS)): dr.polygon([tuple(map(float, p)) for p in px(Q[i])], fill=255)
inside = np.asarray(mask) > 0; XX, YY = np.meshgrid(qlo[0] + (np.arange(N) + 0.5 - MARGIN) / DENS, qhi[1] - (np.arange(N) + 0.5 - MARGIN) / DENS); clear = np.full((N, N), np.inf); ntop = 0
for a, b in BND:                                                                         # distance to each outline edge minus that edge's border width (the top edge = the one under the windshield)
    top = min(a[1], b[1]) > qhi[1] - 4.0; wid = D['topCm'] if top else D['frameCm']; ntop += int(top)
    ab = b - a; L2 = float(ab @ ab); t = np.clip(((XX - a[0]) * ab[0] + (YY - a[1]) * ab[1]) / max(L2, 1e-12), 0, 1); clear = np.minimum(clear, np.hypot(XX - (a[0] + t * ab[0]), YY - (a[1] + t * ab[1])) - wid)
assert ntop >= 1; core = (inside & (clear > 0)).astype(np.float32); sig = D['cornerRadiusCm'] * DENS / 2.0
soft = np.asarray(Image.fromarray((core * 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(sig))).astype(np.float64) / 255.0            # rounds the inner corners; straight edges stay at frameCm
wF = np.clip((soft - 0.5) * (sig * 2.5066 / 2.0) + 0.5, 0, 1)                           # field weight: ~2-texel antialiased step at the 0.5 level of the blurred mask
rng = np.random.RandomState(588); yy, xx = np.mgrid[0:N, 0:N]; var = np.zeros((N, N))
for _ in range(7): cx, cy, r_, s_ = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(180, 340), rng.uniform(-1, 1); var += s_ * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r_ ** 2))
var = var / max(np.abs(var).max(), 1e-9) * D['field']['variation']
field = np.array(D['field']['bc'], float)[None, None] * (1 + var[..., None]); frame = np.array(D['frame']['bc'], float)[None, None] * np.ones((N, N, 1)); w3 = wF[..., None]
bc = frame * (1 - w3) + field * w3; ro = D['frame']['rough'] * (1 - wF) + D['field']['rough'] * wF; orm = np.stack([np.full((N, N), 255.0), ro * 255, np.zeros((N, N))], -1)
pb, po = os.path.join(OUT, 'textures', 'T_K01Hood588_BC.png'), os.path.join(OUT, 'textures', 'T_K01Hood588_ORM.png')
Image.fromarray(np.clip(np.round(bc), 0, 255).astype(np.uint8), 'RGB').save(pb); Image.fromarray(np.clip(np.round(orm), 0, 255).astype(np.uint8), 'RGB').save(po)
zone = {'fieldShareOfPlate': round(float(wF[inside].mean()), 3), 'frameShareOfPlate': round(float(1 - wF[inside].mean()), 3), 'transitionTexels': int(((wF > 0.02) & (wF < 0.98) & inside).sum()), 'plateTexels': int(inside.sum())}
# ------------------------------------------------------------------ append the private material slot
ids = {F.value(n.props[0]) for n in obj.kids}; nid = int(hashlib.sha256((NEWSLOT + '|MAIN588|' + PID).encode()).hexdigest()[:8], 16)
while nid in ids: nid += 1
nm = F.clone(mats[-1]); nm.props[0] = F.scalar('L', nid); nm.props[1] = F.string(NEWSLOT.encode() + b'\x00\x01Material'); obj.kids.insert(obj.kids.index(mats[-1]) + 1, nm)
last = max(i for i, c in enumerate(con.kids) if F.value(c.props[2]) == mid and F.value(c.props[1]) in {F.value(m.props[0]) for m in mats}); nc = F.clone(con.kids[last]); nc.props[1] = F.scalar('L', nid); con.kids.insert(last + 1, nc)
want = dict(kinds, GlobalSettings=1); want['Material'] += 1; defs = [n for n in new['top'] if n.name == 'Definitions'][0]
for k in defs.kids:
    if k.name == 'Count': k.props[0] = F.scalar(chr(k.props[0][0]), sum(want.values()))
    if k.name == 'ObjectType':
        for c in k.kids:
            if c.name == 'Count': c.props[0] = F.scalar(chr(c.props[0][0]), want[F.value(k.props[0]).decode()])
# ------------------------------------------------------------------ UV0 / tangents / slot of the 115 faces
U0L = [u for u in g.find('LayerElementUV') if F.value(u.one('Name').props[0]) == b'UVMap'][0]; T0L = [t for t in g.find('LayerElementTangent') if F.value(t.one('Name').props[0]) == b'UVMap'][0]; B0L = [b for b in g.find('LayerElementBinormal') if F.value(b.one('Name').props[0]) == b'UVMap'][0]
assert [F.value(u.one('Name').props[0]).decode() for u in g.find('LayerElementUV')] == PRT['uvLayers']
UVT = arr(U0L.one('UV')).reshape(-1, 2); UVI = arr(U0L.one('UVIndex')).astype(np.int64); TAN = arr(T0L.one('Tangents')).reshape(-1, 3).copy(); BIN = arr(B0L.one('Binormals')).reshape(-1, 3).copy()
P_ = px(Q); newuv = np.stack([P_[..., 0] / N, 1.0 - P_[..., 1] / N], -1).reshape(-1, 2); corners = np.array([3 * f + j for f in FS for j in range(3)])
UVT2 = np.concatenate([UVT, newuv]); UVI2 = UVI.copy(); UVI2[corners] = len(UVT) + np.arange(len(corners)); RAW = VR[CI].reshape(-1, 3, 3)
for i, f in enumerate(FS):
    Pr = RAW[f]; U = newuv[3 * i: 3 * i + 3]; e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = U[1] - U[0], U[2] - U[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]; assert abs(r_) > 1e-11, (f, r_)
    Tt = (e1 * d2[1] - e2 * d1[1]) / r_; Bt = (e2 * d1[0] - e1 * d2[0]) / r_
    for j in range(3):
        c = 3 * f + j; n = NRM[c] / np.linalg.norm(NRM[c]); t = Tt - n * (Tt @ n); t /= np.linalg.norm(t); sgn = 1.0 if np.cross(n, t) @ Bt >= 0 else -1.0; TAN[c] = t; BIN[c] = np.cross(n, t) * sgn
SI = len(slots); MAT2 = MAT.copy(); MAT2[FS] = SI
put(U0L.one('UV'), 'd', UVT2); put(U0L.one('UVIndex'), 'i', UVI2.astype(np.int32)); put(T0L.one('Tangents'), 'd', TAN); put(B0L.one('Binormals'), 'd', BIN); put(MATL.one('Materials'), 'i', MAT2)
data = F.write_bytes(new); dst = os.path.join(OUT, 'fbx', PID + '.fbx'); open(dst, 'wb').write(data)
# ------------------------------------------------------------------ re-read: array / corner whitelist against the batch geometry
src_g = [n for n in [n for n in DOC['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry' and F.value(n.props[1]).split(b'\x00')[0] == PID.encode()][0]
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
changed = {k for k, v in diff.items() if v['changed']}; assert changed == WL, changed ^ WL
other = np.setdiff1d(np.arange(NF * 3), corners); ofaces = np.setdiff1d(np.arange(NF), FS); u0, u1 = A0['LayerElementUV[UVMap].UV'].reshape(-1, 2), A1['LayerElementUV[UVMap].UV'].reshape(-1, 2); i0, i1 = A0['LayerElementUV[UVMap].UVIndex'], A1['LayerElementUV[UVMap].UVIndex']
uvs = u1[i1].reshape(-1, 3, 2)[FS]; ua, ub = uvs[:, 1] - uvs[:, 0], uvs[:, 2] - uvs[:, 0]; uva = np.abs(ua[:, 0] * ub[:, 1] - ua[:, 1] * ub[:, 0]) / 2
corner = {'uvTablePrefixIdentical': bool(np.array_equal(u1[:len(u0)], u0)), 'unselectedUvIndexIdentical': bool(np.array_equal(i0[other], i1[other])), 'unselectedUvValuesIdentical': bool(np.array_equal(u0[i0[other]], u1[i1[other]])),
          'unselectedTangentsIdentical': bool(np.array_equal(A0['LayerElementTangent[UVMap].Tangents'].reshape(-1, 3)[other], A1['LayerElementTangent[UVMap].Tangents'].reshape(-1, 3)[other])),
          'unselectedBinormalsIdentical': bool(np.array_equal(A0['LayerElementBinormal[UVMap].Binormals'].reshape(-1, 3)[other], A1['LayerElementBinormal[UVMap].Binormals'].reshape(-1, 3)[other])),
          'unselectedFaceSlotsIdentical': bool(np.array_equal(A0['LayerElementMaterial[].Materials'][ofaces], A1['LayerElementMaterial[].Materials'][ofaces])), 'unselectedFaces': int(len(ofaces)), 'selectedFacesOnNewSlot': bool(np.all(A1['LayerElementMaterial[].Materials'][FS] == SI)),
          'selectedUvInsideUnitSquare': bool(uvs.min() >= 0 and uvs.max() <= 1), 'minSelectedUvTriangleArea': float(uva.min()), 'selectedCorners': int(len(corners))}
assert all(v for v in corner.values() if isinstance(v, bool)) and corner['minSelectedUvTriangleArea'] > 1e-9 and corner['unselectedFaces'] == 1107, corner
m0 = k1_fbx.batch_models(BATCH, {PID})[PID]; m1 = k1_fbx.batch_models(dst, {PID})[PID]
same = {'V': bool(np.array_equal(m0['V'], m1['V'])), 'corners': bool(np.array_equal(m0['corners'], m1['corners'])), 'N': bool(np.array_equal(m0['N'], m1['N'])), 'UV1': bool(np.array_equal(m0['UV']['SourceProjection'], m1['UV']['SourceProjection'])),
        'slots': m1['slots'] == slots + [NEWSLOT], 'lcl': m0['lcl'] == m1['lcl'], 'triangles': int((m1['sizes'] - 2).sum()) == NF == 1222}
assert all(same.values()), same
bigset = set(big); main_stretch = float(np.median([math.sqrt(uva[i] * N * N / (AR[f] * DENS * DENS)) for i, f in enumerate(FS) if f in bigset]))
REP = {'schema': 'h6-build/1', 'design': DESIGN, 'designValues': D, 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'batch': {'path': rel(BATCH), 'sha256': sha(BATCH)},
       'fbx': {'file': 'fbx/%s.fbx' % PID, 'sha256': shab(data), 'triangles': NF, 'vertices': len(VR), 'slots': m1['slots'], 'newSlot': {'index': SI, 'name': NEWSLOT, 'materialId': nid, 'faces': len(FS)}, 'standaloneObjects': dict(kinds, Material=3)},
       'faceSet': {'polygons': FS, 'areaM2': round(float(AR[FS].sum() / 1e4), 4), 'boundsShipCm': [lo.round(3).tolist(), hi.round(3).tolist()], 'connectedComponents': 1, 'edgesSharedWithOtherFaces': 0, 'flatPlate': {'faces': len(big), 'areaShare': round(float(AR[big].sum() / AR[FS].sum()), 4), 'normalShip': nP.round(4).tolist()},
                   'chamferFaces': len(FS) - len(big), 'outlineEdges': len(BND)},
       'uv0': {'mapping': 'planar on the plate plane (u = ship y in the plane, v = up the slope), chamfer depth sheared in', 'pxPerCm': round(DENS, 4), 'plateSizeCm': (qhi - qlo).round(1).tolist(), 'marginPx': MARGIN, 'usedColsPx': [round(float(P_[..., 0].min()), 1), round(float(P_[..., 0].max()), 1)],
               'usedRowsPx': [round(float(P_[..., 1].min()), 1), round(float(P_[..., 1].max()), 1)], 'flatPlateLinearScale': round(main_stretch, 4), 'outsideOutlineFilledWith': 'frame values'},
       'zones': dict(zone, what=D['what'], frameWidthCm=D['frameCm'], topEdgeWidthCm=D['topCm'], topOutlineEdges=ntop, frameWidthPx=round(D['frameCm'] * DENS, 1), cornerRadiusCm=D['cornerRadiusCm'], roughness={'field': D['field']['rough'], 'frame': D['frame']['rough']}, metallic=0.0),
       'textures': {'bc': {'file': 'textures/T_K01Hood588_BC.png', 'sha256': sha(pb), 'size': [N, N], 'settings': 'sRGB / Default BC1'}, 'orm': {'file': 'textures/T_K01Hood588_ORM.png', 'sha256': sha(po), 'size': [N, N], 'settings': 'linear / Masks, R AO G roughness B metallic'}, 'normal': None},
       'arrays': diff, 'changedArrays': sorted(changed), 'cornerChecks': corner, 'unchangedChecks': same}
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump({'parts': {PID: {'fbx': 'fbx/%s.fbx' % PID, 'slotMaterials': dict({s: 'SRC' for s in slots}, **{NEWSLOT: 'K01Hood588'})}}, 'materials': {'K01Hood588': {'bc': 'textures/T_K01Hood588_BC.png', 'orm': 'textures/T_K01Hood588_ORM.png'}}}, open(os.path.join(OUT, 'data', 'candidate.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('H6_BUILD', REP['fbx']['sha256'][:12], m1['slots'], 'faces', len(FS), 'plate', REP['faceSet']['flatPlate'], 'size cm', REP['uv0']['plateSizeCm'], 'px/cm', REP['uv0']['pxPerCm'], 'zones', REP['zones'], 'tex', REP['textures']['bc']['sha256'][:12], REP['textures']['orm']['sha256'][:12], 'field', D['field']['bc'])
