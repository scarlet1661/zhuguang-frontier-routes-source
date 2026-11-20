# MAIN701 (Claude): raw-preserving append of the truss (72 triangles, slot 1 MI_AGP006_HazardAmber) to the WORLD-02 staging-p1
# SM_W02_Meadow_StorageYard_LOD2.fbx, written as a 砾环-private display FBX; then a read-back check. Usage: python e1_fbx.py <work dir> <truss.npz> <out.fbx>
import sys, os, json, hashlib
import numpy as np
WK, TN, OUTF = sys.argv[1:4]; sys.dont_write_bytecode = True; sys.path.insert(0, WK); import c0_common as C
K = C.K; Y = C.Yard(); g = Y.g; M = np.load(TN); TRI = M['TRI']; NEWNAME = b'SM_W11_BeltYard_StorageYard_Truss701'
def setarr(node, a):
    t = chr(node.props[0][0]); node.props[0] = K.array(t, a)
get = lambda n: np.asarray(C.ar(n))
# site m -> raw cm, reversed corner order (the x / y swap flips handedness; raw stores CCW-outward)
loc = C.LOC; raw = lambda P: np.stack([(P[..., 1] * 100 - loc[1]), (P[..., 0] * 100 - loc[0]), (P[..., 2] * 100 - loc[2])], -1)
R3 = raw(TRI)[:, [0, 2, 1]]                                                                                          # (72, 3, 3) raw corners
n0 = len(Y.VR); f0 = len(Y.TRI)
VR = get(g.one('Vertices')).reshape(-1, 3); setarr(g.one('Vertices'), np.concatenate([VR, R3.reshape(-1, 3)]).ravel())
P = get(g.one('PolygonVertexIndex')); newidx = (n0 + np.arange(len(R3) * 3)).reshape(-1, 3); pv = newidx.copy(); pv[:, 2] = -pv[:, 2] - 1
setarr(g.one('PolygonVertexIndex'), np.concatenate([P, pv.ravel()]))
E = get(g.one('Edges')); base = len(P); setarr(g.one('Edges'), np.concatenate([E, base + np.arange(len(R3) * 3)]))     # new faces share no vertex with old ones: every corner starts its own edge
cr = np.cross(R3[:, 1] - R3[:, 0], R3[:, 2] - R3[:, 0]); nrm = cr / np.linalg.norm(cr, axis=1)[:, None]
ln = g.one('LayerElementNormal'); NT = get(ln.one('Normals')).reshape(-1, 3); NI = get(ln.one('NormalsIndex'))
setarr(ln.one('Normals'), np.concatenate([NT, nrm]).ravel()); setarr(ln.one('NormalsIndex'), np.concatenate([NI, np.repeat(len(NT) + np.arange(len(nrm)), 3)]))
# UV: world scale 0.178 / m (the boom's own density), box projection on the dominant raw axis; tangents = +u, binormals = +v in raw
DEN = 0.178; uv = []; tan = []; bit = []
for t, n in zip(R3, nrm):
    k = int(np.argmax(np.abs(n))); a_, b_ = [i for i in range(3) if i != k]; ua = np.zeros(3); ua[a_] = 1; va = np.zeros(3); va[b_] = 1
    va = np.cross(n, ua); va /= np.linalg.norm(va); ua = np.cross(va, n); ua /= np.linalg.norm(ua)
    for p in t: uv.append([30.0 + DEN * (p @ ua) / 100, 3.0 + DEN * (p @ va) / 100]); tan.append(ua); bit.append(va)
uv = np.array(uv); lu = g.one('LayerElementUV'); UT = get(lu.one('UV')).reshape(-1, 2); UI = get(lu.one('UVIndex'))
setarr(lu.one('UV'), np.concatenate([UT, uv]).ravel()); setarr(lu.one('UVIndex'), np.concatenate([UI, len(UT) + np.arange(len(uv))]))
lt = g.one('LayerElementTangent'); setarr(lt.one('Tangents'), np.concatenate([get(lt.one('Tangents')), np.array(tan).ravel()]))
lb = g.one('LayerElementBinormal'); setarr(lb.one('Binormals'), np.concatenate([get(lb.one('Binormals')), np.array(bit).ravel()]))
lm = g.one('LayerElementMaterial'); setarr(lm.one('Materials'), np.concatenate([get(lm.one('Materials')), np.ones(len(R3), int)]))
ls = g.one('LayerElementSmoothing'); setarr(ls.one('Smoothing'), np.concatenate([get(ls.one('Smoothing')), np.ones(len(R3), int)]))
# rename Model / Geometry
objs = [n for n in Y.doc['top'] if n.name == 'Objects'][0]
for n in objs.kids:
    if n.name == 'Model': n.props[1] = K.string(NEWNAME + b'\x00\x01Model')
    if n.name == 'Geometry': n.props[1] = K.string(NEWNAME + b'\x00\x01Geometry')
open(OUTF, 'wb').write(K.write_bytes(Y.doc))
# ---- read back
Z = C.Yard(OUTF); O = C.Yard(); zg = Z.g; og = O.g
same = lambda a, b: np.array_equal(np.asarray(C.ar(a)), np.asarray(C.ar(b)))
chk = {'triangles': int(len(Z.TRI)), 'oldFacesIdentical': bool(np.array_equal(Z.P[:f0], O.P) and np.array_equal(Z.MAT[:f0], O.MAT)),
       'newMaxErrM': float(np.abs(Z.P[f0:][:, [0, 2, 1]] - TRI).max()), 'newSlot': sorted(set(Z.MAT[f0:].tolist()))}
zn = np.asarray(C.ar(zg.one('LayerElementNormal').one('Normals'))).reshape(-1, 3); zi = np.asarray(C.ar(zg.one('LayerElementNormal').one('NormalsIndex'))).reshape(-1, 3)
on = np.asarray(C.ar(og.one('LayerElementNormal').one('Normals'))).reshape(-1, 3); oi = np.asarray(C.ar(og.one('LayerElementNormal').one('NormalsIndex'))).reshape(-1, 3)
chk['oldNormalsIdentical'] = bool(np.array_equal(zn[zi[:f0]], on[oi]))
zu = np.asarray(C.ar(zg.one('LayerElementUV').one('UV'))).reshape(-1, 2); zui = np.asarray(C.ar(zg.one('LayerElementUV').one('UVIndex'))).reshape(-1, 3)
ou = np.asarray(C.ar(og.one('LayerElementUV').one('UV'))).reshape(-1, 2); oui = np.asarray(C.ar(og.one('LayerElementUV').one('UVIndex'))).reshape(-1, 3)
chk['oldUVIdentical'] = bool(np.array_equal(zu[zui[:f0]], ou[oui]))
cen = TRI.reshape(-1, 3).mean(0); rc = Z.VR[Z.TRI[f0:]]; rn = np.cross(rc[:, 1] - rc[:, 0], rc[:, 2] - rc[:, 0]); rn /= np.linalg.norm(rn, axis=1)[:, None]
chk['newStoredNormalEqualsRawCross'] = bool(np.allclose(zn[zi[f0:]][:, 0], rn, atol=1e-6))
mc = []
for b in range(0, len(TRI), 12):                                                                                   # outward per box (site frame)
    bx = TRI[b:b + 12]; c_ = bx.reshape(-1, 3).mean(0); mc.append(all(np.dot(np.cross(t[1] - t[0], t[2] - t[0]), t.mean(0) - c_) > 0 for t in bx))
chk['boxesOutwardSite'] = '%d/%d' % (sum(mc), len(mc)); a_ = np.linalg.norm(np.cross(TRI[:, 1] - TRI[:, 0], TRI[:, 2] - TRI[:, 0]), axis=1) / 2
chk['minTriangleAreaM2'] = round(float(a_.min()), 4); chk['newUVRange'] = [np.asarray(C.ar(zg.one('LayerElementUV').one('UV'))).reshape(-1, 2)[len(ou):].min(0).round(3).tolist(), np.asarray(C.ar(zg.one('LayerElementUV').one('UV'))).reshape(-1, 2)[len(ou):].max(0).round(3).tolist()]
chk['sha256'] = hashlib.sha256(open(OUTF, 'rb').read()).hexdigest(); chk['modelName'] = NEWNAME.decode()
json.dump(chk, open(os.path.splitext(OUTF)[0] + '_readback.json', 'w'), indent=1); print('FBX_OK', json.dumps(chk))
