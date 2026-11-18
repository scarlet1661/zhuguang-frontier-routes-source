# ART-WORLD-14 candidate-forecourt-ledges-p0 (Claude, MAIN614): the change-domain drawing, the enlarged before / after cut-out of the two
# full frames and a few numbers read from the frames. Plain Python + numpy + PIL; nothing is rendered here.
#   views/forecourt_change-domain.png   design drawing (annotated): front-view chart of the scope before / after and the depth cut inward
#   views/forecourt_crop-pair_2x.png    the same rectangle of the two full frames, twice enlarged, before left / after right (no marks)
#   data/frame-metrics.json             brightness statistics of the two full frames inside the screen box of the rebuilt part
# Usage: python h1_figure.py <package dir>
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
from h1_common import *
PK = sys.argv[1]; BR = jl(os.path.join(PK, 'data', 'build-report.json')); CAND = os.path.join(PK, 'fbx', 'SM_W14_MotherRock.fbx'); assert sha(CAND) == BR['candidate']['sha256']
S = Rock(SRC); C = Rock(CAND); NS = len(S.TRI); REPF = list(BR['ordinals']['replacedInPlace']); KEPT = list(BR['ordinals']['scopedLeftAsTheyAre']); NEWO = REPF + list(range(NS, len(C.TRI))); SUN = sun_site(); PAR = BR['parameters']
SC = 5.0; W, H = int(130 * SC), int(101 * SC); PADX, TOP = 30, 70; X0 = lambda k: PADX + k * (W + PADX)
def pt(k, y, z): return (X0(k) + (-2.0 - y) * SC, TOP + (-12.0 - z) * SC)                       # seen from the approach side: +y (north) to the left, up is up
FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 17); FONTS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 14); im = Image.new('RGB', (X0(3), TOP + H + 96), (250, 250, 248)); dr = ImageDraw.Draw(im)
def shade(n): v = float(n @ SUN); g = int(70 + 170 * max(v, 0.0)) if v > 0 else 52; return (g, g, int(g * 0.97))
def faces(k, R_, fl, fill=None, outline=(120, 120, 120)):
    for f, nrm in zip(fl, R_.fnormal(np.array(fl))): dr.polygon([pt(k, *R_.V[v][[1, 2]]) for v in R_.TRI[f]], fill=fill(f, nrm) if fill else shade(nrm), outline=outline)
def edges(k, el, col, wd):
    for a, b in el: dr.line([pt(k, *S.V[a][[1, 2]]), pt(k, *S.V[b][[1, 2]])], fill=col, width=wd)
# old surface over the chart (for the depth panel)
FA = np.array(REPF); T3 = S.V[S.TRI[FA]]; P2 = T3[:, :, [1, 2]]; d00 = (P2[:, 1, 0] - P2[:, 0, 0]) * (P2[:, 2, 1] - P2[:, 0, 1]) - (P2[:, 2, 0] - P2[:, 0, 0]) * (P2[:, 1, 1] - P2[:, 0, 1])
def old_front(q):
    q = np.asarray(q, float).reshape(-1, 2); a, b, c = P2[:, 0][None], P2[:, 1][None], P2[:, 2][None]; p = q[:, None, :]
    w1 = ((p[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (c[..., 0] - a[..., 0]) * (p[..., 1] - a[..., 1])) / d00[None]; w2 = ((b[..., 0] - a[..., 0]) * (p[..., 1] - a[..., 1]) - (p[..., 0] - a[..., 0]) * (b[..., 1] - a[..., 1])) / d00[None]; w0 = 1 - w1 - w2
    ins = (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9); x = w0 * T3[:, 0, 0][None] + w1 * T3[:, 1, 0][None] + w2 * T3[:, 2, 0][None]; return np.where(ins, x, -np.inf).max(1)
cen = C.V[C.TRI[NEWO]].mean(1); dep = np.clip(old_front(cen[:, [1, 2]]) - cen[:, 0], 0.0, None); dep[~np.isfinite(dep)] = 0.0; DMAX = 30.0
def ramp(d): t = min(d / DMAX, 1.0); return (int(244 - 204 * t), int(240 - 150 * t), int(226 - 70 * t))
INNER = [tuple(e) for e in BR['perimeter']['perimeterEdgesAgainstScopedFacesLeftAsTheyAre']]; DEP = dict(zip(NEWO, dep))
faces(0, S, REPF); faces(0, S, KEPT, fill=lambda f, n: (203, 203, 198))
faces(1, C, NEWO, outline=(105, 105, 105)); faces(1, S, KEPT, fill=lambda f, n: (203, 203, 198))
faces(2, C, NEWO, fill=lambda f, n: ramp(DEP[f]), outline=(150, 150, 150)); faces(2, S, KEPT, fill=lambda f, n: (203, 203, 198))
for k in range(3): edges(k, INNER, (225, 135, 0), 3); edges(k, LOCK, (205, 30, 30), 3)
F_ = PAR['fault']; yf = lambda z: F_['throughYZ'][0] + F_['dyPerDz'] * (z - F_['throughYZ'][1])
for k in (1, 2): dr.line([pt(k, yf(-22.0), -22.0), pt(k, yf(-90.0), -90.0)], fill=(20, 90, 200), width=2)
tx = lambda k, x, y, s, f=FONTS, col=(25, 25, 25): dr.text((X0(k) + x, y), s, font=f, fill=col)
tx(0, 0, 14, '改前：授权域 70 面（正视图，北在左；按恒星方向的明暗示意）', FONT); tx(1, 0, 14, '改后：其中 %d 面重建为 %d 面（新增 %d 面）' % (len(REPF), len(NEWO), len(NEWO) - len(REPF)), FONT); tx(2, 0, 14, '改后：新面相对旧表面向岩体内切入的深度', FONT)
tx(0, 0, 42, '红线＝32 条锁定周界边　橙线＝重建区与原样保留面的分界　浅灰＝原样保留的 %d 面' % len(KEPT)); tx(1, 0, 42, '蓝线＝断层迹线；南盘（右）在前，北盘（左）退后'); tx(2, 0, 42, '沿进港正视方向量，最深 %.1f m（断层坡面处）；周界上为 0' % dep.max())
N_, S2 = PAR['north'], PAR['south']; yl = TOP + H + 12
tx(0, 0, yl, '旧面：南端凸出的岩鼻、中部凹窝、下方平滑岩腹；可读的大三角折面在凹窝四周'); tx(0, 0, yl + 24, '梳齿状的 12 面是一条现成的岩檐及其根部，重建它们只会在边界上露出尖刺，故保留')
tx(1, 0, yl, '北盘：凹窝后壁 → 岩台 z %.1f → 岩唇（厚 %.0f m）→ 唇下凹入 → 岩台 z %.1f → 接回岩腹' % (N_['bench1Z'], N_['bench1Z'] - N_['undersideZ'], N_['bench2Z'])); tx(1, 0, yl + 24, '南盘：岩鼻顶退成岩台 z %.1f → 岩唇 → 凹入 %.0f m → 岩台 z %.1f；两盘台面高度互相错开' % (S2['bench1Z'], S2['recessM'], S2['bench2Z']))
tx(1, 0, yl + 48, '北盘另有一条与断层平行的次级节理：其北侧整体低 %.0f m、退后 %.1f m' % (N_['joint']['dropM'], N_['joint']['backM']))
for i in range(200): dr.line([(X0(2) + i * 1.5, yl + 4), (X0(2) + i * 1.5, yl + 20)], fill=ramp(DMAX * i / 199), width=2)
tx(2, 0, yl + 24, '0 m'); tx(2, 132, yl + 24, '15 m'); tx(2, 272, yl + 24, '30 m'); tx(2, 0, yl + 48, '设计图，可带标注；比例 1 m = %d px' % SC)
os.makedirs(os.path.join(PK, 'views'), exist_ok=True); im.save(os.path.join(PK, 'views', 'forecourt_change-domain.png'), optimize=True)
# ---- enlarged cut-out of the two frames (no marks) and frame numbers
fb = Image.open(os.path.join(PK, 'views', 'forecourt_approach-near_before_720.png')).convert('RGB'); fa = Image.open(os.path.join(PK, 'views', 'forecourt_approach-near_after_720.png')).convert('RGB'); assert fb.size == fa.size == (1280, 720)
RECT = (840, 200, 1280, 540); cb, ca = (x.crop(RECT).resize((2 * (RECT[2] - RECT[0]), 2 * (RECT[3] - RECT[1])), Image.LANCZOS) for x in (fb, fa)); pair = Image.new('RGB', (cb.width * 2 + 12, cb.height), (255, 255, 255)); pair.paste(cb, (0, 0)); pair.paste(ca, (cb.width + 12, 0)); pair.save(os.path.join(PK, 'views', 'forecourt_crop-pair_2x.png'), optimize=True)
cam = camera(); px, _ = project(cam, S.V[BR['perimeter']['rebuiltPerimeterVertexLoop']]); box = [int(math.floor(px[:, 0].min())), int(math.floor(px[:, 1].min())), int(math.ceil(px[:, 0].max())), int(math.ceil(px[:, 1].max()))]
def stats(img, b):
    a = np.asarray(img.crop(b), np.float64); L = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]; gx = np.abs(np.diff(L, axis=1)); gy = np.abs(np.diff(L, axis=0)); med = float(np.median(L))
    return {'meanLuma': round(float(L.mean()), 2), 'stdLuma': round(float(L.std()), 2), 'p5': round(float(np.percentile(L, 5)), 1), 'p95': round(float(np.percentile(L, 95)), 1), 'shareDarkerThan70PercentOfTheMedian': round(float((L < 0.7 * med).mean()), 4),
            'pixelPairsWithAStepOver12': int((gx > 12).sum() + (gy > 12).sum()), 'horizontalStepsOver12': int((gy > 12).sum()), 'otherStepsOver12': int((gx > 12).sum())}
a_, b_ = np.asarray(fb, np.int16), np.asarray(fa, np.int16); ch = np.abs(a_ - b_).max(2) > 2; ys, xs = np.where(ch)
MET = {'task': 'MAIN614', 'frames': {'before': 'views/forecourt_approach-near_before_720.png', 'after': 'views/forecourt_approach-near_after_720.png'}, 'units': 'displayed 8-bit Rec709 luma of the CPU grey-model frames (not the game)', 'screenBoxOfTheRebuiltPerimeterPx': box,
       'insideThatBox': {'before': stats(fb, box), 'after': stats(fa, box)}, 'engineeringForecourtRect': {'rect': [870, 286, 1160, 436], 'before': stats(fb, (870, 286, 1160, 436)), 'after': stats(fa, (870, 286, 1160, 436))},
       'pixelsThatDifferByMoreThan2': {'count': int(ch.sum()), 'box': [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if ch.any() else None, 'countOutsideTheBoxGrownBy40px': int(ch.sum() - ch[max(box[1] - 40, 0):box[3] + 40, max(box[0] - 40, 0):box[2] + 40].sum())},
       'cropPair': {'file': 'views/forecourt_crop-pair_2x.png', 'rectPx': list(RECT), 'enlarged': 2}}
json.dump(MET, open(os.path.join(PK, 'data', 'frame-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('H1_FIGURE', json.dumps(MET['insideThatBox']), json.dumps(MET['pixelsThatDifferByMoreThan2']))
