# MAIN651 sheets: one plan per ship at the same scale (40 px/m, site x right, +y down as in the MAIN648/650 plans) + one table sheet.
# Usage: python b1_sheets.py <plan dir (loading-plan.json, geom.npz)> <out dir>
import os, sys, json, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
PL, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
R = json.load(open(os.path.join(PL, 'loading-plan.json'), encoding='utf-8')); Gz = np.load(os.path.join(PL, 'geom.npz')); G = R['geometry']; Z = R['zone']; RV = R['rover']
S = 40.0; X0, X1, Y0, Y1 = -151.5, -102.5, 45.5, 73.5; ML, MT = 30, 110; W, H = int((X1 - X0) * S) + 2 * ML, int((Y1 - Y0) * S) + MT + 150
P = lambda x, y: (ML + (x - X0) * S, MT + (y - Y0) * S)
def RECT(d, x0, x1, y0, y1, **k): a, b = P(min(x0, x1), min(y0, y1)), P(max(x0, x1), max(y0, y1)); d.rectangle([a, b], **k)
def POLY(d, pts, **k): d.polygon([P(*p) for p in pts], **k)
def dash(d, p0, p1, col, w=2, on=9, off=6):
    a, b = np.array(P(*p0)), np.array(P(*p1)); L = np.linalg.norm(b - a); t = 0.0
    while t < L: d.line([tuple(a + (b - a) * t / L), tuple(a + (b - a) * min(t + on, L) / L)], fill=col, width=w); t += on + off
def arrow(d, path, col, w=4, dashed=False, off=(0.0, 0.0)):
    pts = [(p[0] + off[0], p[1] + off[1]) for p in path]
    for k in range(len(pts) - 1):
        (dash(d, pts[k], pts[k + 1], col, w) if dashed else d.line([P(*pts[k]), P(*pts[k + 1])], fill=col, width=w))
        a, b = np.array(P(*pts[k])), np.array(P(*pts[k + 1])); v = b - a; L = np.linalg.norm(v)
        if L < 30: continue
        u = v / L; m = a + v * 0.55; n = np.array([-u[1], u[0]]); d.polygon([tuple(m + u * 9), tuple(m - u * 7 + n * 7), tuple(m - u * 7 - n * 7)], fill=col)
def rover(d, c, col, label=None, f=None):
    RECT(d, c[0] - RV['chassisM'][0] / 2, c[0] + RV['chassisM'][0] / 2, c[1] - RV['chassisM'][1] / 2, c[1] + RV['chassisM'][1] / 2, outline=col, width=3)
    if label: d.text(P(c[0] + 0.75, c[1] - 0.35), label, font=f, fill=col)
def base(title, sub):
    im = Image.new('RGB', (W, H), (22, 26, 30)); d = ImageDraw.Draw(im, 'RGBA'); f12, f14, f16 = F(13), F(15), F(17)
    d.text((ML, 14), title, font=F(25), fill=(240, 240, 240)); d.text((ML, 52), sub, font=f14, fill=(170, 180, 186))
    RECT(d, -149, -112, 50, 70, fill=(48, 52, 58))
    for (x0, x1, y0, y1) in ((-149, -111, 49, 50), (-149, -111, 70, 71), (-112, -111, 50, G['doorY'][0]), (-112, -111, G['doorY'][1], 70)): RECT(d, x0, x1, y0, y1, fill=(150, 150, 156))
    RECT(d, -112, -111, G['doorY'][0], G['doorY'][1], fill=(150, 150, 156)); dash(d, (-111.5, G['doorY'][0]), (-111.5, G['doorY'][1]), (255, 90, 90), 4)
    dash(d, (-149, 50), (-149, 70), (200, 200, 200), 2); d.text(P(-151.3, 71.4), '库门 x −149（20 × 11 m）', font=f12, fill=(210, 210, 210))
    b = G['bridge']; RECT(d, b[0], b[1], 62.0, 68.0, fill=(70, 74, 80)); RECT(d, b[0], b[1], 62.0, 62.3, fill=(110, 110, 116)); RECT(d, b[0], b[1], 67.7, 68.0, fill=(110, 110, 116)); d.text(P(-109.5, 64.4), '短桥', font=f14, fill=(220, 220, 220)); d.text(P(-111.0, 59.4), '后墙门洞 y 63–67', font=f12, fill=(255, 130, 130)); d.text(P(-111.0, 60.3), '（P0 为实墙 + 门板，需开 4 × 4 m）', font=f12, fill=(255, 130, 130))
    RECT(d, -110.4, -106.4, 68.4, 72.4, outline=(140, 140, 146), width=2); d.text(P(-109.6, 70.2), '楼梯塔', font=f12, fill=(170, 170, 176))
    d.text(P(-147.5, 49.05), '南墙 y 50', font=f12, fill=(30, 30, 30)); d.text(P(-147.5, 70.05), '北墙 y 70', font=f12, fill=(30, 30, 30))
    for x in range(-150, -101, 5): d.text(P(x - 0.4, Y1 - 0.8), str(x), font=F(12), fill=(190, 190, 190))
    for y in range(50, 72, 5): d.text(P(X0 + 0.1, y - 0.3), str(y), font=F(12), fill=(190, 190, 190))
    d.line([P(-150.5, 46.4), P(-145.5, 46.4)], fill=(230, 230, 230), width=3); d.text(P(-150.5, 45.6), '5 m', font=f12, fill=(230, 230, 230))
    return im, d, f12, f14, f16
def zone(d, f12, f14, n):
    zx = Z['siteM']; RECT(d, zx[0], zx[1], zx[2], zx[3], fill=(255, 220, 90, 46), outline=(255, 220, 90), width=2)
    for j in range(n):
        x = Z['slotX'][j]; RECT(d, x - 0.54, x + 0.54, Z['rowY'] - 0.59, Z['rowY'] + 0.59, fill=(150, 110, 70), outline=(230, 190, 140)); d.text(P(x - 0.18, Z['rowY'] - 0.35), str(j), font=f12, fill=(255, 255, 255))
    d.line([P(zx[0], Z['laneY']), P(zx[1], Z['laneY'])], fill=(255, 220, 90, 120), width=1)
    d.text(P(zx[0] - 0.2, 47.4), '共用交接区（两船分时）', font=f14, fill=(255, 220, 110)); d.text(P(zx[0] - 0.2, 48.25), 'x %.2f…%.2f，y 50…%.2f；货位间距 %.1f m' % (zx[0], zx[1], zx[3], Z['pitchM']), font=f12, fill=(255, 220, 110))
def legend(d, f12, y0):
    items = [((255, 150, 60), False, '载货去程（交接区 → 船，装货；卸货反向）'), ((90, 210, 255), True, '空车回程（同一车道，图上错开 0.3 m 示意）'), ((120, 230, 120), True, '人员：短桥 → 后墙门 → 登船点')]
    x = ML
    for col, dsh, t in items:
        (dash(d, ((x - ML) / S + X0, y0), ((x - ML) / S + X0 + 1.6, y0), col, 4) if dsh else d.line([P((x - ML) / S + X0, y0), P((x - ML) / S + X0 + 1.6, y0)], fill=col, width=4))
        d.text(P((x - ML) / S + X0 + 1.9, y0 - 0.35), t, font=f12, fill=(220, 220, 220)); x += 520
def note(d, xy, t, col=(255, 255, 255), f=None): d.text(P(*xy), t, font=f, fill=col)
W0 = R['routes']
# ---------------------------------------------------------------- C03
im, d, f12, f14, f16 = base('北辰西邻库 · 雪鸮 C03 库内装卸平面（站点 UE 米，x 右，+y 下；1 m = 40 px，与红隼图同比例）', '船姿 原点 (−126, 60)，艏向 +x，船头距后墙 2.0 m；搬运车 %.3f × %.2f m 车体不转向（蟹行）；货盘 %.2f × %.2f m，载货顶高约 %.2f m' % (RV['chassisM'][0], RV['chassisM'][1], RV['payloadM'][0], RV['payloadM'][1], RV['loadedTopAboveFloorM']))
POLY(d, Gz['c03_hull'], fill=(255, 120, 200, 40), outline=(255, 120, 200)); note(d, (-138, 59.6), '雪鸮船壳（bindings 外蒙皮）', (255, 170, 220), f14)
for k in Gz.files:
    if not k.startswith('c03p_'): continue
    pts = Gz[k]; nm = k[5:]
    if 'CargoDoor' in nm: [dash(d, tuple(pts[i]), tuple(pts[(i + 1) % len(pts)]), (255, 170, 220), 1) for i in range(len(pts))]
    else: POLY(d, pts, fill=(255, 120, 200, 110), outline=(255, 150, 210))
note(d, (-131.4, 55.7), '货舱门全开（离地 ≥ 4.66 m，载货车可从下方过）', (255, 170, 220), f12); note(d, (-141.2, 52.3), '货梯平台 + 着地翻板', (255, 200, 230), f12)
zone(d, f12, f14, 4)
r0 = W0['C03']['loaded'][0]['path']; arrow(d, r0, (255, 150, 60)); arrow(d, r0[::-1], (90, 210, 255), 3, True, (0.0, -0.3))
for j in range(1, 4): d.line([P(*p) for p in W0['C03']['loaded'][j]['path'][:2]], fill=(255, 150, 60, 150), width=2)
cp = R['points']; c03park = [p for p in cp if p['ship'] == '雪鸮 C03' and '待命' in p['what']][0]
rover(d, (Z['slotX'][0], Z['rowY']), (255, 150, 60)); rover(d, c03park['siteM'], (255, 150, 60)); rover(d, G['c03LiftGround'], (255, 220, 160))
note(d, (-136.6, 51.9), '待命点 (%.1f, %.1f)' % tuple(c03park['siteM']), (255, 190, 120), f12)
cr = R['crew']['C03']['path']; arrow(d, cr, (120, 230, 120), 3, True); note(d, (G['c03Air'][0] - 4.2, 69.2), '登船梯脚 (%.1f, %.2f)' % tuple(G['c03Air']), (150, 240, 150), f12)
# clearance callouts
cl = [((-117.5, 53.7), '车道 与 邻位货盘 0.17'), ((-131.5, 50.55), '待命车 与 翻板 0.18'), ((-139.0, 57.3), '货梯平台每侧余 %.2f（x）/ %.2f（y）' % (R['interfaces']['C03 货梯平台']['roverSpareEachSideXM'], R['interfaces']['C03 货梯平台']['roverSpareEachSideYM'])), ((-114.8, 66.0), '人员 与 后墙饰板 %.2f' % R['crew']['C03']['minClearM'])]
for xy, t in cl: note(d, xy, t, (255, 255, 160), f12)
for p in [p for p in cp if p['ship'] == '雪鸮 C03']:
    o = p['old']; d.line([P(o[0] - 0.35, o[1] - 0.35), P(o[0] + 0.35, o[1] + 0.35)], fill=(255, 80, 80), width=3); d.line([P(o[0] - 0.35, o[1] + 0.35), P(o[0] + 0.35, o[1] - 0.35)], fill=(255, 80, 80), width=3)
note(d, (-141.5, 46.1), '× 现装收货点 y 47.5（越南墙 2.5 m）/ 待命点 y 50.4（车体压墙）', (255, 120, 120), f12)
legend(d, f12, Y1 + 1.6); im.save(os.path.join(OUT, 'plan-c03-snowy-owl.png'))
# ---------------------------------------------------------------- K01
im, d, f12, f14, f16 = base('北辰西邻库 · 红隼 K01 库内装卸平面（站点 UE 米，x 右，+y 下；1 m = 40 px，与雪鸮图同比例）', '船姿 原点 (−124.678, 60)，艏向 +x，船头距后墙 2.0 m；船壳只有 SURFACE_HULL 包围盒（无实测轮廓，偏保守）；登船机构按全开 + 101 次采样外包')
hb = np.array(G['k01HullBox']); RECT(d, hb[0, 0], hb[1, 0], hb[0, 1], hb[2, 1], fill=(255, 120, 200, 40), outline=(255, 120, 200), width=2); note(d, (-133.5, 59.6), '红隼船壳包围盒 23.11 × 12.84 m', (255, 170, 220), f14)
bb = np.array(G['k01BoardBox']); RECT(d, bb[0, 0], bb[1, 0], bb[0, 1], bb[2, 1], fill=(255, 120, 200, 90), outline=(255, 160, 215), width=2); note(d, (-128.6, 63.8), '登船机构全开（兼作搬运车升降）', (255, 200, 230), f12)
zone(d, f12, f14, 5)
r0 = W0['K01']['loaded'][4]['path']; arrow(d, r0, (255, 150, 60)); arrow(d, r0[::-1], (90, 210, 255), 3, True, (-0.3, 0.3))
for j in range(4): d.line([P(*p) for p in W0['K01']['loaded'][j]['path'][:2]], fill=(255, 150, 60, 150), width=2)
k01park = [p for p in cp if p['ship'] == '红隼 K01' and '归位' in p['what']][0]
rover(d, (Z['slotX'][4], Z['rowY']), (255, 150, 60)); rover(d, k01park['siteM'], (255, 150, 60)); rover(d, G['k01Ramp'], (255, 220, 160))
note(d, (-131.2, 68.9), '归位点 (%.3f, %.1f)' % tuple(k01park['siteM']), (255, 190, 120), f12)
cr = R['crew']['K01']['path']; arrow(d, cr, (120, 230, 120), 3, True); note(d, (G['k01Crew'][0] + 0.8, 67.15), '登船点', (150, 240, 150), f12)
cl = [((-117.5, 53.7), '车道 与 邻位货盘 0.17 / 与 船壳盒 0.30'), ((-122.4, 57.6), '船头窄道 1.95 m：车 与 船壳盒 0.35，↔ 后墙饰板 0.36'), ((-123.0, 69.5), '车 与 北墙 0.66 / 与 登船机构 0.60'), ((-114.8, 66.0), '人员 与 后墙饰板 %.2f' % R['crew']['K01']['minClearM'])]
for xy, t in cl: note(d, xy, t, (255, 255, 160), f12)
d.polygon([P(-124.678, 73.3), P(-125.1, 72.6), P(-124.25, 72.6)], fill=(255, 80, 80)); note(d, (-123.9, 72.35), '现装归位点 y 88、收货点 y 85.5–89.5（越北墙 18 m，在图外）', (255, 120, 120), f12)
legend(d, f12, Y1 + 1.6); im.save(os.path.join(OUT, 'plan-k01-kestrel.png'))
# ---------------------------------------------------------------- table
rows = [('船', '项目', '站点坐标 (m)', '船内坐标', '最小净距 (m)', '限制物', '现装位置 (m)')]
for p in R['points']:
    loc = ('local cm (%.0f, %.0f)' % tuple(p['shipLocalCm'])) if 'shipLocalCm' in p else ('Unity 船体 m (%.3f, %.3f, %.3f)' % tuple(p['unityShipM']))
    rows.append((p['ship'], p['what'], '(%.3f, %.3f)' % tuple(p['siteM']), loc, '%.2f' % p['minClearM'], p['limitedBy'], '(%.2f, %.2f)' % tuple(p['old'])))
for sh, nm in (('C03', '雪鸮 C03'), ('K01', '红隼 K01')):
    for k, t in (('loadedWorst', '载货去程最窄'), ('emptyWorst', '空车回程最窄')):
        w = W0[sh][k]; Ls = [r['lengthM'] for r in W0[sh]['loaded']]; rows.append((nm, t + '（%.1f–%.1f m）' % (min(Ls), max(Ls)), '(%.2f, %.2f)' % tuple(w['at']), '—', '%.2f' % w['minClearM'], w['limitedBy'], '—'))
    c = R['crew'][sh]; rows.append((nm, '人员通路最窄（%.1f m，半径 0.32）' % c['lengthM'], '(%.2f, %.2f)' % tuple(c['at']), '—', '%.2f' % c['minClearM'], c['limitedBy'], '—'))
fi = R['interfaces']['C03 货梯平台']; rows.append(('雪鸮 C03', '货梯平台接口（车在平台上）', '(%.1f, %.1f)' % tuple(G['c03LiftGround']), '—', '%.2f / %.2f' % (fi['roverSpareEachSideXM'], fi['roverSpareEachSideYM']), '平台 2.2 × 2.0 m 每侧余量（x / y）', '同'))
rows.append(('红隼 K01', '登船机构入口（默认路线 P0→P1 原样）', '(%.3f, %.2f)' % tuple(G['k01Ramp']), 'Unity (6.44, −1.635, 0)', '—', '沿 −y 上机构，与现装相同', '同'))
rows.append(('两船', '交接区 与 进库扫掠', '—', '—', '%.2f / %.2f' % (R['entrySweepClearM']['zoneToK01HullBox'], R['entrySweepClearM']['palletsToK01HullBox']), '红隼船壳盒（车道 / 货盘）', '—'))
fr = F(15); cw = [120, 330, 190, 270, 120, 330, 150]; rh = 34; TW = sum(cw) + 40; TH = rh * len(rows) + 260
tb = Image.new('RGB', (TW, TH), (22, 26, 30)); t = ImageDraw.Draw(tb); t.text((20, 14), '北辰西邻库装卸平面 · 新收货点 / 归位点坐标与最窄处（站点 UE 米；船内坐标供改路线数据）', font=F(22), fill=(240, 240, 240))
y = 60
for i, r in enumerate(rows):
    x = 20; t.rectangle([20, y, 20 + sum(cw), y + rh], fill=(40, 46, 52) if i == 0 else ((30, 34, 38) if i % 2 else (26, 30, 34)))
    for j, c in enumerate(r): t.text((x + 6, y + 7), str(c), font=fr, fill=(255, 230, 160) if i == 0 else (225, 225, 225)); x += cw[j]
    y += rh
nt = ['结论：共用交接区成立（库内只停得下一艘船，两船天然分时）。全部路线、停靠位和人员通路的净距都为正，最窄 0.17 m（车道上的车 与 相邻货盘）。',
      '前提 1：P0 后墙是实墙，MAIN646 门板只是外观；人员和站侧货物从短桥进库，要先在 y 63–67 开出 4 × 4 m 实际门洞（只改候选，不碰现装）。',
      '前提 2：红隼用默认硬编码路线（归位右 28 m、收货右 25.5–29.5 m），新点要像雪鸮一样给红隼配自定义货运路线；雪鸮改 bindings routes 的收货与 t = 0 键。',
      '缺数据：红隼实测船壳轮廓（用包围盒）、翻板 / 登船机构运动扫掠（只用终态）、搬运车运行余量规则、货盘在叉上的实际高度、站侧送货方式。']
for k, s in enumerate(nt): t.text((20, y + 16 + 30 * k), s, font=F(15), fill=(200, 205, 210))
tb.save(os.path.join(OUT, 'loading-table.png')); print('sheets ok', W, H, TW, TH)
