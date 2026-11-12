# Triangle kit (numpy): intersection and distance between triangle sets. Same functions as source-p1-mechanisms-r1/m2_layout.py, as a module.
import numpy as np
def tri_of(V, F, both=False):                                                # both: a quad is tested with either diagonal
    V = np.array(V, float); T = [[V[f[0]], V[f[i]], V[f[i + 1]]] for f in F for i in range(1, len(f) - 1)]
    if both: T += [[V[f[1]], V[f[2]], V[f[3]]] for f in F if len(f) == 4] + [[V[f[1]], V[f[3]], V[f[0]]] for f in F if len(f) == 4]
    return np.array(T, float).reshape(-1, 3, 3)
def xform(M, T): M = np.array(M, float); return T @ M[:3, :3].T + M[:3, 3]
def seg_seg(p0, p1, q0, q1):
    d1 = p1 - p0; d2 = q1 - q0; r = p0 - q0; a = (d1 * d1).sum(-1); e = (d2 * d2).sum(-1); f = (d2 * r).sum(-1); c = (d1 * r).sum(-1); b = (d1 * d2).sum(-1); den = a * e - b * b
    s = np.where(den > 1e-12, np.clip((b * f - c * e) / np.where(den > 1e-12, den, 1), 0, 1), 0.0); t = np.clip((b * s + f) / np.maximum(e, 1e-12), 0, 1); s = np.clip((b * t - c) / np.maximum(a, 1e-12), 0, 1); t = np.clip((b * s + f) / np.maximum(e, 1e-12), 0, 1)
    return np.linalg.norm(p0 + d1 * s[..., None] - q0 - d2 * t[..., None], axis=-1)
def pt_tri(p, T):                                                             # distance to the plane where the foot lies inside the triangle, else infinity (edges are covered by seg_seg)
    a, b, c = T[..., 0, :], T[..., 1, :], T[..., 2, :]; n = np.cross(b - a, c - a); ln = np.linalg.norm(n, axis=-1); n = n / np.maximum(ln, 1e-12)[..., None]; d = ((p - a) * n).sum(-1); q = p - n * d[..., None]
    ins = ((np.cross(b - a, q - a) * n).sum(-1) >= 0) & ((np.cross(c - b, q - b) * n).sum(-1) >= 0) & ((np.cross(a - c, q - c) * n).sum(-1) >= 0) & (ln > 1e-9); return np.where(ins, np.abs(d), np.inf)
def seg_hits_tri(p0, p1, T):
    a, b, c = T[..., 0, :], T[..., 1, :], T[..., 2, :]; n = np.cross(b - a, c - a); d0 = ((p0 - a) * n).sum(-1); d1 = ((p1 - a) * n).sum(-1); cr = (d0 * d1 < 0); t = d0 / np.where(cr, d0 - d1, 1); q = p0 + (p1 - p0) * t[..., None]
    e = 1e-9; return cr & ((np.cross(b - a, q - a) * n).sum(-1) > e) & ((np.cross(c - b, q - b) * n).sum(-1) > e) & ((np.cross(a - c, q - c) * n).sum(-1) > e)
def pairs(A, B, near=6.0):
    """A (n,3,3), B (m,3,3): (number of intersecting triangle pairs, min distance over the pairs within `near`)"""
    if not len(A) or not len(B): return 0, near
    la, ha, lb, hb = A.min(1), A.max(1), B.min(1), B.max(1); gap = np.maximum(la[:, None] - hb[None], lb[None] - ha[:, None]).max(-1); I, J = np.nonzero(gap < near)
    if not len(I): return 0, near
    a, b = A[I], B[J]; hit = np.zeros(len(I), bool); dist = np.full(len(I), np.inf)
    for i in range(3):
        hit |= seg_hits_tri(a[:, i], a[:, (i + 1) % 3], b) | seg_hits_tri(b[:, i], b[:, (i + 1) % 3], a); dist = np.minimum(dist, np.minimum(pt_tri(a[:, i], b), pt_tri(b[:, i], a)))
        for j in range(3): dist = np.minimum(dist, seg_seg(a[:, i], a[:, (i + 1) % 3], b[:, j], b[:, (j + 1) % 3]))
    dist = np.where(hit, 0.0, dist); return int(hit.sum()), float(min(near, dist.min()))
