# MAIN667 evaluation in the real frame's light (Claude). (1) Fit the real key light from the installed approach-far.png on C00's visible pixels
# (L = a + b*max(0, n.s), per-pixel face normal from the survey idmap). (2) Same-exposure pair: before = the real 720p frame untouched; after = the
# same frame with every C00 pixel re-shaded by shade(n_after) / shade(n_before) (albedo kept from the real pixel). (3) Section through the eye along
# one image column: before / after outlines, true heights (m) and projected pixels of cliff, shelf and riser.
# Usage: python c2_relit_section.py <survey dir> <carve dir> <labels.npz> <real png> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SV, CV, LBP, REAL, OUT = sys.argv[1:6]; os.makedirs(OUT, exist_ok=True)
c = np.load(os.path.join(SV, 'c00.npz')); W, T = c['W'], c['T']; I = np.load(os.path.join(SV, 'idmap.npz'), allow_pickle=True); HIT = I['HIT']; X0, Y0, X1, Y1 = [int(v) for v in I['box']]
S = json.load(open(os.path.join(SV, 'survey.json'))); cam = S['camera']; E = np.array(cam['eye']); FW, RT, UP = [np.array(x, float) for x in cam['basis']]; FPX = 640 / math.tan(math.radians(cam['fov'] / 2))
fn = np.cross(W[T[:, 1]] - W[T[:, 0]], W[T[:, 2]] - W[T[:, 0]]); fn /= np.linalg.norm(fn, axis=1)[:, None]
VIS = np.unique(HIT[HIT >= 0])
if (((W[T[VIS]].mean(1) - E) * fn[VIS]).sum(1) > 0).mean() > 0.5: fn = -fn   # outward: visible faces must face the camera (C00 outward = -cross)
IMG = np.asarray(Image.open(REAL).convert('RGB'), float); L = (IMG @ [0.2126, 0.7152, 0.0722])[Y0:Y1, X0:X1]
# smooth shading normal at each hit point: source FBX per-corner normals (site frame), barycentric at the survey hit point
sys.dont_write_bytecode = True; sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
FBXP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-13-belt-mine-rocks-v1\candidate-rocks-p0\fbx\SM_W04_Mine_RockMain.fbx'
dd = K.read(FBXP); g = [n for n in [n for n in dd['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; ln = g.one('LayerElementNormal')
NC = K.value(ln.one('Normals').props[0]).reshape(-1, 3)[K.value(ln.one('NormalsIndex').props[0])]
AXr = np.stack([S['row']['xAxisUe'], S['row']['yAxisUe'], S['row']['zAxisUe']], 0); NCs = NC[:, [1, 0, 2]] @ AXr; NCs = (NCs / np.linalg.norm(NCs, axis=1)[:, None]).reshape(-1, 3, 3)
if (((NCs[VIS].mean(1)) * fn[VIS]).sum(1) < 0).mean() > 0.5: NCs = -NCs
PT = I['PT']; m = HIT >= 0; hf = HIT[m]; tri = W[T[hf]]; p = PT[m]
v0, v1, v2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0], p - tri[:, 0]; d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1); d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1); den = d00 * d11 - d01 * d01
bb = (d11 * d20 - d01 * d21) / den; bc = (d00 * d21 - d01 * d20) / den; ba = 1 - bb - bc; BW_ = np.clip(np.stack([ba, bb, bc], 1), 0, 1)
NS_ = (NCs[hf] * BW_[..., None]).sum(1); NS_ /= np.linalg.norm(NS_, axis=1)[:, None]
NP = np.zeros(L.shape + (3,)); NP[m] = NS_
N = NS_; y = L[m]; best = None
for th in np.radians(np.arange(0, 181, 2)):
    for ph in np.radians(np.arange(0, 360, 2)):
        sd = np.array([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)]); A = np.c_[np.ones(len(N)), np.maximum(0, N @ sd)]; co = np.linalg.lstsq(A, y, rcond=None)[0]; r = ((A @ co - y) ** 2).mean()
        if best is None or r < best[0]: best = (r, sd, co)
r, SD, CO = best; shade = lambda n: CO[0] + CO[1] * np.maximum(0, n @ SD)
R = json.load(open(os.path.join(CV, 'carve-report.json'))); PL = R['planes']; PN = {1: np.array(PL['cliff']['normal']), 2: np.array(PL['shelf']['normal']), 3: np.array(PL['upperRiser']['normal'])}
D = np.load(LBP); LB = D['LB']
ratio = np.ones(L.shape)
for k, n in PN.items():
    sel = (LB == k) & m; ratio[sel] = shade(n) / shade(NP[sel])
AFT = IMG.copy(); AFT[Y0:Y1, X0:X1] = np.clip(IMG[Y0:Y1, X0:X1] * ratio[..., None], 0, 255)
Image.fromarray(IMG.astype(np.uint8)).save(os.path.join(OUT, 'c00_approach-far_before_real_720.png'))
Image.fromarray(np.round(AFT).astype(np.uint8)).save(os.path.join(OUT, 'c00_approach-far_after_relit_720.png'))
La = (AFT @ [0.2126, 0.7152, 0.0722])[Y0:Y1, X0:X1]
st = [abs(La[yy, x] - La[yy + 1, x]) for yy in range(LB.shape[0] - 1) for x in range(LB.shape[1]) if {int(LB[yy, x]), int(LB[yy + 1, x])} in ({1, 2}, {2, 3})]
lum = {n: round(float(La[LB == k].mean()), 1) for k, n in ((1, 'cliff'), (2, 'shelf'), (3, 'upperRiser'), (0, 'untouched'))}
lumB = {n: round(float(L[LB == k].mean()), 1) for k, n in ((1, 'cliff'), (2, 'shelf'), (3, 'upperRiser'), (0, 'untouched'))}
# section column: all three surfaces present, cliff px closest to its median
cnt = {k: (LB == k).sum(0) for k in (1, 2, 3)}; ok = np.where((cnt[1] > 0) & (cnt[2] > 0) & (cnt[3] > 0) & ((LB == -2).sum(0) == 0))[0]
xc = int(ok[np.argmin(np.abs(cnt[1][ok] - np.median(cnt[1][cnt[1] > 0])))]); XS = xc + X0
# plane through the eye containing image column XS: normal = cross(dir(top), dir(bottom))
dirp = lambda px, py: FW + RT * ((px - 640) / FPX) - UP * ((py - 360) / FPX)
pn = np.cross(dirp(XS + 0.5, 0), dirp(XS + 0.5, 720)); pn /= np.linalg.norm(pn); ax = np.cross(pn, FW); ax /= np.linalg.norm(ax)
if ax @ UP < 0: ax = -ax
fw2 = np.cross(ax, pn)
if (W.mean(0) - E) @ fw2 < 0: fw2 = -fw2
def cut(TRI):
    segs = []
    for t in TRI:
        d = (t - E) @ pn; pts = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]; da, db = d[i], d[(i + 1) % 3]
            if da * db < 0: pts.append(a + (b - a) * (da / (da - db)))
        if len(pts) == 2: segs.append([[(p - E) @ fw2, (p - E) @ ax] for p in pts])
    return np.array(segs)
SB = cut(W[T]); C2 = np.load(os.path.join(CV, 'carved.npz')); TS = C2['TS']; SA = cut(TS)
lab = np.zeros(len(TS), np.int8); fa = np.cross(TS[:, 1] - TS[:, 0], TS[:, 2] - TS[:, 0]); fa /= np.linalg.norm(fa, axis=1)[:, None]
for k, n in PN.items():
    key = {1: 'cliff', 2: 'shelf', 3: 'upperRiser'}[k]; lab[C2['CUT'] & (np.abs(fa @ n) > 0.995) & (np.abs(TS.mean(1) @ n - PL[key]['offset']) < 0.5)] = k
SL = []
for t, k in zip(TS, lab):
    s = cut(t[None])
    if len(s): SL.append((s[0], int(k)))
seglen = {k: float(sum(np.linalg.norm(np.array(s[1]) - np.array(s[0])) for s, kk in SL if kk == k)) for k in (1, 2, 3)}
vert = {k: float(sum(abs(s[1][1] - s[0][1]) for s, kk in SL if kk == k)) for k in (1, 2, 3)}
colpx = {k: int(cnt[k][xc]) for k in (1, 2, 3)}
# draw section (zoom on C00 part of the cut)
allp = np.concatenate([SB.reshape(-1, 2), SA.reshape(-1, 2)]); lo, hi = allp.min(0) - 20, allp.max(0) + 20
WIMG, HIMG = 1400, 900; sc = min((WIMG - 200) / (hi[0] - lo[0]), (HIMG - 260) / (hi[1] - lo[1]))
P = lambda q: (120 + (q[0] - lo[0]) * sc, HIMG - 140 - (q[1] - lo[1]) * sc)
im = Image.new('RGB', (WIMG, HIMG), (250, 250, 248)); dr = ImageDraw.Draw(im)
try: F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 24); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 20)
except Exception: F = FS = ImageFont.load_default()
for s in SB: dr.line([P(s[0]), P(s[1])], fill=(150, 150, 150), width=3)
col = {0: (60, 60, 60), 1: (200, 60, 40), 2: (40, 120, 200), 3: (220, 150, 30)}
for s, k in SL: dr.line([P(s[0]), P(s[1])], fill=col[k], width=4 if k else 2)
# eye rays at the column's top/bottom of the C00 hit to show viewing direction
dr.text((20, 16), 'MAIN667 C00 断面（过相机、沿 720p 第 %d 列的竖直剖面；横轴=视线深度，纵轴=画面向上，单位 m，等比例）' % XS, fill=(20, 20, 20), font=F)
dr.text((20, 52), '灰=原岩体  黑=未改面  红=崖面  蓝=岩台  橙=上坎；视线从左向右（相机在左侧 %.0f m 外）' % (lo[0] + 20), fill=(20, 20, 20), font=FS)
y0 = HIMG - 120
for i, (k, n) in enumerate(((1, '崖面'), (2, '岩台'), (3, '上坎'))):
    dr.text((20, y0 + i * 30), '%s：该列实长 %.1f m，竖向高差 %.1f m，投影 %d px（全图：%d 列，中位 %d px，最薄 %d px）' % (n, seglen[k], vert[k], colpx[k], int((cnt[k] > 0).sum()), int(np.median(cnt[k][cnt[k] > 0])), int(cnt[k][cnt[k] > 0].min())), fill=col[k], font=FS)
im.save(os.path.join(OUT, 'c00_section_col%d.png' % XS))
res = {'realFrame': REAL, 'fittedLight': {'towardsLightUe': [round(float(v), 3) for v in SD], 'ambient': round(float(CO[0]), 1), 'diffuse': round(float(CO[1]), 1), 'r2': round(float(1 - r / y.var()), 3), 'rmse': round(float(np.sqrt(r)), 1)},
       'surfaceFacingLight': {k: round(float(PN[i] @ SD), 3) for i, k in ((1, 'cliff'), (2, 'shelf'), (3, 'upperRiser'))},
       'meanLumBefore': lumB, 'meanLumAfterRelit': lum, 'creaseStepContrast': {'pairs': len(st), 'median': round(float(np.median(st)), 1), 'p90': round(float(np.percentile(st, 90)), 1)},
       'section': {'column': XS, 'trueLengthM': {('cliff', 'shelf', 'upperRiser')[k - 1]: round(seglen[k], 1) for k in (1, 2, 3)}, 'verticalM': {('cliff', 'shelf', 'upperRiser')[k - 1]: round(vert[k], 1) for k in (1, 2, 3)}, 'projectedPx': {('cliff', 'shelf', 'upperRiser')[k - 1]: colpx[k] for k in (1, 2, 3)}}}
json.dump(res, open(os.path.join(OUT, 'relit-section.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False); print(json.dumps(res, ensure_ascii=False))
