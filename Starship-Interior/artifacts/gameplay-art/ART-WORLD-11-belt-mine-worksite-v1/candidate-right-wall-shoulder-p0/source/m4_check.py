# 砾环右壁 N1-N3 model checks on the carved mesh (site m): bounds vs template (engine requires display = query bounds within 0.03 cm),
# closed 2-manifold, UE-degenerate triangles, new faces on their cutter planes, carved solid inside the old solid (removal only),
# geometry vs the selected design (ray depth of the design composite samples).
# Usage: python m4_check.py <m2_in.npz> <m3_out.npz> <design-params.json> <design samples npz> <out json>
import sys, os, json, collections
sys.dont_write_bytecode = True
import numpy as np
D = r'C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\drift'; sys.path.insert(0, D); import g1_scene as G
I = np.load(sys.argv[1]); R = np.load(sys.argv[2]); PR = json.load(open(sys.argv[3])); SMP = np.load(sys.argv[4]); OUT = sys.argv[5]
V, F, M, CF = R['V'], R['F'], R['M'], R['CF']; rep = {}
used = np.unique(F); b0 = (I['V'][np.unique(I['T'])].min(0), I['V'][np.unique(I['T'])].max(0)); b1 = (V[used].min(0), V[used].max(0))
rep['boundsDeltaCm'] = float(max(np.abs(b0[0] - b1[0]).max(), np.abs(b0[1] - b1[1]).max()) * 100)
E = collections.Counter()
for a, b, c in F:
    for u, v in ((a, b), (b, c), (c, a)): E[(min(u, v), max(u, v))] += 1
rep['edgeUse'] = {str(k): v for k, v in collections.Counter(E.values()).items()}
cr = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * 1e4      # cm^2
rep['ueDegenerate(|cross|^2<1e-8 cm^4)'] = int(((cr ** 2).sum(1) < 1e-8).sum()); rep['minAreaCm2'] = float(np.linalg.norm(cr, axis=1).min() / 2)
vol = lambda VV, FF: np.einsum('ij,ij->i', VV[FF[:, 0]], np.cross(VV[FF[:, 1]], VV[FF[:, 2]])).sum() / 6
rep['volumeM3'] = dict(template=round(float(vol(I['V'], I['T'])), 1), carved=round(float(vol(V, F)), 1)); rep['volumeM3']['removed'] = round(rep['volumeM3']['template'] - rep['volumeM3']['carved'], 1)
# new faces on cutter planes
planes = []
for c in PR['cutters']:
    for p in c['planes']:
        n = np.array(p[:3], float); L = np.linalg.norm(n); planes.append((n / L, p[3] / L))
new = np.flatnonzero(CF > 0); res = []
for k in new:
    P = V[F[k]]; res.append(min(np.abs(P @ n - d).max() for n, d in planes))
rep['newFaces'] = dict(count=int(len(new)), maxPlaneResidualMm=round(float(max(res)) * 1000, 3), material2=int((M == 2).sum()))
# carved vertices inside or on the old solid (generalized winding number against the template)
TT = I['V'][I['T']]
def wn(Q):
    out = np.zeros(len(Q))
    for s in range(0, len(Q), 200):
        a = TT[None, :, 0] - Q[s:s + 200, None]; b = TT[None, :, 1] - Q[s:s + 200, None]; c = TT[None, :, 2] - Q[s:s + 200, None]
        la, lb, lc = (np.linalg.norm(x, axis=-1) for x in (a, b, c)); num = np.einsum('...i,...i', a, np.cross(b, c)); den = la * lb * lc + np.einsum('...i,...i', a, b) * lc + np.einsum('...i,...i', b, c) * la + np.einsum('...i,...i', c, a) * lb
        out[s:s + 200] = (2 * np.arctan2(num, den)).sum(1) / (4 * np.pi)
    return out
nv = np.unique(F[new]); cen = V[F[new]].mean(1); w_v = wn(V[nv]); w_c = wn(cen)
rep['removalOnly'] = dict(newVertexWindingMin=round(float(w_v.min()), 4), newFaceCentroidWindingMin=round(float(w_c.min()), 4), note='>= 0.5 means inside or on the template solid')
# geometry vs design: design composite new samples (site points P on rays from the near eye) -> first hit on the carved mesh along the same ray
cam = G.cameras()['approach-near']; E0 = cam['eye']; Ps = SMP['P']; sel = np.random.default_rng(3).permutation(len(Ps))[:3000]; Ps = Ps[sel]
Dn = (Ps - E0) / np.linalg.norm(Ps - E0, axis=1)[:, None]; Tm = V[F]; cen_all = Tm.mean(1)
loc = np.flatnonzero((cen_all[:, 0] > 200) & (cen_all[:, 1] > -125) & (cen_all[:, 1] < -10) & (cen_all[:, 2] > -100) & (cen_all[:, 2] < 25)); TL = Tm[loc]
v0, e1, e2 = TL[:, 0], TL[:, 1] - TL[:, 0], TL[:, 2] - TL[:, 0]; best = np.full(len(Ps), np.inf)
for s in range(0, len(Ps), 100):
    Db = Dn[s:s + 100]; pv = np.cross(Db[:, None], e2[None]); det = (e1[None] * pv).sum(-1); inv = 1 / np.where(np.abs(det) < 1e-12, np.nan, det)
    tv = E0[None, None] - v0[None]; u = (tv * pv).sum(-1) * inv; qv = np.cross(np.broadcast_to(tv, pv.shape), e1[None]); v = (Db[:, None] * qv).sum(-1) * inv; t = (e2[None] * qv).sum(-1) * inv
    ok = np.nan_to_num((u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1), nan=0).astype(bool); best[s:s + 100] = np.where(ok, t, np.inf).min(1)
dz = np.abs(best - np.linalg.norm(Ps - E0, axis=1)); fin = np.isfinite(dz)
rep['vsDesign'] = dict(samples=int(len(Ps)), hit=int(fin.sum()), medianMm=round(float(np.median(dz[fin])) * 1000, 2), p99Mm=round(float(np.percentile(dz[fin], 99)) * 1000, 2), over5cm=int((dz[fin] > 0.05).sum()))
json.dump(rep, open(OUT, 'w'), indent=1); print(json.dumps(rep, indent=1))
