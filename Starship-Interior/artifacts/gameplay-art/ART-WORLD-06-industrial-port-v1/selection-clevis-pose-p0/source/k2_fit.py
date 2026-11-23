# Clevis pose selection (Claude): (1) check the camera model against the real IndustrialSample739 720p frames (rack mask = after vs stock);
# (2) fit the per-zone camera-fixed appearance (SH2 of the smooth normal + a linear x term, linear RGB, ridge) on the real rack pixels, per view;
# (3) validate: re-render the installed rack with the fit over the real frame and report the error inside the rack.
# Usage: python k2_fit.py <rack_render.npz of the installed FBX> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k1_common as K
RN, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
z = np.load(RN); T, ZN, PART, NC = z['T'], z['zone'], z['part'], z['Nc']
parts = sorted(set(PART.tolist())); PID = np.array([parts.index(p) for p in PART])
REP = {'parts': parts, 'views': {}}; FIT = {}
for name, vw in K.VIEWS.items():
    A = np.asarray(Image.open(os.path.join(K.CAP720, vw['file'])).convert('RGB')); S0 = np.asarray(Image.open(os.path.join(K.CAP720, vw['stock'])).convert('RGB'))
    realmask = (np.abs(A.astype(int) - S0.astype(int)).max(2) > 12) & ~K.HUD
    depth, oid, tri, BS, BT, cam = K.raster([T], vw['eye'], vw['target']); hit0 = oid == 0
    m0 = K.down(hit0.astype(float)) >= 0.5; iou0 = (m0 & realmask).sum() / max(1, (m0 | realmask).sum()); best = None
    for sy in range(-3, 7):                                            # offsets in 1/3 px
        for sx in range(-3, 4):
            m = K.down(np.roll(np.roll(hit0, sy, 0), sx, 1).astype(float)) >= 0.5; iou = (m & realmask).sum() / max(1, (m | realmask).sum())
            if best is None or iou > best[0]: best = (iou, sx / 3.0, sy / 3.0)
    OFF = (best[1], best[2]); depth, oid, tri, BS, BT, cam = K.raster([T], vw['eye'], vw['target'], off=OFF); hit = oid == 0; cover = K.down(hit.astype(float))
    # per-pixel fit samples: full coverage by one zone of one part
    N = K.shade_normals(NC, tri, BS, BT, hit); P = K.points(np.where(hit, depth, 1.0), cam, vw['eye'], off=OFF)
    Zs = np.full(hit.shape, -1); Zs[hit] = ZN[tri[hit]]; Ps = np.full(hit.shape, -1); Ps[hit] = PID[tri[hit]]
    LIN = K.lin(A); FIT[name] = {}; res = {}
    Fsub = K.feats(N, P)
    for zi, zn in enumerate(K.ZONES):
        sel = hit & (Zs == zi); full = (K.down(sel.astype(float)) > 0.999)
        same = np.ones_like(full)
        for pi_ in range(len(parts)):
            fr = K.down((sel & (Ps == pi_)).astype(float)); same &= ~((fr > 0.001) & (fr < 0.999))
        msk = full & same & ~K.HUD
        if msk.sum() < 12: continue
        X = K.down(np.where(sel[..., None], Fsub, 0))[msk]; Y = LIN[msk]
        pmaj = np.zeros(msk.shape, int)
        for pi_ in range(len(parts)): pmaj[K.down((sel & (Ps == pi_)).astype(float)) > 0.999] = pi_
        pp = pmaj[msk]; wts = np.ones(len(X))
        for pi_ in set(pp.tolist()): wts[pp == pi_] = len(X) / (len(set(pp.tolist())) * (pp == pi_).sum())      # every part weighs the same
        lam = 1e-3 * len(X); Xw = X * wts[:, None]; XtX = X.T @ Xw + lam * np.diag([0] + [1] * (X.shape[1] - 1)); C = np.linalg.solve(XtX, Xw.T @ Y)
        pred = X @ C; e = np.abs(K.disp(pred).astype(int) - K.disp(Y).astype(int)); err = e.max(1)
        if zn == 'metal': mc = Y.mean(0); REP.setdefault('metalChroma', {})[name] = (mc / (mc @ np.array([0.2126, 0.7152, 0.0722]))).tolist()
        FIT[name][zn] = C.tolist(); res[zn] = dict(pixels=int(msk.sum()), maeDisplay=round(float(e.mean()), 2), p95MaxCh=float(np.percentile(err, 95)),
                                                    byPart={parts[q]: dict(px=int((pp == q).sum()), mae=round(float(e[pp == q].mean()), 2)) for q in sorted(set(pp.tolist()))})
    # validation render of the installed rack over the real frame
    col = np.zeros(hit.shape + (3,))
    for zi, zn in enumerate(K.ZONES):
        if zn not in FIT[name]: continue
        m = hit & (Zs == zi); col[m] = np.clip(Fsub[m] @ np.array(FIT[name][zn]), 0, 1)
    rec = K.down(np.where(hit[..., None], col, K.up(LIN))); roi = (cover > 0) & ~K.HUD
    d = np.abs(K.disp(rec).astype(int) - A.astype(int)).max(2)
    Image.fromarray(K.disp(rec)).save(os.path.join(OUT, '%s_model_installed.png' % name))
    REP['views'][name] = dict(iouCameraModel=round(float(iou0), 4), bestShift=dict(dx=round(best[1], 3), dy=round(best[2], 3), iou=round(float(best[0]), 4)), offsetUsedPx=list(OFF), realMaskPx=int(realmask.sum()), modelMaskPx=int(m0.sum()),
                              fit=res, validation=dict(roiPx=int(roi.sum()), meanMaxCh=round(float(d[roi].mean()), 2), p50=float(np.percentile(d[roi], 50)), p90=float(np.percentile(d[roi], 90)), p99=float(np.percentile(d[roi], 99))))
    print(name, json.dumps(REP['views'][name]), flush=True)
json.dump(FIT, open(os.path.join(OUT, 'fit.json'), 'w'), indent=1); json.dump(REP, open(os.path.join(OUT, 'fit-report.json'), 'w'), indent=1)
