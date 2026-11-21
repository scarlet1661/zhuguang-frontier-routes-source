# 砾环 whole mother rock reshape (Claude): CPU "model preview" composite of a rock mesh over the real Shipping frame of an existing camera.
# The scene's foundation574/rock00 is replaced by the given triangles; pixels whose first hit moves (depth change > 2 cm) and land on the rock
# are re-shaded with a model fitted on the frame's own unchanged rock pixels (lum_lin = a * max(0, n.s) * vis + b; star from the MAIN714 fit;
# vis = ray cast against the new scene); rock that disappears against empty space takes the local background; star shadows released or added
# on unchanged rock are ratio-relit; all other pixels stay bit-identical. In views with the C-03 hull (approach-far) the hull pixels keep the
# original frame (teal mask, as l12_shipmask). Output: after frame + 720p native before|after pair with a header strip (labelled 模型预览).
# rock3 variant (whole mother rock): cameras and frames = the engineering whole-rock review cameras (r1_cams: approach-near 734 m, rear-full,
# shoulder); in approach-near the Kestrel hull and the HUD are not in the CPU scene, so those pixels keep the original frame (polygon / boxes).
# Usage: python r14_render.py <tris npz | fbx> <view> <ss> <out prefix> <crop x0 y0 x1 y1>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import r1_cams as RC; G = RC.G
SRC, VIEW, SS, OUT = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; CROP = [int(v) for v in sys.argv[5:9]]
S0 = G.scene(); names = list(S0); KR = names.index('foundation574/rock00'); S1 = dict(S0)
S1['foundation574/rock00'] = G.loadfbx(SRC) if SRC.lower().endswith('.fbx') else np.load(SRC)['T']
cam = RC.cameras()[VIEW]; SDv = np.array([0.925, -0.163, 0.342]); SDv /= np.linalg.norm(SDv)
d0, o0, t0 = G.raster(cam, [S0[k] for k in names], ss=SS); d1, o1, t1 = G.raster(cam, [S1[k] for k in names], ss=SS)
x0, y0, x1, y1 = CROP; W, H = 1280 * SS, 720 * SS; FO = 640 / np.tan(np.radians(cam['fov'] / 2)) * SS; E, Bm = cam['eye'], cam['basis']
yy, xx = np.mgrid[y0 * SS:y1 * SS, x0 * SS:x1 * SS]; yy, xx = yy.ravel(), xx.ravel(); keep = (o0[yy, xx] == KR) | (o1[yy, xx] == KR); yy, xx = yy[keep], xx[keep]
Dv = Bm[0][None] + Bm[1][None] * ((xx[:, None] + .5 - W / 2) / FO) - Bm[2][None] * ((yy[:, None] + .5 - H / 2) / FO)
m1 = o1[yy, xx] == KR; m0 = o0[yy, xx] == KR
chg = m1 & ~(m0 & (np.abs(d1[yy, xx] - d0[yy, xx]) <= 0.02)); gone = m0 & (o1[yy, xx] < 0)
P = E + Dv * np.where(np.isfinite(d1[yy, xx]), d1[yy, xx], 0)[:, None]; R1 = S1['foundation574/rock00']
def fnorm(T):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]; return n * np.sign(((E - T.mean(1)) * n).sum(1))[:, None]
nn = np.zeros((len(yy), 3)); nn[m1] = fnorm(R1[t1[yy, xx][m1]])
def tri_hit(Pp, tris, chunk=3000):
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]; out = np.zeros(len(Pp), bool)
    pv = np.cross(SDv, e2); det = (e1 * pv).sum(1); okd = np.abs(det) > 1e-12; inv = np.where(okd, 1 / np.where(okd, det, 1), 0)
    for s in range(0, len(Pp), 300):
        O_ = Pp[s:s + 300]; hit = np.zeros(len(O_), bool)
        for c in range(0, len(tris), chunk):
            sl = slice(c, c + chunk); tv = O_[:, None] - v0[None, sl]; u = (tv * pv[None, sl]).sum(-1) * inv[None, sl]
            qv = np.cross(tv, e1[None, sl]); v = (qv @ SDv) * inv[None, sl]; tt = (qv * e2[None, sl]).sum(-1) * inv[None, sl]
            hit |= ((u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 0.05) & okd[None, sl]).any(1)
        out[s:s + 300] = hit
    return out
def corridor(T, Pp):
    lo = Pp.min(0) - 5; hi = Pp.max(0) + SDv * 1500 + 5; lo2 = np.minimum(lo, hi); hi2 = np.maximum(Pp.max(0) + 5, hi)
    return T[(T.max(1) >= lo2).all(1) & (T.min(1) <= hi2).all(1)]
ALL1 = np.concatenate([S1[k] for k in names]); ALL0 = np.concatenate([S0[k] for k in names])
rng = np.random.default_rng(7); fit_idx = np.flatnonzero(~chg & m1 & m0); fit_idx = fit_idx[rng.permutation(len(fit_idx))[:50000]]; ci = np.flatnonzero(chg)
todo = np.concatenate([ci, fit_idx]); Pq = P[todo] + nn[todo] * 0.05; occ1 = corridor(ALL1, Pq)
nsq = nn[todo] @ SDv; vq = np.zeros(len(todo)); f = np.flatnonzero(nsq > 0); vq[f[~tri_hit(Pq[f], occ1)]] = 1; ns_q = np.maximum(0, nsq) * vq
img = np.asarray(Image.open(cam['image']).convert('RGB'), float) / 255; LIN = img ** 2.2; lum = LIN[yy // SS, xx // SS] @ [.2126, .7152, .0722]
nC = len(ci); A = np.stack([ns_q[nC:], np.ones(len(fit_idx))], 1); coef, *_ = np.linalg.lstsq(A, lum[fit_idx], rcond=None); r2 = 1 - ((A @ coef - lum[fit_idx]) ** 2).mean() / lum[fit_idx].var()
coef = np.maximum(coef, 0)
tint = LIN[yy // SS, xx // SS][fit_idx].mean(0); tint /= tint @ [.2126, .7152, .0722]
NEAR = np.asarray(Image.open(RC.cameras()['approach-near']['image']).convert('RGB'), float) / 255; patch = (NEAR[330:600, 120:420] ** 2.2) @ [.2126, .7152, .0722]
from numpy.lib.stride_tricks import sliding_window_view as swv
TEX = np.clip(patch / np.maximum(swv(np.pad(patch, 12, mode='reflect'), (25, 25)).mean((-1, -2)), 1e-4), 0.6, 1.5)
TS = max(1 / 3.0, float(np.median(d1[yy[ci], xx[ci]])) / FO) if len(ci) else 1 / 3.0     # one texel per sub-sample at the view's distance
def tex(Pp, n):
    ax = np.argmax(np.abs(n), 1); u = np.where(ax == 0, Pp[:, 1], Pp[:, 0]); v = np.where(ax == 2, Pp[:, 1], Pp[:, 2])
    return TEX[(np.floor(v / TS) % TEX.shape[0]).astype(int), (np.floor(u / TS) % TEX.shape[1]).astype(int)]
val = np.clip(coef[0] * ns_q[:nC] + coef[1], 0, None)[:, None] * tint[None] * tex(P[ci], nn[ci])[:, None]
FILL = None
if r2 < 0.2 and nC:
    # frame lit almost only by fill / ambient (e.g. rear-full: star behind the rock): the star fit cannot separate lit from shadowed faces.
    # Empirical lookup instead: every unchanged rock pixel of this frame goes into a 10-degree face-normal bin (lat-long); a changed pixel takes
    # the median linear luminance of its bin (>= 30 samples), else of the populated bin with the nearest centre direction.
    allu = np.flatnonzero(~chg & m1 & m0); NB = 10.0
    def nbin(n): th = np.degrees(np.arccos(np.clip(n[:, 2], -1, 1))); ph = np.degrees(np.arctan2(n[:, 1], n[:, 0])) % 360; return (th // NB).astype(int) * 36 + (ph // NB).astype(int)
    bu = nbin(nn[allu]); lu = lum[allu]; keys, inv, cnt = np.unique(bu, return_inverse=True, return_counts=True)
    med = np.array([np.median(lu[inv == i]) for i in range(len(keys))]); good = cnt >= 30
    kc = keys[good]; mc = med[good]; th_c = np.radians((kc // 36) * NB + NB / 2); ph_c = np.radians((kc % 36) * NB + NB / 2)
    cdir = np.stack([np.sin(th_c) * np.cos(ph_c), np.sin(th_c) * np.sin(ph_c), np.cos(th_c)], 1)
    bc = nbin(nn[ci]); pos = np.searchsorted(kc, bc); hit = (pos < len(kc)) & (kc[np.minimum(pos, len(kc) - 1)] == bc)
    lval = np.where(hit, mc[np.minimum(pos, len(kc) - 1)], mc[np.argmax(nn[ci] @ cdir.T, 1)])
    pred = np.where(np.isin(bu, kc), mc[np.searchsorted(kc, np.where(np.isin(bu, kc), bu, kc[0]))], np.nan); okp = np.isfinite(pred)
    FILL = dict(method='normal-bin median lookup, 10 deg bins', bins=int(good.sum()), samples=int(len(allu)), binHitFrac=float(hit.mean()),
                r2OnUnchanged=float(1 - ((pred[okp] - lu[okp]) ** 2).mean() / lu[okp].var()))
    val = np.clip(lval, 0, None)[:, None] * tint[None] * tex(P[ci], nn[ci])[:, None]
sub = np.repeat(np.repeat(LIN, SS, 0), SS, 1).copy(); sub[yy[ci], xx[ci]] = val
gi = np.flatnonzero(gone)
if len(gi):
    bgm = (o0 < 0); bg = np.median(np.repeat(np.repeat(LIN, SS, 0), SS, 1)[bgm], axis=0) if bgm.any() else np.zeros(3); sub[yy[gi], xx[gi]] = bg
rel = np.array([], int); nrel = dict(released=0, added=0)
if nC:
    bx0, by0, bx1, by1 = xx[ci].min() - 30 * SS, yy[ci].min() - 30 * SS, xx[ci].max() + 30 * SS, yy[ci].max() + 30 * SS
    oi = np.flatnonzero(~chg & m1 & m0 & (xx >= bx0) & (xx <= bx1) & (yy >= by0) & (yy <= by1)); oi = oi[(nn[oi] @ SDv) > 0]
    CAP = int(os.environ.get('RELIGHT_CAP', '80000'))       # 0 = relight every pixel (no speckle from subsampling)
    if CAP and len(oi) > CAP: oi = oi[rng.permutation(len(oi))[:CAP]]
    Po = P[oi] + nn[oi] * 0.05; vo = ~tri_hit(Po, corridor(ALL0, Po)); vn = ~tri_hit(Po, corridor(ALL1, Po)); dif = vo != vn
    nso = np.maximum(0, nn[oi] @ SDv); ratio = (coef[0] * nso * vn + coef[1]) / np.maximum(coef[0] * nso * vo + coef[1], 1e-4)
    rel = oi[dif]; sub[yy[rel], xx[rel]] *= ratio[dif][:, None]; nrel = dict(released=int((~vo & vn).sum()), added=int((vo & ~vn).sum()), sampled=int(len(oi)))
aft = sub.reshape(720, SS, 1280, SS, 3).mean((1, 3)); ch = np.zeros((H, W), bool); ch[yy[ci], xx[ci]] = True; ch[yy[gi], xx[gi]] = True
if len(rel): ch[yy[rel], xx[rel]] = True
ch = ch.reshape(720, SS, 1280, SS).any((1, 3))
disp = lambda L: (np.clip(L, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8); ORIG = np.asarray(Image.open(cam['image']).convert('RGB'))
A8 = np.where(ch[..., None], disp(aft), ORIG)
hull = 0
if VIEW == 'approach-far':
    Oi = ORIG.astype(int); teal = ((Oi[..., 1] - Oi[..., 0]) > 12) & ((Oi[..., 2] - Oi[..., 0]) > 12)
    def dil(m, k):
        for _ in range(k):
            n = m.copy(); n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]; m = n
        return m
    ship = ~dil(~dil(teal, 3), 3); hull = int((ship & ch).sum()); A8 = np.where(ship[..., None], ORIG, A8)
if VIEW == 'approach-near':
    from PIL import ImageDraw as _D
    mk = Image.new('L', (1280, 720), 0); md = _D.Draw(mk)
    md.polygon([(495, 330), (510, 280), (545, 262), (745, 262), (800, 265), (830, 290), (830, 355), (745, 385), (715, 470), (610, 485), (520, 475), (492, 440)], fill=255)
    for bx in ((18, 13, 294, 50), (955, 13, 1262, 50), (456, 613, 824, 695)): md.rectangle(bx, fill=255)
    ship = np.asarray(mk) > 0; hull = int((ship & ch).sum()); A8 = np.where(ship[..., None], ORIG, A8)
Image.fromarray(A8).save(OUT + '_after.png')
FT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); pair = Image.new('RGB', (1280 * 2 + 16, 720 + 44), (24, 24, 24)); pair.paste(Image.fromarray(ORIG), (0, 44)); pair.paste(Image.fromarray(A8), (1296, 44))
VN = {'approach-near': '734 m 进港', 'rear-full': '工程整岩背面', 'shoulder': '斜上方岩肩'}.get(VIEW, VIEW)
dr = ImageDraw.Draw(pair); dr.text((12, 9), '修改前 · 实拍原图（%s 原机位，Shipping 720p，现装母岩）' % VN, font=FT, fill=(230, 230, 230)); dr.text((1308, 9), '修改后 · 模型预览（CPU 合成整岩 721W，同机位 / 同灯光拟合 / 同曝光）', font=FT, fill=(255, 200, 90))
pair.save(OUT + '_pair.png')
dd = np.abs(A8.astype(int) - ORIG.astype(int)).sum(2); ys_, xs_ = np.nonzero(dd > 0)
lv = disp(val).astype(float) @ [.2126, .7152, .0722] if nC else np.array([0.0])
rep = dict(view=VIEW, source=os.path.basename(SRC), crop=CROP, ss=SS, fit=dict(a=float(coef[0]), b=float(coef[1]), r2=float(r2), samples=int(len(fit_idx))), fillFitUsed=FILL, changedSubsamples=int(nC),
           goneToBackground=int(len(gi)), shadow=nrel, hullRestoredPx=hull, changedPx=int((dd > 0).sum()), newLumMedian=round(float(np.median(lv)), 1),
           bbox=[int(xs_.min()), int(ys_.min()), int(xs_.max()), int(ys_.max())] if len(xs_) else None)
json.dump(rep, open(OUT + '.json', 'w'), indent=1); print(json.dumps(rep))
