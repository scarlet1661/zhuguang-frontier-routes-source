# TL26 duty watch seat study (Claude): ray helpers copied unchanged from dt_check.py (duty console study) so the seat check reuses the same sight test.
import numpy as np
EYE = np.array([520.0, -206.0, 118.0])
def near(T, lo, hi, pad): return np.all(T.max(1) >= lo - pad, 1) & np.all(T.min(1) <= hi + pad, 1)
def ray_hits(O, Dr, T, tmax=1.0):
    """first-hit parameter (along Dr, origin O) per ray against triangles T (N, 3, 3); inf = no hit before tmax"""
    best = np.full(len(Dr), np.inf); v0, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    for s in range(0, len(Dr), 256):
        d = Dr[s:s + 256][:, None, :]; p = np.cross(d, e2[None]); det = np.einsum('rtk,tk->rt', p, e1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        tv = (O - v0)[None]; u = np.einsum('rtk,rtk->rt', np.broadcast_to(tv, p.shape), p) * inv; q = np.cross(np.broadcast_to(tv, p.shape), e1[None]); v = np.einsum('rk,rtk->rt', Dr[s:s + 256], q) * inv
        t = np.einsum('rtk,tk->rt', q, e2) * inv; hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-6) & (t < tmax)
        best[s:s + 256] = np.where(hit, t, np.inf).min(1)
    return best
def sight(S):
    pc = S.piece.astype(str); pt = S.part.astype(str); TA, OA = S.tris(np.ones(len(S.n), bool))
    gl = TA[(pc[OA] == 'pane_duty_starboard')]; sc = TA[(pc[OA] == 'duty_screen') & (S.zone.astype(str)[OA] == 'screen')]
    blk = TA[(pt[OA] != 'SM_TL26_Glass') & near(TA, np.array([380.0, -215.0, 0.0]), np.array([640.0, -55.0, 200.0]), 0.0)]
    out = {}
    for nm, tgt, dens, skip in (('window', gl, 2.0, None), ('screen', sc, 1.0, 'duty_screen')):
        pts = []
        for tri in tgt:
            a, b, c = tri; k = max(2, int(np.sqrt(np.linalg.norm(np.cross(b - a, c - a)) / 2.0) / dens))
            for i in range(k):
                for j in range(k - i): pts.append(a + (b - a) * (i + 1 / 3) / k + (c - a) * (j + 1 / 3) / k)
        pts = np.array(pts); D = pts - EYE
        bl = blk if skip is None else blk[pc[OA][(pt[OA] != 'SM_TL26_Glass') & near(TA, np.array([380.0, -215.0, 0.0]), np.array([640.0, -55.0, 200.0]), 0.0)] != skip]
        t = ray_hits(EYE, D, bl, tmax=0.999); out[nm] = {'rays': len(pts), 'blocked': int(np.isfinite(t).sum())}
    return out
