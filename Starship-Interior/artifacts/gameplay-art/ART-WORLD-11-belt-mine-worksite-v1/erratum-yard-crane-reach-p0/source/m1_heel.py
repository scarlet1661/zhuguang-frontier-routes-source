# MAIN702 (Claude): error-bounded clearance of the slewing boom near its heel (outside the r = 3 m joint exemption, r <= 8 m) to the solid
# x = -32 crossbeam box (yard faces 72-83) as a function of azimuth, and the analytic hook-centre / full-support zones on W1 / E1.
# Two levels: coarse surface grid H1 on the six boom faces (kept where r >= 3) gives d_c(theta) >= d(theta) >= d_c - H1*sqrt(2);
# around every coarse witness within 2*H1*sqrt(2) of the coarse minimum, a fine grid H2 (+-6 cm, all faces) gives d_f with d >= d_f - H2*sqrt(2).
# Between sampled azimuths points move <= r * dtheta, so the continuous minimum over an interval is >= sampled min - H*sqrt(2) - RMAX*dtheta/2.
# Usage: python m1_heel.py <MAIN701 src> <out json>
import sys, os, json, math
import numpy as np
SRC, OUT = sys.argv[1:3]; sys.dont_write_bytecode = True; sys.path.insert(0, SRC); import c0_common as C
Y = C.Yard(); C0 = np.array([-32.0, -71.0]); TH0 = math.degrees(math.atan2(-111.0 + 71.0, 10.0 + 32.0)); R = 58.0
LO, HI = np.array([-32.5, -131.6, 36.25]), np.array([-31.5, -70.4, 37.45]); H1, H2 = 0.02, 0.001; RMIN, RMAX = 3.0, 8.0
tri = Y.P[468:480]; F = {}
for t in tri:
    n = np.cross(t[1] - t[0], t[2] - t[0]); n /= np.linalg.norm(n); k = tuple(np.round(np.r_[n, n @ t[0]], 5)); F.setdefault(k, []).append(t)
FACES = []
for k, ts in F.items():
    P = np.unique(np.concatenate(ts).round(9), axis=0); o = P[0]; e = sorted([p - o for p in P[1:]], key=np.linalg.norm); FACES.append((o, e[0], e[1]))
def grid(o, a, b, h, s0=0.0, s1=1.0, t0=0.0, t1=1.0):
    La, Lb = np.linalg.norm(a), np.linalg.norm(b); s = np.arange(max(0, s0), min(1, s1) + 1e-12, h / La); t = np.arange(max(0, t0), min(1, t1) + 1e-12, h / Lb)
    s = np.unique(np.r_[s, min(1, s1)]); t = np.unique(np.r_[t, min(1, t1)]); G = (o + s[:, None, None] * a + t[None, :, None] * b).reshape(-1, 3)
    r = np.hypot(G[:, 0] - C0[0], G[:, 1] - C0[1]); return G[(r >= RMIN) & (r <= RMAX)]
SC = np.concatenate([grid(*f, H1) for f in FACES]); print('coarse samples', len(SC))
def rot(P, dth):
    a = math.radians(dth); c, s_ = math.cos(a), math.sin(a); x = P[:, 0] - C0[0]; y = P[:, 1] - C0[1]; return np.stack([C0[0] + c * x - s_ * y, C0[1] + s_ * x + c * y, P[:, 2]], -1)
def dbox(P): q = np.maximum(np.maximum(LO - P, 0), P - HI); return np.linalg.norm(q, axis=1)
def fine_near(p_unrot):
    pts = []
    for o, a, b in FACES:
        La, Lb = np.linalg.norm(a), np.linalg.norm(b); s = (p_unrot - o) @ a / La ** 2; t = (p_unrot - o) @ b / Lb ** 2; w = 0.06
        pts.append(grid(o, a, b, H2, s - w / La, s + w / La, t - w / Lb, t + w / Lb))
    return np.concatenate(pts)
def d_at(th, refine=True):
    dth = th - TH0; P = rot(SC, dth); dd = dbox(P); i = int(np.argmin(dd)); dc = float(dd[i])
    if not refine: return dc, P[i], H1 * math.sqrt(2)
    cand = np.flatnonzero(dd <= dc + 2 * H1 * math.sqrt(2)); seeds = [SC[cand[0]]]
    for j in cand:
        if min(np.linalg.norm(SC[j] - s_) for s_ in seeds) > 0.05: seeds.append(SC[j])
    FP = np.concatenate([fine_near(s_) for s_ in seeds[:40]]); Q = rot(FP, dth); df = dbox(Q); k = int(np.argmin(df))
    return float(df[k]), Q[k], H2 * math.sqrt(2)
def wit(th):
    d, p, b = d_at(th); return {'deg': round(float(th), 4), 'dM': round(d, 6), 'boomPoint': p.round(5).tolist(), 'beamPoint': np.clip(p, LO, HI).round(5).tolist(), 'radialM': round(float(np.hypot(p[0] - C0[0], p[1] - C0[1])), 4), 'surfaceBoundM': round(b, 5)}
out = {'method': {'coarseGridM': H1, 'fineGridM': H2, 'radialWindowM': [RMIN, RMAX], 'beamBox': [LO.tolist(), HI.tolist()], 'installedAzimuthDeg': TH0, 'radiusM': R,
                  'bounds': 'd >= sampled - H*sqrt(2) (surface); continuous azimuth adds RMAX*dtheta/2'}}
# 1) where the heel comes near the beam (coarse, whole circle)
co = np.array([[th, d_at(th, False)[0]] for th in np.arange(-180, 180, 0.25)]); out['coarseBelow0p6m'] = [float(co[co[:, 1] < 0.6, 0].min()), float(co[co[:, 1] < 0.6, 0].max())]
# 2) E1 side, -100 .. -96 every 0.005 deg (fine)
DT = 0.005; rows = np.array([[th, d_at(th)[0]] for th in np.arange(-100.0, -95.999, DT)])
def crossing(rows, level):
    th, d = rows[:, 0], rows[:, 1]; idx = np.where((d[:-1] - level) * (d[1:] - level) <= 0)[0]
    return [round(float(th[i] + (level - d[i]) * (th[i + 1] - th[i]) / (d[i + 1] - d[i] + 1e-15)), 4) for i in idx if d[i + 1] != d[i]]
bE = H2 * math.sqrt(2) + RMAX * math.radians(DT) / 2
out['E1side'] = {'stepDeg': DT, 'boundM': round(bE, 5), 'cross_5cm_deg': crossing(rows, 0.05), 'cross_0_deg': crossing(rows, 0.0), 'cross_5cm_plus_bound_deg': crossing(rows, 0.05 + bE),
                 'witness_minus98': wit(-98.0), 'witness_minus98p5': wit(-98.5), 'witness_minus99': wit(-99.0), 'witness_minus100': wit(-100.0), 'minInScan': wit(float(rows[np.argmin(rows[:, 1]), 0]))}
# 3) W1 move -150 .. -115.7 (both ends), every 0.01 deg coarse, fine where coarse is within 6 cm of the coarse minimum
DT2 = 0.01; ths = np.arange(-150.0, -115.7 + 1e-9, DT2); ths[-1] = -115.7; dc = np.array([d_at(t, False)[0] for t in ths]); sel = ths[dc <= dc.min() + 0.06]
fin = [(t, d_at(t)[0]) for t in sel]; tm, dm = min(fin, key=lambda z: z[1]); bW = H2 * math.sqrt(2) + RMAX * math.radians(DT2) / 2
out['W1moveHeel'] = {'rangeDeg': [-150.0, -115.7], 'stepDeg': DT2, 'refinedAngles': int(len(sel)), 'min': wit(tm), 'boundM': round(bW, 5), 'certainLowerM': round(dm - bW, 5),
                     'endPick': wit(-150.0), 'endPlace': wit(-115.7), 'coarseMinM': round(float(dc.min()), 5)}
# 4) parked pose -> pick, counter-clockwise -43.60 -> 180 -> -150 (coarse 0.05 deg, bound H1*sqrt2 + RMAX*dth/2) and the clockwise alternative
def path_min(a, b, step):
    ths_ = np.arange(a, b + 1e-9, step); dd = np.array([d_at(t, False)[0] for t in ths_]); i = int(np.argmin(dd)); return float(dd[i]), float(ths_[i])
m1_ = path_min(TH0, 180.0, 0.05); m2_ = path_min(-180.0, -150.0, 0.05); mm = min(m1_, m2_); bP = H1 * math.sqrt(2) + RMAX * math.radians(0.05) / 2
mc = path_min(-150.0, TH0, 0.05)
out['parkedToPickHeel'] = {'ccwMinM': round(mm[0], 4), 'ccwAtDeg': round(mm[1], 2), 'ccwCertainLowerM': round(mm[0] - bP, 4), 'cwMinM': round(mc[0], 4), 'cwAtDeg': round(mc[1], 2), 'boundM': round(bP, 4)}
# 5) analytic zones on the hook circle
def arcs_in_rect(lo, hi):
    th = np.radians(np.arange(-180, 180, 0.0005)); x = C0[0] + R * np.cos(th); y = C0[1] + R * np.sin(th); m = (x >= lo[0]) & (x <= hi[0]) & (y >= lo[1]) & (y <= hi[1])
    e = np.flatnonzero(np.diff(m.astype(int))); return [[round(math.degrees(th[e[i] + 1]), 3), round(math.degrees(th[e[i + 1]]), 3)] for i in range(0, len(e) - 1, 2)]
boxes = {'W1': ([-64.5, -130.6], [-51.5, -119.4]), 'E1': ([-48.5, -130.6], [-35.5, -119.4])}
out['zones'] = {k: {'hookCentre': arcs_in_rect(lo, hi), 'fullSupport2mSiteAxes': arcs_in_rect([lo[0] + 1, lo[1] + 1], [hi[0] - 1, hi[1] - 1])} for k, (lo, hi) in boxes.items()}
json.dump(out, open(OUT, 'w'), indent=1); print('HEEL_OK', json.dumps(out)[:2500])
