# ART-FLIGHT-03 candidate-soft-edge-p1 (Claude, MAIN538): the single CPU approximate before / after board (exterior + cockpit) and the edge metrics.
# BEFORE = the MAIN537 ordinary 720p capture itself. AFTER (approximate) = capture with the predicted sheath difference removed, in linear light:
#   after = lin(capture) - k * Tint * (W_old - W_new) on effect pixels      (additive material; Tint (0.55, 0.85, 1) from FlightVisuals237-materials.py)
# k (Intensity * 0.6 * exposure, unknown at capture time) is fitted once on the exterior frame from the step across the projected top silhouette:
# lin(just inside) - lin(just outside) = k * Tint * W_old(inside); the same k is used for the cockpit frame (same quantum phase, 0.5 s apart).
# Limits: tone mapping / bloom / TSR are ignored, Clock is 0 in the model, HUD rectangles are measured from the capture and padded 6 px (the
# runtime rule); this is NOT native or GPU evidence. Usage: python f538_board.py <npz dir from f538_project.py> <C1> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
NPZ, C1, OUT = sys.argv[1], float(sys.argv[2]), sys.argv[3]; os.makedirs(OUT, exist_ok=True); KEY = '%.2f' % C1
EV = os.path.join(LAB, 'Automation', 'Evidence', 'Quantum537', 'terminal', 'shipping', '720'); TINT = np.array([.55, .85, 1.0])
HUD = {'exterior': [(20, 16, 291, 48), (957, 16, 1259, 48), (472, 616, 806, 698)], 'cockpit': [(20, 16, 291, 48), (992, 16, 1259, 48)]}   # measured panel boxes (px), padded below
lin = lambda s: np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= .0031308, l * 12.92, 1.055 * np.power(np.clip(l, 0, None), 1 / 2.4) - .055)
def load(kind):
    Z = dict(np.load(os.path.join(NPZ, kind + '.npz'))); cap = np.asarray(Image.open(os.path.join(EV, 'quantum-%s.png' % kind)).convert('RGB'), float) / 255
    hud = np.zeros(cap.shape[:2], bool)
    for x0, y0, x1, y1 in HUD[kind]: hud[max(0, y0 - 6):y1 + 7, max(0, x0 - 6):x1 + 7] = True
    fx = (Z['layers'] > 0) & ~Z['cover'] & ~hud; return Z, cap, fx, hud
ZE, CE, FE, HE = load('exterior'); ZC, CC, FC, HC = load('cockpit')
Y = lambda im: im @ np.array([.2126, .7152, .0722])
# ---- register the projected sheath to the capture (MAIN528: FX actor position assumed at the world origin, outline off by a few px) ----
sh0 = ZE['layers'] > 0; Hh, Ww = sh0.shape; top, bot = {}, {}
def ok(y, x): return 10 <= y < Hh - 10 and not ZE['cover'][y - 9:y + 9, x].any() and not HE[y - 9:y + 9, x].any()
for x in range(0, Ww):
    col = np.nonzero(sh0[:, x])[0]
    if not len(col): continue
    yt, yb = col.min(), col.max()
    if ok(yt, x): yy = np.arange(yt - 8, yt + 8); top[x] = int(yy[np.argmax(Y(CE[yy + 1, x]) - Y(CE[yy - 1, x]))] - yt)        # dark -> bright going down
    if ok(yb, x): yy = np.arange(yb - 8, yb + 8); bot[x] = int(yy[np.argmax(Y(CE[yy - 1, x]) - Y(CE[yy + 1, x]))] - yb)        # bright -> dark going down
def smooth(dct):
    xs = np.array(sorted(dct)); v = np.array([dct[x] for x in xs], float)
    v = np.array([np.median(v[max(0, i - 7):i + 8]) for i in range(len(v))]); return np.interp(np.arange(Ww), xs, v)
DT, DB = smooth(top), smooth(bot); ys = np.arange(Hh).astype(float); Z0 = {k_: v.copy() for k_, v in ZE.items()}; xi = np.arange(Ww)[None, :].repeat(Hh, 0)
def blur(a, s=1.0):
    r = np.arange(-3, 4); g = np.exp(-r ** 2 / (2 * s * s)); g /= g.sum(); a = sum(np.roll(a, i, 0) * w for i, w in zip(r, g)); return sum(np.roll(a, i, 1) * w for i, w in zip(r, g))
def build(et, eb):
    src = np.empty((Hh, Ww))
    for x in range(Ww):
        col = np.nonzero(sh0[:, x])[0]
        if not len(col): src[:, x] = ys; continue
        yt, yb = col.min(), col.max(); t = np.clip((ys - yt) / max(1, yb - yt), 0, 1); src[:, x] = ys - ((DT[x] + et) * (1 - t) + (DB[x] + eb) * t)
    y0i = np.clip(np.floor(src).astype(int), 0, Hh - 1); y1i = np.clip(y0i + 1, 0, Hh - 1); fy = src - np.floor(src); Z = {'cover': Z0['cover']}
    for kk in [k_ for k_ in Z0 if k_ != 'cover']:
        a = Z0[kk].astype(float)
        Z[kk] = a[np.clip(np.rint(src).astype(int), 0, Hh - 1), xi].astype(Z0[kk].dtype) if kk in ('layers', 'cmin') else a[y0i, xi] * (1 - fy) + a[y1i, xi] * fy
    fx = (Z['layers'] > 0) & ~Z['cover'] & ~HE; sh = Z['layers'] > 0; ratios, cols = [], []
    for x in range(40, 1240, 2):
        col = np.nonzero(sh[:, x])[0]
        if not len(col): continue
        y0 = col.min()
        if y0 < 6 or not fx[y0 + 1:y0 + 4, x].all() or HE[y0 - 5:y0 + 4, x].any() or Z['cover'][y0 - 5:y0 + 4, x].any(): continue
        inside = lin(CE[y0 + 1:y0 + 4, x]).mean(0); outside = lin(CE[y0 - 5:y0 - 1, x]).mean(0); w = Z['old'][y0 + 1:y0 + 4, x].mean()
        if w > .05: ratios.append((inside - outside) / (TINT * w)); cols.append(x)
    R = np.array(ratios); k = float(np.median(R.mean(1))); d = blur((Z['old'] - Z['new' + KEY]) * fx) * fx
    A = np.clip(srgb(np.clip(lin(CE) - k * TINT * d[..., None], 0, None)), 0, 1); Ya = Y(A); res = []
    for x in range(0, Ww, 2):                                                            # line-like residual: second difference around both outlines
        col = np.nonzero(sh[:, x])[0]
        if not len(col): continue
        for y in (col.min(), col.max()):
            if 8 <= y < Hh - 8 and not Z['cover'][y - 8:y + 8, x].any() and not HE[y - 8:y + 8, x].any(): v = Ya[y - 6:y + 7, x]; res.append(np.abs(v[:-2] - 2 * v[1:-1] + v[2:]).sum())
    return Z, fx, k, np.median(R, 0), cols, A, float(np.mean(res)) * 255
grid = {(et, eb): build(et, eb)[6] for et in (0,) for eb in (0,)}
ET, EB = min(grid, key=grid.get); ZE, FE, k, kc, cols, AE, RES0 = build(ET, EB); sh = ZE['layers'] > 0
REG = {'method': 'per-column vertical warp: top / bottom projected outline moved to the strongest capture edge within +-8 px (median over 15 columns), linear in between, no extra offset (a residual-minimising offset search was tried and rejected: it degenerates to k -> 0); difference blurred sigma 1 px (AA / TSR)',
       'topColumns': len(top), 'bottomColumns': len(bot), 'topOffsetP10P50P90': np.percentile(list(top.values()), [10, 50, 90]).tolist(), 'bottomOffsetP10P50P90': np.percentile(list(bot.values()), [10, 50, 90]).tolist(),
       'extraRows': [ET, EB], 'residualByExtraRows': {'%d,%d' % kk: round(v, 2) for kk, v in grid.items()}, 'residualBefore': None,
       'appliesTo': 'exterior board only (the cockpit view has no silhouette); the shader proposal is unaffected'}
Yc = Y(CE); rb = []
for x in range(0, Ww, 2):
    col = np.nonzero(sh[:, x])[0]
    if not len(col): continue
    for y in (col.min(), col.max()):
        if 8 <= y < Hh - 8 and not ZE['cover'][y - 8:y + 8, x].any() and not HE[y - 8:y + 8, x].any(): v = Yc[y - 6:y + 7, x]; rb.append(np.abs(v[:-2] - 2 * v[1:-1] + v[2:]).sum())
REG['residualBefore'] = round(float(np.mean(rb)) * 255, 2); REG['residualAfter'] = round(RES0, 2)
def after(Z, cap, fx):
    d = (Z['old'] - Z['new' + KEY]) * fx; return np.clip(srgb(np.clip(lin(cap) - k * TINT * d[..., None], 0, None)), 0, 1), d
AC, DC = after(ZC, CC, FC)
def edge_metrics(cap, aft):
    st_b, st_a, tex_b, tex_a = [], [], [], []
    for x in cols:
        col = np.nonzero(sh[:, x])[0]; y0 = col.min()
        out = Y(cap[y0 - 5:y0 - 1, x]).mean(); st_b.append(Y(cap[y0 + 1:y0 + 4, x]).mean() - out); st_a.append(Y(aft[y0 + 1:y0 + 4, x]).mean() - Y(aft[y0 - 5:y0 - 1, x]).mean())
        band = slice(y0 + 25, y0 + 60)
        if FE[band, x].all(): tex_b.append(Y(cap[band, x])); tex_a.append(Y(aft[band, x]))
    gb = lambda ims: float(np.mean([np.abs(np.diff(v)).mean() for v in ims]))                             # mean local gradient = texture structure
    return {'edgeStepBefore': round(float(np.mean(st_b)) * 255, 2), 'edgeStepAfter': round(float(np.mean(st_a)) * 255, 2), 'columns': len(cols),
            'interiorBand25to60px': {'meanBefore': round(float(np.mean([v.mean() for v in tex_b])) * 255, 2), 'meanAfter': round(float(np.mean([v.mean() for v in tex_a])) * 255, 2),
                                     'structureBefore': round(gb(tex_b) * 255, 3), 'structureAfter': round(gb(tex_a) * 255, 3), 'columns': len(tex_b)}}
MET = {'C1': C1, 'registration': REG, 'k': round(k, 4), 'kPerChannel': kc.round(4).tolist(), 'fitColumns': len(cols), 'exterior': edge_metrics(CE, AE)}
o, n = ZE['old'][FE].sum(), ZE['new' + KEY][FE].sum(); MET['exterior']['energyKept'] = round(float(n / o), 4); MET['exterior']['fxPixels'] = int(FE.sum())
MET['exterior']['changedPx>2'] = int((np.abs(Y(AE) - Y(CE)) * 255 > 2).sum()); MET['exterior']['changedPx>6'] = int((np.abs(Y(AE) - Y(CE)) * 255 > 6).sum())
oc, nc = ZC['old'][FC].sum(), ZC['new' + KEY][FC].sum(); dY = np.abs(Y(AC) - Y(CC)) * 255
MET['cockpit'] = {'fxPixels': int(FC.sum()), 'energyKept': round(float(nc / oc), 4), 'changedPx>2': int((dY > 2).sum()), 'changedPx>6': int((dY > 6).sum()), 'maxChangeLevels': round(float(dY.max()), 2),
                  'minRecoveredCInWindow': round(float(ZC['cmin'][FC].min()), 4), 'pxBelowC1': int((ZC['cmin'][FC] < C1).sum())}
gx = lambda a: np.abs(np.diff(a, axis=1)).max() if a.size else 0
MET['cockpit']['maxNeighbourStepOfNewWeight'] = round(float(max(gx(ZC['new' + KEY] * FC), gx((ZC['new' + KEY] * FC).T))), 4); MET['cockpit']['maxNeighbourStepOfOldWeight'] = round(float(max(gx(ZC['old'] * FC), gx((ZC['old'] * FC).T))), 4)
# ---- board ----
FONT = os.path.join(LAB, 'SourceData', 'RuntimeWorld', 'NotoSansSC.ttf'); f1 = ImageFont.truetype(FONT, 30); f2 = ImageFont.truetype(FONT, 22)
toI = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
B = Image.new('RGB', (2560, 1440 + 120 + 300), (18, 20, 24)); d = ImageDraw.Draw(B)
d.text((20, 18), 'MAIN538 量子护罩边缘权重 · CPU 近似对照（非原生 / 非 GPU；前 = MAIN537 普通 720p 实拍，后 = 实拍减去预测差值）', font=f1, fill=(235, 235, 235))
d.text((20, 70), 'f = VC.b·Fresnel  →  f = VC.b·Fresnel·smoothstep(0, %.2f, 1−√saturate(Fresnel))   ·   k = %.4f（外视上轮廓 %d 列拟合）' % (C1, k, len(cols)), font=f2, fill=(200, 205, 210))
for i, (a, t) in enumerate(((CE, '外视 · 前'), (AE, '外视 · 后（近似）'), (CC, '驾驶座 · 前'), (AC, '驾驶座 · 后（近似）'))):
    x, y = (i % 2) * 1280, 120 + (i // 2) * 720; B.paste(toI(a), (x, y)); d.rectangle((x + 8, y + 660, x + 330, y + 708), fill=(0, 0, 0)); d.text((x + 18, y + 666), t, font=f1, fill=(255, 220, 120))
# profile strip: mean weight vs distance from the projected top silhouette
py0 = 120 + 1440 + 20; d.text((20, py0), '沿外视上轮廓的平均权重（F 部分，235 列）：红 = 旧，青 = 新；横轴 0–60 px（720p）', font=f2, fill=(220, 220, 220))
prof_o, prof_n, nn = np.zeros(61), np.zeros(61), 0
for x in range(60, 1000, 4):
    col = np.nonzero(sh[:, x])[0]
    if not len(col) or ZE['cover'][col.min():col.min() + 61, x].any(): continue
    prof_o += ZE['oldF'][col.min():col.min() + 61, x]; prof_n += ZE['newF' + KEY][col.min():col.min() + 61, x]; nn += 1
prof_o /= nn; prof_n /= nn; X0, Y0, SX, SY = 60, py0 + 250, 26, 110
d.line((X0, Y0, X0 + 60 * SX, Y0), fill=(120, 120, 120)); d.line((X0, Y0, X0, Y0 - 2 * SY), fill=(120, 120, 120))
for px_ in (0, 10, 20, 30, 40, 50, 60): d.text((X0 + px_ * SX - 8, Y0 + 4), str(px_), font=f2, fill=(160, 160, 160))
d.line([(X0 + i * SX, Y0 - prof_o[i] * SY) for i in range(61)], fill=(255, 90, 80), width=4); d.line([(X0 + i * SX, Y0 - prof_n[i] * SY) for i in range(61)], fill=(80, 220, 230), width=4)
m = MET['exterior']; d.text((X0 + 60 * SX + 80, py0 + 40), '外视：轮廓处亮度台阶 %.1f → %.1f 级（sRGB 亮度）' % (m['edgeStepBefore'], m['edgeStepAfter']), font=f2, fill=(230, 230, 230))
d.text((X0 + 60 * SX + 80, py0 + 80), '轮廓内 25–60 px 纹理梯度 %.2f → %.2f，效果能量保留 %.0f%%' % (m['interiorBand25to60px']['structureBefore'], m['interiorBand25to60px']['structureAfter'], m['energyKept'] * 100), font=f2, fill=(230, 230, 230))
c = MET['cockpit']; d.text((X0 + 60 * SX + 80, py0 + 120), '驾驶座：能量保留 %.1f%%，变化 >2 级 %d px，最大 %.1f 级' % (c['energyKept'] * 100, c['changedPx>2'], c['maxChangeLevels']), font=f2, fill=(230, 230, 230))
d.text((X0 + 60 * SX + 80, py0 + 160), '限制：忽略色调映射 / 泛光 / TSR；Clock=0；HUD 矩形按截图量取并外扩 6 px', font=f2, fill=(170, 170, 170))
d.text((X0 + 60 * SX + 80, py0 + 200), '外视预测图逐列配准到实拍上下沿（%d + %d 列），差值 σ=1 px 模糊' % (len(top), len(bot)), font=f2, fill=(170, 170, 170))
d.text((X0 + 60 * SX + 80, py0 + 240), '后图轮廓上 1–3 px 的暗 / 亮残线是 CPU 配准误差，不是着色器结果', font=f2, fill=(170, 170, 170))
B.save(os.path.join(OUT, 'F03S_soft-edge_board.png'))
MET['profile'] = {'oldF': prof_o.round(4).tolist(), 'newF': prof_n.round(4).tolist(), 'columns': nn}
json.dump(MET, open(os.path.join(OUT, 'board-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(json.dumps({k_: v for k_, v in MET.items() if k_ != 'profile'}, ensure_ascii=False))
