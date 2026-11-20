# MAIN708 FBX (Claude): split the installed MAIN701 private mesh SM_W11_BeltYard_StorageYard_Truss701 (972 faces) into
#   Fixed708  = every face that does not slew (LOD2 yard incl. the mast column and the x -32 beam), same row frame as reuse02;
#   Slew708   = turret 444-467, boom 468-479, rope 480-491, hook 492-503, MAIN701 closing member 912-923 and diagonals 924-971 (all copied
#               bit-for-bit in their own frame) + the new heel bracket and the new lower chord pin -> L1 (replaces 900-911), with its pivot ON
#               the slew axis at the turret seat: site (-32, -71, 37.15) = UE (-3200, -7100, 3715) cm.  raw' = raw - pivotRaw.
# Raw-preserving: kept faces keep their positions / normals / UVs / tangents / materials / smoothing; new faces get flat normals = raw cross,
# MAIN701-style box UVs (0.178 / m). Read back both and check them against the source. Usage: python b1_fbx.py <MAIN701 src> <MAIN701 fbx> <heel.npz> <out dir>
import sys, os, json, hashlib, copy
import numpy as np
SRC, FBX701, HN, OUT = sys.argv[1:5]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); sys.dont_write_bytecode = True; sys.path.insert(0, SRC); import c0_common as C
K = C.K; LOC = C.LOC; get = lambda n: np.asarray(C.ar(n))
def setarr(node, a): t = chr(node.props[0][0]); node.props[0] = K.array(t, np.asarray(a).ravel())
H = np.load(HN); NEW, NG, NS = H['NEW'], H['NG'].astype(str), H['NS'].astype(int)
ROT_KEEP = list(range(444, 504)) + list(range(912, 972)); DROP = list(range(900, 912))
FIXED = [i for i in range(972) if i not in ROT_KEEP and i not in DROP]
PIVOT_SITE = np.array([-32.0, -71.0, 37.15]); PIVOT_UE = PIVOT_SITE * 100.0; PRAW = (PIVOT_UE - LOC)[[1, 0, 2]]
raw_of = lambda Ps: np.stack([(Ps[..., 1] * 100 - LOC[1]), (Ps[..., 0] * 100 - LOC[0]), (Ps[..., 2] * 100 - LOC[2])], -1)
def build(faces, new_tris=None, new_slot=None, shift=np.zeros(3), name=b'X'):
    Y = C.Yard(FBX701); g = Y.g; d = Y.doc
    VR = get(g.one('Vertices')).reshape(-1, 3); PVI = get(g.one('PolygonVertexIndex')).copy(); cor = PVI.copy(); cor[2::3] = -cor[2::3] - 1; cor = cor.reshape(-1, 3)
    ln = g.one('LayerElementNormal'); NT = get(ln.one('Normals')).reshape(-1, 3); NI = get(ln.one('NormalsIndex')).reshape(-1, 3)
    lu = g.one('LayerElementUV'); UT = get(lu.one('UV')).reshape(-1, 2); UI = get(lu.one('UVIndex')).reshape(-1, 3)
    TG = get(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3, 3); BN = get(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3, 3)
    MT = get(g.one('LayerElementMaterial').one('Materials')); SM = get(g.one('LayerElementSmoothing').one('Smoothing'))
    f = np.array(faces); used = np.unique(cor[f]); remap = -np.ones(len(VR), int); remap[used] = np.arange(len(used))
    V = VR[used] - shift; F = remap[cor[f]]; N_ = NT[NI[f]]; U_ = UT[UI[f]]; T_ = TG[f]; B_ = BN[f]; M_ = MT[f]; S_ = SM[f]
    if new_tris is not None:
        R3 = raw_of(new_tris)[:, [0, 2, 1]] - shift; nv = len(V); V = np.concatenate([V, R3.reshape(-1, 3)]); F = np.concatenate([F, (nv + np.arange(len(R3) * 3)).reshape(-1, 3)])
        cr = np.cross(R3[:, 1] - R3[:, 0], R3[:, 2] - R3[:, 0]); nrm = cr / np.linalg.norm(cr, axis=1)[:, None]; N_ = np.concatenate([N_, np.repeat(nrm[:, None], 3, 1)])
        DEN = 0.178; uv = []; tan = []; bit = []
        for t, n, s in zip(R3 + shift, nrm, new_slot):
            k = int(np.argmax(np.abs(n))); a_ = [i for i in range(3) if i != k][0]; ua = np.zeros(3); ua[a_] = 1; va = np.cross(n, ua); va /= np.linalg.norm(va); ua = np.cross(va, n); ua /= np.linalg.norm(ua)
            off = (30.0, 3.0) if s == 1 else (20.0, 3.0)
            uv.append([[off[0] + DEN * (p @ ua) / 100, off[1] + DEN * (p @ va) / 100] for p in t]); tan.append([ua] * 3); bit.append([va] * 3)
        U_ = np.concatenate([U_, np.array(uv)]); T_ = np.concatenate([T_, np.array(tan)]); B_ = np.concatenate([B_, np.array(bit)]); M_ = np.concatenate([M_, new_slot]); S_ = np.concatenate([S_, np.ones(len(R3), int)])
    pv = F.copy(); pv[:, 2] = -pv[:, 2] - 1; first = {}
    for c in range(F.size):
        fi, j = divmod(c, 3); a, b = F[fi][j], F[fi][(j + 1) % 3]; first.setdefault((min(a, b), max(a, b)), c)
    nc = F.size
    setarr(g.one('Vertices'), V); setarr(g.one('PolygonVertexIndex'), pv.astype(np.int32)); setarr(g.one('Edges'), np.array(sorted(first.values()), np.int32))
    setarr(ln.one('Normals'), N_.reshape(-1, 3)); setarr(ln.one('NormalsIndex'), np.arange(nc, dtype=np.int32)); setarr(lu.one('UV'), U_.reshape(-1, 2)); setarr(lu.one('UVIndex'), np.arange(nc, dtype=np.int32))
    setarr(g.one('LayerElementTangent').one('Tangents'), T_.reshape(-1, 3)); setarr(g.one('LayerElementBinormal').one('Binormals'), B_.reshape(-1, 3))
    setarr(g.one('LayerElementMaterial').one('Materials'), M_.astype(np.int32)); setarr(g.one('LayerElementSmoothing').one('Smoothing'), S_.astype(np.int32))
    objs = [n for n in d['top'] if n.name == 'Objects'][0]
    for n in objs.kids:
        if n.name == 'Model': n.props[1] = K.string(name + b'\x00\x01Model')
        if n.name == 'Geometry': n.props[1] = K.string(name + b'\x00\x01Geometry')
    data = K.write_bytes(d); return data, dict(V=V, F=F, N=N_, U=U_, M=M_)
OUTS = {}
for nm, faces, nt, ns, sh in (('SM_W11_BeltYard_StorageYard_Fixed708', FIXED, None, None, np.zeros(3)), ('SM_W11_BeltYard_CraneSlew708', ROT_KEEP, NEW, NS, PRAW)):
    data, arrs = build(faces, nt, ns, sh, nm.encode()); p = os.path.join(OUT, 'fbx', nm + '.fbx'); open(p, 'wb').write(data); OUTS[nm] = (p, faces, nt, sh, arrs)
# ---- read back and verify
src = C.Yard(FBX701); sg = src.g
sN = get(sg.one('LayerElementNormal').one('Normals')).reshape(-1, 3)[get(sg.one('LayerElementNormal').one('NormalsIndex')).reshape(-1, 3)]
sU = get(sg.one('LayerElementUV').one('UV')).reshape(-1, 2)[get(sg.one('LayerElementUV').one('UVIndex')).reshape(-1, 3)]
rep = {'pivot': {'siteM': PIVOT_SITE.tolist(), 'ueCm': PIVOT_UE.tolist(), 'raw': PRAW.tolist()}, 'source': {'fbx': 'candidate-yard-boom-truss-p0/fbx/SM_W11_BeltYard_StorageYard_Truss701.fbx', 'sha256': C.sha(FBX701)}, 'meshes': {}}
for nm, (p, faces, nt, sh, arrs) in OUTS.items():
    Z = C.Yard(p); zg = Z.g; n0 = len(faces); site = Z.P.copy()
    if nm.endswith('Slew708'): site = site + PIVOT_SITE                     # Z.P assumes the reuse02 location; the slew mesh is at the pivot -> add (pivot - location) in site m
    if nm.endswith('Slew708'): site = (C.LOC + (Z.VR + 0)[:, [1, 0, 2]]) / 100.0; site = site[Z.TRI] + (PIVOT_UE - C.LOC) / 100.0
    zN = get(zg.one('LayerElementNormal').one('Normals')).reshape(-1, 3)[get(zg.one('LayerElementNormal').one('NormalsIndex')).reshape(-1, 3)]
    zU = get(zg.one('LayerElementUV').one('UV')).reshape(-1, 2)[get(zg.one('LayerElementUV').one('UVIndex')).reshape(-1, 3)]
    chk = {'triangles': int(len(Z.TRI)), 'keptFaces': n0, 'keptPositionsMaxErrM': float(np.abs(site[:n0] - src.P[faces]).max()), 'keptNormalsIdentical': bool(np.array_equal(zN[:n0], sN[faces])),
           'keptUVIdentical': bool(np.array_equal(zU[:n0], sU[faces])), 'keptMaterialsIdentical': bool(np.array_equal(Z.MAT[:n0], src.MAT[faces])), 'sha256': hashlib.sha256(open(p, 'rb').read()).hexdigest(), 'bytes': os.path.getsize(p)}
    if nt is not None:
        chk['newFaces'] = int(len(nt)); chk['newPositionsMaxErrM'] = float(np.abs(site[n0:][:, [0, 2, 1]] - nt).max())
        rc = Z.VR[Z.TRI[n0:]]; rn = np.cross(rc[:, 1] - rc[:, 0], rc[:, 2] - rc[:, 0]); rn /= np.linalg.norm(rn, axis=1)[:, None]; chk['newNormalEqualsRawCross'] = bool(np.allclose(zN[n0:][:, 0], rn, atol=1e-6))
        chk['newSlots'] = {str(s): int((Z.MAT[n0:] == s).sum()) for s in sorted(set(Z.MAT[n0:].tolist()))}
    rep['meshes'][nm] = chk
# union check: fixed + slew(kept) + dropped = the source faces
rep['partition'] = {'fixed': len(FIXED), 'slewKept': len(ROT_KEEP), 'replaced': DROP, 'sum': len(FIXED) + len(ROT_KEEP) + len(DROP)}
json.dump(rep, open(os.path.join(OUT, 'fbx-report.json'), 'w'), indent=1); print('FBX_OK', json.dumps(rep))
