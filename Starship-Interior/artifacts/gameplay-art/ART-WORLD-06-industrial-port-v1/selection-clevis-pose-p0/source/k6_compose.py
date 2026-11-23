# Clevis pose selection (Claude): design composites on the REAL IndustrialSample739 720p frames (rack installed).
# Per 3 x 3 subsample: before surface = installed rack (incl. its clevis + pad), after surface = installed rack without clevis / pad + the variant.
#   unchanged surface                       -> real pixel
#   changed, both surfaces modelled          -> real + (M_after - M_before)          (keeps the client's own noise / AA / residual)
#   changed, after = background (hall wall)  -> stock frame pixel (IndustrialSample739 entry-stock / counter-stock, same client, no rack)
#   changed, before = background             -> M_after
# M = per-view fitted camera-fixed appearance of k2_fit.py (SH2 of the smooth normal + x term, linear RGB) of the zone (installed atlas patches /
# MI_mat_0003). The HUD rectangles keep the real pixels. Sub-pixel camera offsets from k2_fit.py.
# Usage: python k6_compose.py <installed rack_render.npz> <fit dir> <variant npz dir> <out dir> <variant,variant,...>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k1_common as K
RN, FD, VD, OUT, NAMES = sys.argv[1:6]; os.makedirs(OUT, exist_ok=True)
FIT = json.load(open(os.path.join(FD, 'fit.json'))); FR = json.load(open(os.path.join(FD, 'fit-report.json')))
z = np.load(RN); IT, IZ, IP, IN = z['T'], z['zone'], z['part'], z['Nc']; keep = ~np.isin(IP, ['clevis', 'pad']); nI = len(IT); PARTS = np.array(sorted(set(IP.tolist())))
def model(view, T, ZN, NC, tri, BS, BT, hit, depth, cam, off):
    N = K.shade_normals(NC, tri, BS, BT, hit); P = K.points(np.where(hit, depth, 1.0), cam, K.VIEWS[view]['eye'], off=off); Fs = K.feats(N, P)
    M = np.zeros(hit.shape + (3,)); Zs = np.full(hit.shape, -1); Zs[hit] = ZN[tri[hit]]
    for zi, zn in enumerate(K.ZONES):
        m = hit & (Zs == zi)
        if not m.any(): continue
        pred = Fs[m] @ np.array(FIT[view][zn])
        if zn == 'metal':                                  # metal: fitted luminance x the mean real chroma of the installed metal (no extrapolated tint)
            ch = np.array(FR['metalChroma'][view]); lum = np.clip(pred @ np.array([0.2126, 0.7152, 0.0722]), 0, 1); pred = lum[:, None] * ch[None]
        M[m] = np.clip(pred, 0, 1)
    return M
REP = {}
for vname in NAMES.split(','):
    v = np.load(os.path.join(VD, vname + '.npz')); AT = np.concatenate([IT[keep], v['T']]); AZ = np.concatenate([IZ[keep], v['zone']]); AN = np.concatenate([IN[keep], v['Nc']])
    AID = np.concatenate([np.flatnonzero(keep), nI + np.arange(len(v['T']))]); APART = np.concatenate([IP[keep], v['part']])
    REP[vname] = {}
    for view, vw in K.VIEWS.items():
        off = tuple(FR['views'][view]['offsetUsedPx'])
        real = np.asarray(Image.open(os.path.join(K.CAP720, vw['file'])).convert('RGB')); stock = np.asarray(Image.open(os.path.join(K.CAP720, vw['stock'])).convert('RGB'))
        RL, SL = K.lin(real), K.lin(stock)
        d0, o0, t0, s0, b0, cam = K.raster([IT], vw['eye'], vw['target'], off=off); h0 = o0 == 0
        d1, o1, t1, s1, b1, _ = K.raster([AT], vw['eye'], vw['target'], off=off); h1 = o1 == 0
        id0 = np.where(h0, t0, -1); id1 = np.where(h1, AID[np.maximum(t1, 0)], -1); changed = id0 != id1
        M0 = model(view, IT, IZ, IN, t0, s0, b0, h0, d0, cam, off); M1 = model(view, AT, AZ, AN, t1, s1, b1, h1, d1, cam, off)
        R = K.up(RL); S = K.up(SL); out = R.copy()
        # local residual of every kept installed part (real - model on its unchanged, fully covered pixels; 21 px box mean), used where a kept
        # surface is revealed by the removed clevis / pad so the old clevis does not leave a ghost
        rem0 = h0 & np.isin(IP[np.maximum(t0, 0)], ['clevis', 'pad']); resid = K.up(RL - K.down(M0))
        pid0 = np.full(h0.shape, -1); pid0[h0] = np.searchsorted(PARTS, IP[t0[h0]])
        est = np.zeros(h1.shape + (3,))
        for pi_ in range(len(PARTS)):
            if PARTS[pi_] in ('clevis', 'pad'): continue
            full = K.down(((pid0 == pi_) & ~changed).astype(float)) > 0.999
            rr = np.where(full[..., None], RL - K.down(M0), 0.0); cc = full.astype(float)
            ker = lambda a_: np.cumsum(np.cumsum(np.pad(a_, ((11, 10), (11, 10)) + ((0, 0),) * (a_.ndim - 2)), 0), 1)
            box_ = lambda a_: (lambda c_: c_[21:, 21:] - c_[:-21, 21:] - c_[21:, :-21] + c_[:-21, :-21])(ker(a_))
            mean = box_(rr) / np.maximum(box_(cc), 1e-6)[..., None]
            tgt = h1 & (AID[np.maximum(t1, 0)] < nI) & (np.searchsorted(PARTS, APART[np.maximum(t1, 0)]) == pi_)
            est[tgt] = K.up(mean)[tgt]
        new1 = h1 & (AID[np.maximum(t1, 0)] >= nI)                     # surfaces of the variant: absolute model everywhere (no residual seams)
        m = changed & h0 & h1 & ~rem0 & ~new1; out[m] = R[m] + M1[m] - M0[m]
        m = changed & h1 & rem0 & ~new1; out[m] = M1[m] + est[m]
        m = changed & ~h1; out[m] = S[m]
        m = new1; out[m] = M1[m]
        img = K.down(np.clip(out, 0, 1)); img[K.HUD] = RL[K.HUD]
        Image.fromarray(K.disp(img)).save(os.path.join(OUT, '%s_%s_720.png' % (vname, view)))
        newp = h1 & (AID[np.maximum(t1, 0)] >= nI); cov = K.down(newp.astype(float)); dd = np.abs(K.disp(img).astype(int) - real.astype(int)).max(2)
        byp = {}
        for p in sorted(set(v['part'].tolist())):
            pm = np.zeros(h1.shape, bool); pm[h1] = APART[t1[h1]] == p; byp[p] = round(float(K.down(pm.astype(float)).sum()), 1)
        ys, xs = np.nonzero(dd > 2)
        REP[vname][view] = dict(newSurfacePx=round(float(cov.sum()), 1), byPart=byp, changedPx=int((dd > 2).sum()), changedBbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None)
        print(vname, view, json.dumps(REP[vname][view]), flush=True)
json.dump(REP, open(os.path.join(OUT, 'compose-report.json'), 'w'), indent=1)
