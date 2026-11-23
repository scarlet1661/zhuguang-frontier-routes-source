# Clevis pose selection (Claude): quick pose search with the numpy rasteriser at the two fixed observers (720p, 3 x 3 subsamples).
# Scene = installed rack without its clevis and pad + the existing clevis posed by (yaw psi from -Y towards +X, forward tilt phi about the ear-crossing axis,
# base-top centre P0). Metrics per view (pixels = subsample coverage / 9): clevis px, front-ear face px, front bore wall px, back-ear face / side px, and
# clevis outline pixels that border the light wall (not the rack). Fit constraints: inside the short cassette (cheeks, back x 11196.4, front y >= 11186.1
# below the lip fold z -16.6, >= 11183.6 above it, floor z -23.8).
# Usage: python k4_pose.py <installed rack_render.npz> <clevis_local.npz> <out json>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k1_common as K
RN, CL, OUTJ = sys.argv[1:4]
z = np.load(RN); keep = ~np.isin(z['part'], ['clevis', 'pad']); TR = z['T'][keep]
c = np.load(CL); CT, CLAB, CKIND = c['T'], c['lab'], c['kind']
FRONT = float(os.environ.get('CLEVIS_FRONT', '11183.6'))                          # front limit above the lip fold (brief: <= 18 cm off the wall = y 11182)
OFF = {'counter': (1 / 3, 1.0), 'entry': (0.0, 2 / 3)}                    # sub-pixel camera offsets fitted in k2_fit.py
def frame(psi, phi):
    ps, ph = math.radians(psi), math.radians(phi)
    a = np.array([math.sin(ps), -math.cos(ps), 0.0]); b = np.array([math.cos(ps), math.sin(ps), 0.0]); u = np.array([0, 0, 1.0])
    return a * math.cos(ph) - u * math.sin(ph), b, u * math.cos(ph) + a * math.sin(ph)
def pose(P0, psi, phi):
    a, b, u = frame(psi, phi); M = np.stack([a, b, u], 1); return CT @ M.T + np.asarray(P0)
def fits(W):
    V = W.reshape(-1, 3); x, y, zz = V[:, 0], V[:, 1], V[:, 2]
    fx = lambda q: 3.0 * (q + 24.6) / 24.6
    ok_x = (x > -392.0 + 0.7 - fx(zz) + 0.2) & (x < -348.0 - 0.7 + fx(zz) - 0.2)
    ok_y = (y < 11196.4) & (np.where(zz < -16.5, y > 11186.1, y > FRONT)) & (zz > -23.8)
    return bool(ok_x.all() and ok_y.all())
def metrics(W, view):
    vw = K.VIEWS[view]; d, oid, tri, BS, BT, cam = K.raster([TR, W], vw['eye'], vw['target'], off=OFF[view]); cl = oid == 1
    f = lambda m: float(K.down(m.astype(float)).sum())
    lab = np.full(cl.shape, -1); kind = np.full(cl.shape, -1); lab[cl] = CLAB[tri[cl]]; kind[cl] = CKIND[tri[cl]]
    cov = K.down(cl.astype(float)) >= 0.5; bg = K.down((oid == -1).astype(float)) >= 0.5
    edge = cov & ~np.roll(cov, 1, 0) | cov & ~np.roll(cov, -1, 0) | cov & ~np.roll(cov, 1, 1) | cov & ~np.roll(cov, -1, 1)
    nb_wall = (np.roll(bg, 1, 0) | np.roll(bg, -1, 0) | np.roll(bg, 1, 1) | np.roll(bg, -1, 1))
    ys, xs = np.nonzero(cov)
    return dict(px=round(f(cl), 1), frontFace=round(f(cl & (lab == 1) & (kind == 0)), 1), frontBore=round(f(cl & (lab == 1) & (kind == 2)), 1),
                backFace=round(f(cl & (lab == 2) & (kind == 0)), 1), backSide=round(f(cl & (lab == 2) & (kind == 1)), 1), backBore=round(f(cl & (lab == 2) & (kind == 2)), 1),
                outlineOnWall=int((edge & nb_wall).sum()), outline=int(edge.sum()), bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None)
REP = {}
def front_bore_z(P0, psi, phi): a, b, u = frame(psi, phi); return float((np.asarray(P0) + 3.4 * a + 7.5 * u)[2])
# installed reference
REP['installed'] = dict(P0=[-370.0, 11190.35, -18.9], psi=45, phi=0, counter=metrics(pose((-370.0, 11190.35, -18.9), 45, 0), 'counter'), entry=metrics(pose((-370.0, 11190.35, -18.9), 45, 0), 'entry'))
print('installed', json.dumps(REP['installed']), flush=True)
# option 1: raised, yaw as installed or turned
for psi in (() if len(sys.argv) > 4 and sys.argv[4] == 'tiltonly' else (45, 30, 60)):
    for zt in (-6.0, -4.0, -2.0):
        P0 = (-370.0, 11190.35, zt); W = pose(P0, psi, 0)
        key = 'raise_psi%d_z%g' % (psi, zt); REP[key] = dict(P0=list(P0), psi=psi, phi=0, fits=fits(W), counter=metrics(W, 'counter'), entry=metrics(W, 'entry'))
        print(key, json.dumps(REP[key]), flush=True)
# option 2: forward tilt on a cradle, kept in front of the dark back; front bore centre at z -9.5
PHIS = [float(q) for q in os.environ.get('CLEVIS_PHIS', '15,20,25,30').split(',')]; PSIS = [float(q) for q in os.environ.get('CLEVIS_PSIS', '-30,-15,0,15,30,45').split(',')]
for phi in PHIS:
    for psi in PSIS:
        a, b, u = frame(psi, phi); best = None
        for zb in (-9.5, -8.5, -7.5, -6.5, -5.5, -4.5):
            for yc in np.arange(11186.0, 11196.0, 0.25):
                P0 = np.array([-370.0, yc, 0.0]); P0[2] = zb - (3.4 * a + 7.5 * u)[2]; W = pose(P0, psi, phi)
                if fits(W) and (best is None or abs(yc - 11190.3) < abs(best[1] - 11190.3)): best = P0
            if best is not None: break
        if best is None: print('tilt', phi, psi, 'no fit', flush=True); continue
        W = pose(best, psi, phi); key = 'tilt_phi%g_psi%g' % (phi, psi)
        REP[key] = dict(P0=best.round(2).tolist(), psi=psi, phi=phi, counter=metrics(W, 'counter'), entry=metrics(W, 'entry'))
        print(key, json.dumps(REP[key]), flush=True)
json.dump(REP, open(OUTJ, 'w'), indent=1)
