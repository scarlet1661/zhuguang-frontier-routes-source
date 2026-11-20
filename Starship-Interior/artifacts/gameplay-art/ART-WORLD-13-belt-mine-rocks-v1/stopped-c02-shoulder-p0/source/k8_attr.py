# ART-WORLD-13 greybox-c00-cluster-p0 (Claude): per-corner attributes of a cut mesh. Kept faces get normals and UVs interpolated inside their
# parent source triangle (coplanar, containing the face centroid), so unsplit source triangles keep their authored values; cut faces get the flat
# plane normal and a planar UV continuing the source density. Returns site-frame data for the views and raw-frame data for the FBX.
import json
import numpy as np
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Tools\Outer561')
import review as _R
def unpack(p):
    """vertices, triangle indices, per-corner normals and UVs; normals ByPolygonVertex (direct / indexed) or ByVertice (RockC)"""
    d = _R.k.read(p); o = next(x for x in d['top'] if x.name == 'Objects'); g = o.one('Geometry')
    v = _R.arr(g, 'Vertices').reshape(-1, 3); ix = _R.arr(g, 'PolygonVertexIndex'); assert len(ix) % 3 == 0 and np.all(ix[2::3] < 0)
    ix = np.where(ix < 0, -ix - 1, ix).reshape(-1, 3)
    n = g.one('LayerElementNormal'); norm = _R.arr(n, 'Normals').reshape(-1, 3); mp = _R.k.value(n.one('MappingInformationType').props[0])
    if n.find('NormalsIndex'): norm = norm[_R.arr(n, 'NormalsIndex')]
    norm = norm[ix.reshape(-1)] if mp in (b'ByVertice', b'ByVertex') else norm
    uv = g.find('LayerElementUV')[0]; u = _R.arr(uv, 'UV').reshape(-1, 2)[_R.arr(uv, 'UVIndex')].reshape(-1, 3, 2)
    return dict(vertices=v, indices=ix, tris=v[ix], normals=norm.reshape(-1, 3, 3), uv=u, mapping=mp)
def bary(p, tri):
    v0, v1, v2 = tri[1] - tri[0], tri[2] - tri[0], p - tri[0]; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; dn = d00 * d11 - d01 * d01
    b = (d11 * d20 - d01 * d21) / dn; c = (d00 * d21 - d01 * d20) / dn; return np.array([1 - b - c, b, c])
def after_attrs(npz, row, src_path, want_raw=False):
    z = np.load(npz); V, F, L, PN = z['V'], z['F'], z['LAB'].astype(np.int16), z['PN']
    m = unpack(src_path); AX = np.array([row[k + 'AxisUe'] for k in 'xyz']); LC = np.array(row['locationUeCm']); SCL = row['scale']
    W0 = (LC + m['vertices'][:, [1, 0, 2]] * SCL @ AX) / 100.0; T0 = m['indices']
    N0 = m['normals'][..., [1, 0, 2]] @ AX; N0 /= np.linalg.norm(N0, axis=-1)[..., None]; U0 = m['uv']
    n0 = np.cross(W0[T0[:, 1]] - W0[T0[:, 0]], W0[T0[:, 2]] - W0[T0[:, 0]]); n0 /= np.linalg.norm(n0, axis=1)[:, None]
    NC = np.zeros((len(F), 3, 3)); UV = np.zeros((len(F), 3, 2)); parent = np.full(len(F), -1)
    # source UV density (UV per metre) for planar UVs on cut faces
    e = W0[T0[:, 1]] - W0[T0[:, 0]]; eu = U0[:, 1] - U0[:, 0]; dens = float(np.median(np.linalg.norm(eu, axis=1) / np.maximum(np.linalg.norm(e, axis=1), 1e-9)))
    for k, f in enumerate(F):
        P = V[f]
        if L[k] > 0:
            n = PN[L[k] - 1]; q = np.cross(n, [0, 0, 1.0] if abs(n[2]) < .9 else [1.0, 0, 0]); q /= np.linalg.norm(q); w = np.cross(n, q)
            NC[k] = n; UV[k] = np.stack([P @ q, P @ w], 1) * dens; UV[k] -= np.floor(UV[k].min(0)); continue
        cen = P.mean(0); dist = np.abs(((cen - W0[T0[:, 0]]) * n0).sum(1)); best = None
        for i in np.argsort(dist)[:16]:
            if dist[i] > 0.02: break
            wv = bary(cen, W0[T0[i]])
            if wv.min() > -1e-4: best = i; break
        if best is None: best = int(np.argsort(dist)[0])
        parent[k] = best
        for j in range(3):
            wv = np.clip(bary(P[j], W0[T0[best]]), 0, 1); wv /= wv.sum(); nn = (N0[best] * wv[:, None]).sum(0); NC[k, j] = nn / np.linalg.norm(nn); UV[k, j] = (U0[best] * wv[:, None]).sum(0)
    if want_raw: return V, F, NC, UV, L, parent, W0, T0, dens
    return V, F, NC, UV, L
