# ART-WORLD-13 reshape-c00-cluster-p1 (Claude): per-corner attributes of a reshaped mesh. Faces lying inside a source triangle (coplanar,
# containing the centroid) keep the source normals / UVs interpolated in that parent; every other face (cut planes, added block faces) is flat
# with a planar UV at the source UV density. Same interface as k8_attr.after_attrs.
import numpy as np, sys
sys.dont_write_bytecode = True
import k8_attr as K8
unpack, bary = K8.unpack, K8.bary
def after_attrs(npz, row, src_path, want_raw=False):
    z = np.load(npz); V, F, L = z['V'], z['F'], z['LAB'].astype(np.int16)
    m = unpack(src_path); AX = np.array([row[k + 'AxisUe'] for k in 'xyz']); LC = np.array(row['locationUeCm']); SCL = row['scale']
    W0 = (LC + m['vertices'][:, [1, 0, 2]] * SCL @ AX) / 100.0; T0 = m['indices']
    N0 = m['normals'][..., [1, 0, 2]] @ AX; N0 /= np.linalg.norm(N0, axis=-1)[..., None]; U0 = m['uv']
    n0 = np.cross(W0[T0[:, 1]] - W0[T0[:, 0]], W0[T0[:, 2]] - W0[T0[:, 0]]); n0 /= np.linalg.norm(n0, axis=1)[:, None]
    e = W0[T0[:, 1]] - W0[T0[:, 0]]; eu = U0[:, 1] - U0[:, 0]; dens = float(np.median(np.linalg.norm(eu, axis=1) / np.maximum(np.linalg.norm(e, axis=1), 1e-9)))
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
    NC = np.zeros((len(F), 3, 3)); UV = np.zeros((len(F), 3, 2)); parent = np.full(len(F), -1)
    for k, f in enumerate(F):
        P = V[f]; best = None
        if L[k] == 0:
            cen = P.mean(0); dist = np.abs(((cen - W0[T0[:, 0]]) * n0).sum(1))
            for i in np.argsort(dist)[:16]:
                if dist[i] > 0.02: break
                if abs(n0[i] @ fn[k]) < 0.999: continue
                if bary(cen, W0[T0[i]]).min() > -1e-4: best = i; break
        if best is None:
            n = fn[k]; q = np.cross(n, [0, 0, 1.0] if abs(n[2]) < .9 else [1.0, 0, 0]); q /= np.linalg.norm(q); w = np.cross(n, q)
            NC[k] = n; UV[k] = np.stack([P @ q, P @ w], 1) * dens; UV[k] -= np.floor(UV[k].min(0)); continue
        parent[k] = best
        for j in range(3):
            wv = np.clip(bary(P[j], W0[T0[best]]), 0, 1); wv /= wv.sum(); nn = (N0[best] * wv[:, None]).sum(0); NC[k, j] = nn / np.linalg.norm(nn); UV[k, j] = (U0[best] * wv[:, None]).sum(0)
    if want_raw: return V, F, NC, UV, L, parent, W0, T0, dens
    return V, F, NC, UV, L
