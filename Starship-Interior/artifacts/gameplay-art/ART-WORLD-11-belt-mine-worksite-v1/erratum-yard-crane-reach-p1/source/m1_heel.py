# MAIN702-p1 (Claude): error-bounded clearance of the slewing boom heel (r = 3..8 m from the turret axis; the 3 m joint exemption kept) to the solid
# x = -32 crossbeam box, as a function of azimuth.  FIX over p0: samples are taken INSIDE the 12 installed boom triangles (yard faces 468-479)
# with barycentric (s, t) grids, s, t >= 0, s + t <= 1, plus the triangle edges and the exact r = 3 / r = 8 clip curve; nothing is extrapolated.
# Every reported nearest point carries its source face number. Exact point-to-box distance.
# Bounds: a parallelogram cell with sides <= H has every point within H of a sample corner; where that corner falls outside r = 3..8 the segment
# crosses the clip curve, which is sampled exactly on r = 3 / 8 every H / 8, so the surface error is <= 1.125 H (BND); between sampled azimuths a point at r <= 8 m moves <= 8 * dtheta / 2 (rad).  Crossings are bracketed by bisection on fine evaluations.
# Usage: python m1_heel.py <MAIN701 src> <out json>      (also imported by m1b_extra.py)
import sys, os, json, math
import numpy as np
C0 = np.array([-32.0, -71.0]); R = 58.0; LO, HI = np.array([-32.5, -131.6, 36.25]), np.array([-31.5, -70.4, 37.45]); RMIN, RMAX = 3.0, 8.0
H1, H2, WIN = 0.02, 0.001, 0.06; BND1, BND2 = 1.125 * H1, 1.125 * H2
def setup(src):
    global TRI, TH0
    sys.dont_write_bytecode = True; sys.path.insert(0, src); import c0_common as C
    Y = C.Yard(); TRI = Y.P[468:480].astype(float); TH0 = math.degrees(math.atan2(-40.0, 42.0))
rr = lambda P: np.hypot(P[..., 0] - C0[0], P[..., 1] - C0[1])
def clip_points(A, e1, e2, s_line, t0, t1, along_t=True):
    """exact parameters where r = RMIN or RMAX on the segment s = s_line (t in [t0, t1]) of A + s e1 + t e2"""
    out = []
    P0 = A + s_line * e1; px, py = P0[0] - C0[0], P0[1] - C0[1]; dx, dy = e2[0], e2[1]
    a = dx * dx + dy * dy; b = 2 * (px * dx + py * dy)
    for rad in (RMIN, RMAX):
        c = px * px + py * py - rad * rad; disc = b * b - 4 * a * c
        if a < 1e-12 or disc < 0: continue
        for t in ((-b - math.sqrt(disc)) / (2 * a), (-b + math.sqrt(disc)) / (2 * a)):
            if t0 - 1e-12 <= t <= t1 + 1e-12: out.append(t)
    return out
def tri_grid(k, h, s0=0.0, s1=1.0, t0=0.0, t1=1.0):
    """points (and face id) inside triangle k on an (s, t) grid of spacing h in metres, limited to the window, r in [RMIN, RMAX]"""
    A, B, Cc = TRI[k]; e1, e2 = B - A, Cc - A; L1, L2 = np.linalg.norm(e1), np.linalg.norm(e2)
    s0, t0 = max(0.0, s0), max(0.0, t0); s1, t1 = min(1.0, s1), min(1.0, t1)
    if s0 > s1 or t0 > t1 or s0 + t0 > 1: return np.zeros((0, 3))
    ss = np.unique(np.r_[np.arange(s0, s1, h / L1), s1]); pts = []
    for s in ss:
        tmax = min(t1, 1.0 - s)
        if tmax < t0: continue
        ts = list(np.arange(t0, tmax, h / L2)) + [tmax] + clip_points(A, e1, e2, s, t0, tmax)
        ts = np.array(ts); P = A + s * e1 + ts[:, None] * e2; pts.append(P)
    tt = np.unique(np.r_[np.arange(t0, t1, h / L2), t1])                                                      # lines t = const (covers the clip curve the other way)
    for t in tt:
        smax = min(s1, 1.0 - t)
        if smax < s0: continue
        sc = []; P0 = A + t * e2; px, py = P0[0] - C0[0], P0[1] - C0[1]; dx, dy = e1[0], e1[1]; a = dx * dx + dy * dy; b = 2 * (px * dx + py * dy)
        for rad in (RMIN, RMAX):
            c = px * px + py * py - rad * rad; disc = b * b - 4 * a * c
            if disc >= 0 and a > 1e-12:
                for s in ((-b - math.sqrt(disc)) / (2 * a), (-b + math.sqrt(disc)) / (2 * a)):
                    if s0 - 1e-12 <= s <= smax + 1e-12: sc.append(s)
        sc += [s0, smax]; pts.append(A + np.array(sc)[:, None] * e1 + t * e2)
    # hypotenuse s + t = 1 inside the window
    m = np.linspace(0, 1, int(math.ceil(np.linalg.norm(Cc - B) / h)) + 1); E_ = B + m[:, None] * (Cc - B); ws = (E_ - A) @ np.linalg.pinv(np.stack([e1, e2]))
    keep = (ws[:, 0] >= s0 - 1e-9) & (ws[:, 0] <= s1 + 1e-9) & (ws[:, 1] >= t0 - 1e-9) & (ws[:, 1] <= t1 + 1e-9); pts.append(E_[keep])
    pts.append(arc_points(k, h / 8, s0, s1, t0, t1))                                                          # the r = 3 / 8 clip curves themselves, step h / 8
    P = np.concatenate(pts) if pts else np.zeros((0, 3)); r = rr(P); return P[(r >= RMIN - 1e-9) & (r <= RMAX + 1e-9)]
def arc_points(k, step, s0, s1, t0, t1):
    """points of triangle k (inside the s, t window) that lie exactly on r = RMIN or r = RMAX, spaced <= step along the curve"""
    A, B, Cc = TRI[k]; e1, e2 = B - A, Cc - A; nrm = np.cross(e1, e2); Mp = np.linalg.pinv(np.stack([e1, e2])); out = []
    cs = np.array([A + s * e1 + t * e2 for s in (s0, s1) for t in (t0, t1)] + [A + s0 * e1 + (1 - s0) * e2, A + (1 - t0) * e1 + t0 * e2])
    lo, hi = cs.min(0) - step, cs.max(0) + step
    for rad in (RMIN, RMAX):
        if abs(nrm[2]) > 1e-9 * np.linalg.norm(nrm):                                                          # z follows the plane: walk the circle
            ph = np.arange(-math.pi, math.pi, 0.002 / rad); xy = C0 + rad * np.c_[np.cos(ph), np.sin(ph)]
            sel = ph[(xy[:, 0] >= lo[0]) & (xy[:, 0] <= hi[0]) & (xy[:, 1] >= lo[1]) & (xy[:, 1] <= hi[1])]
            if not len(sel): continue
            if sel.max() - sel.min() > math.pi: sel = np.where(sel < 0, sel + 2 * math.pi, sel)
            ph = np.arange(sel.min() - 0.004 / rad, sel.max() + 0.004 / rad, step / rad); xy = C0 + rad * np.c_[np.cos(ph), np.sin(ph)]
            z = A[2] - ((xy[:, 0] - A[0]) * nrm[0] + (xy[:, 1] - A[1]) * nrm[1]) / nrm[2]; P = np.c_[xy, z]
        else:                                                                                                  # vertical plane: two vertical lines
            d2 = e1[:2] if np.linalg.norm(e1[:2]) > 1e-9 else e2[:2]; f = A[:2] - C0; a = d2 @ d2; b = 2 * f @ d2; c = f @ f - rad * rad; disc = b * b - 4 * a * c
            if disc < 0: continue
            P = []
            for u in ((-b - math.sqrt(disc)) / (2 * a), (-b + math.sqrt(disc)) / (2 * a)):
                xy = A[:2] + u * d2; zz = np.arange(lo[2], hi[2] + step, step); P.append(np.c_[np.repeat(xy[None], len(zz), 0), zz])
            P = np.concatenate(P)
        st = (P - A) @ Mp; ok = (st[:, 0] >= max(0.0, s0) - 1e-12) & (st[:, 1] >= max(0.0, t0) - 1e-12) & (st[:, 0] + st[:, 1] <= 1 + 1e-12) & (st[:, 0] <= s1 + 1e-12) & (st[:, 1] <= t1 + 1e-12)
        ok &= np.linalg.norm(A + st[:, :1] * e1 + st[:, 1:] * e2 - P, axis=1) < 1e-7                         # truly on the plane (vertical case)
        out.append(P[ok])
    return np.concatenate(out) if out else np.zeros((0, 3))
def coarse_window(k):
    """(s, t) window of triangle k that can reach r <= RMAX + 0.5"""
    A, B, Cc = TRI[k]; e1, e2 = B - A, Cc - A; g = np.linspace(0, 1, 401); S_, T_ = np.meshgrid(g, g, indexing='ij'); m = S_ + T_ <= 1
    P = A + S_[..., None] * e1 + T_[..., None] * e2; ok = m & (rr(P) <= RMAX + 0.5)
    if not ok.any(): return None
    return S_[ok].min() - 0.005, S_[ok].max() + 0.005, T_[ok].min() - 0.005, T_[ok].max() + 0.005
COARSE = None
def build():
    global COARSE
    pts, ids, par = [], [], []
    for k in range(12):
        w = coarse_window(k)
        if w is None: continue
        P = tri_grid(k, H1, *w); pts.append(P); ids += [k] * len(P)
    COARSE = (np.concatenate(pts), np.array(ids))
def rot(P, dth):
    a = math.radians(dth); c, s_ = math.cos(a), math.sin(a); x = P[:, 0] - C0[0]; y = P[:, 1] - C0[1]; return np.stack([C0[0] + c * x - s_ * y, C0[1] + s_ * x + c * y, P[:, 2]], -1)
def dbox(P): q = np.maximum(np.maximum(LO - P, 0), P - HI); return np.linalg.norm(q, axis=1)
def stw(k, p):
    A, B, Cc = TRI[k]; M_ = np.stack([B - A, Cc - A]); return (p - A) @ np.linalg.pinv(M_)
def d_at(th, refine=True):
    """clearance at azimuth th: (distance, rotated boom point, beam point, source face, surface bound)"""
    P, ids = COARSE; dth = th - TH0; Q = rot(P, dth); dd = dbox(Q); i = int(np.argmin(dd)); dc = float(dd[i])
    if not refine: return dc, Q[i], np.clip(Q[i], LO, HI), 468 + int(ids[i]), BND1
    cand = np.flatnonzero(dd <= dc + 2 * H1); cand = cand[np.argsort(dd[cand], kind='stable')]; seeds = []   # nearest seeds first
    for j in cand:
        if all(np.linalg.norm(P[j] - P[s]) > 0.04 or ids[j] != ids[s] for s in seeds): seeds.append(j)
    best = (1e9, None, None)
    for j in seeds[:60]:
        k = int(ids[j]); st = stw(k, P[j]); A, B, Cc = TRI[k]; L1, L2 = np.linalg.norm(B - A), np.linalg.norm(Cc - A)
        F_ = tri_grid(k, H2, st[0] - WIN / L1, st[0] + WIN / L1, st[1] - WIN / L2, st[1] + WIN / L2)
        if not len(F_): continue
        Qf = rot(F_, dth); df = dbox(Qf); m = int(np.argmin(df))
        if df[m] < best[0]: best = (float(df[m]), Qf[m], k)
    if best[1] is None: return dc, Q[i], np.clip(Q[i], LO, HI), 468 + int(ids[i]), BND1
    return best[0], best[1], np.clip(best[1], LO, HI), 468 + best[2], BND2
def wit(th):
    d, p, q, face, b = d_at(th); return {'deg': round(float(th), 5), 'dM': round(d, 6), 'sourceFace': int(face), 'boomPoint': p.round(5).tolist(), 'beamPoint': q.round(5).tolist(),
                                          'radialM': round(float(rr(p[None])[0]), 4), 'surfaceBoundM': b, 'lowerM': round(max(0.0, d - b), 6)}
def bisect(a, b, level, tol=1e-4):
    fa = d_at(a)[0] - level; fb = d_at(b)[0] - level
    assert fa * fb <= 0, (a, b, fa, fb)
    while b - a > tol:
        m = (a + b) / 2; fm = d_at(m)[0] - level
        if fa * fm <= 0: b, fb = m, fm
        else: a, fa = m, fm
    return [round(a, 5), round(b, 5)]
def bracket(a0, b0, level, step=0.05):
    th = np.arange(a0, b0 + 1e-9, step); d = np.array([d_at(t)[0] for t in th]); idx = np.flatnonzero((d[:-1] - level) * (d[1:] - level) <= 0)
    return [bisect(th[i], th[i + 1], level) for i in idx]
if __name__ == '__main__':
    setup(sys.argv[1]); build(); OUT = sys.argv[2]; print('coarse samples', len(COARSE[0]))
    out = {'method': {'fix': 'samples inside the 12 source triangles (barycentric s, t >= 0, s + t <= 1) incl. edges and exact r = 3 / 8 clip points; source face recorded; empty windows skipped',
                      'coarseM': H1, 'fineM': H2, 'fineWindowM': WIN, 'radialWindowM': [RMIN, RMAX], 'beamBox': [LO.tolist(), HI.tolist()], 'installedAzimuthDeg': TH0,
                      'bounds': 'surface: d >= sampled - H; azimuth: points at r <= 8 m move <= 8 * dtheta / 2 between samples; crossings bracketed by bisection to 1e-4 deg'}}
    # contact end: sampled d leaves 0 (level 1e-7) and, allowing the 1 mm surface bound, the true end lies between that and where sampled d = H2
    out['westSide'] = {'contact_sampledDeg': bracket(-98.5, -97.5, 1e-7, 0.05)[0], 'contact_surfaceBoundDeg': bracket(-98.5, -97.5, BND2, 0.05)[0],
                       'contact_note': 'true contact end lies between contact_surfaceBoundDeg (sampled d = surface bound 1.125 mm) and contact_sampledDeg (sampled d > 0)',
                       'fiveCm_bracketDeg': bracket(-99.6, -99.0, 0.05, 0.05)[0],
                       'witness': {k: wit(v) for k, v in (('minus98', -98.0), ('minus98p215', -98.215), ('minus98p25', -98.25), ('minus99p364', -99.364), ('minus100', -100.0))}}
    DT = 0.01; ths = np.arange(-150.0, -115.7 + 1e-9, DT); ths[-1] = -115.7; dc = np.array([d_at(t, False)[0] for t in ths]); sel = ths[dc <= dc.min() + 0.06]
    fin = [(t, d_at(t)[0]) for t in sel]; tm, dm = min(fin, key=lambda z: z[1]); bW = BND2 + RMAX * math.radians(DT) / 2
    out['W1moveHeel'] = {'rangeDeg': [-150.0, -115.7], 'stepDeg': DT, 'min': wit(tm), 'certainLowerM': round(dm - bW, 6), 'boundM': round(bW, 5), 'endPick': wit(-150.0), 'endPlace': wit(-115.7)}
    def path_min(a, b, step):
        t_ = np.arange(a, b + 1e-9, step); d = np.array([d_at(t, False)[0] for t in t_]); i = int(np.argmin(d)); return float(t_[i])
    tpk = min((path_min(TH0, 180.0, 0.05), path_min(-180.0, -150.0, 0.05)), key=lambda t: d_at(t, False)[0])
    w = wit(tpk); out['parkedToPickHeel'] = {'ccw': w, 'ccwCertainLowerM': round(w['dM'] - BND2 - RMAX * math.radians(0.05) / 2, 5), 'parkedPose': wit(TH0), 'cwContact': 'the clockwise path crosses the contact band (westSide / eastSide)'}
    json.dump(out, open(OUT, 'w'), indent=1); print('HEEL_OK', json.dumps(out)[:1800])
