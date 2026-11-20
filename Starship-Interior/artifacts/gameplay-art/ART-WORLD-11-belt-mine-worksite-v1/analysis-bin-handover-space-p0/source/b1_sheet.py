# MAIN707 (Claude): metric plan (review sheet, annotated) of the hand-over space south of the MAIN706 bin: installed band obstacles by part
# (solid fills), overhead parts above the band (dashed outline), the bin / skids / chute legs, the clear field, the narrowest place, the first
# obstacle (pad riser), the route to the pad and the cargo rover footprint to scale. Usage: python b1_sheet.py <plan.npz> <measure.json> <out png>
import sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
PN, MJ, OUTP = sys.argv[1:4]
Q = np.load(PN, allow_pickle=True); R = json.load(open(MJ, encoding='utf-8')); X0p, Y1p, RES = float(Q['X0']), float(Q['Y1']), float(Q['RES'])
names = [str(n) for n in Q['names']]; OCC = {n: Q['occ_' + n.replace('/', '_')] for n in names}
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 15); FB = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 20); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 13)
x0, x1, y0, y1, sc = -78.0, -30.0, 55.0, 130.0, 14                                  # view window (site m), px per metre
L, T = 70, 70; Wd = Image.new('RGB', (L + int((x1 - x0) * sc) + 560, T + int((y1 - y0) * sc) + 120), (250, 250, 247)); d = ImageDraw.Draw(Wd)
X = lambda x: L + (x - x0) * sc; Y = lambda y: T + (y1 - y) * sc
d.text((20, 14), 'MAIN707 · 砾环短槽接料箱正南交接空间 · 平面（站点米，+Y 向采面；1 格 = 1 m；审阅图，可标注）', fill=(20, 20, 20), font=FB)
for xv in range(int(x0), int(x1) + 1):
    d.line([(X(xv), Y(y1)), (X(xv), Y(y0))], fill=(236, 236, 232) if xv % 5 else (215, 215, 210))
    if xv % 5 == 0: d.text((X(xv) - 12, Y(y0) + 6), str(xv), fill=(100, 100, 100), font=FS)
for yv in range(int(y0), int(y1) + 1):
    d.line([(X(x0), Y(yv)), (X(x1), Y(yv))], fill=(236, 236, 232) if yv % 5 else (215, 215, 210))
    if yv % 5 == 0: d.text((X(x0) - 36, Y(yv) - 8), str(yv), fill=(100, 100, 100), font=FS)
fl = R['clearFieldSouthOfBin']; d.rectangle([X(fl['xM'][0]), Y(fl['yM'][1]), X(fl['xM'][1]), Y(fl['yM'][0])], fill=(222, 240, 222))
d.text((X(fl['xM'][0]) + 6, Y(fl['yM'][1]) + 6), '可用空地（009 甲板，顶 −2.05）%.1f × %.1f m' % tuple(fl['sizeM']), fill=(40, 110, 40), font=F)
cols = {'000': (90, 90, 90), '004': (150, 135, 115), 'reuse00': (90, 90, 90), '002': (90, 90, 90), '001': (90, 90, 90), 'berth': (175, 185, 200), 'chute706': (230, 150, 30)}
ii, jj = np.mgrid[0:OCC['berth'].shape[0], 0:OCC['berth'].shape[1]]
for n, c in cols.items():
    if n not in OCC: continue
    a = OCC[n]; yy, xx = np.nonzero(a); sx = X0p + (xx + 0.5) * RES; sy = Y1p - (yy + 0.5) * RES; m = (sx >= x0) & (sx <= x1) & (sy >= y0) & (sy <= y1)
    for px_, py_ in zip(sx[m], sy[m]): d.rectangle([X(px_ - RES / 2), Y(py_ + RES / 2), X(px_ + RES / 2), Y(py_ - RES / 2)], fill=c)
d.text((X(-77.5), Y(56.8)), '泊位板（顶 −1.65，比甲板高 0.40 m，北侧立面，无坡道）', fill=(60, 70, 90), font=F)
d.text((X(-77.5), Y(127.5)), '004 第一层立面 y 126', fill=(110, 95, 75), font=F)
d.text((X(-77.5), Y(100)), 'reuse00\n东墙 x −67.9', fill=(60, 60, 60), font=F)
d.text((X(-43.6), Y(84)), '门架 000\n西端 x −44.0', fill=(60, 60, 60), font=F)
for o in R['overheadNearRoute']:
    xa, xb = o['x']; ya, yb = o['y']
    for k in range(int((xb - xa) * 2)):
        d.line([(X(xa + k * 0.5), Y(ya)), (X(min(xb, xa + k * 0.5 + 0.25)), Y(ya))], fill=(70, 70, 160), width=2); d.line([(X(xa + k * 0.5), Y(yb)), (X(min(xb, xa + k * 0.5 + 0.25)), Y(yb))], fill=(70, 70, 160), width=2)
    for k in range(int((yb - ya) * 2)):
        d.line([(X(xa), Y(ya + k * 0.5)), (X(xa), Y(min(yb, ya + k * 0.5 + 0.25)))], fill=(70, 70, 160), width=2); d.line([(X(xb), Y(ya + k * 0.5)), (X(xb), Y(min(yb, ya + k * 0.5 + 0.25)))], fill=(70, 70, 160), width=2)
    d.text((X(xa) + 6, Y(yb) + 6), '%s 架空（底 z %.2f，净高 %.2f m）' % (o['part'], o['bottomZ'], o['headroomAboveDeckM']), fill=(70, 70, 160), font=F)
B = R['bin']; (bx0, by0, _), (bx1, by1, _) = B['footprintSiteM']; d.rectangle([X(bx0), Y(by1), X(bx1), Y(by0)], outline=(200, 110, 0), width=3)
for skn in ('southSkid', 'northSkid'):
    (a0, b0_, _), (a1, b1_, _) = B['skids'][skn]; d.rectangle([X(a0), Y(b1_), X(a1), Y(b0_)], fill=(70, 70, 70))
(la, lb, _), (lc, ld, _) = B['chuteLegsBox']; d.rectangle([X(la), Y(ld), X(lc), Y(lb)], outline=(70, 70, 70), width=2)
d.line([(X(bx0), Y(by1 - 1)), (X(-60.5), Y(124.2))], fill=(200, 110, 0), width=1)
d.text((X(-77.5), Y(125.2)), 'MAIN706 接料箱 %.2f × %.2f m，壁顶高出甲板 %.2f m\n滑木 2 条沿 x（南侧被南滑木封住，叉口只朝东 / 西：0.15 × 1.9 m）\n导槽尾悬在箱上 0.49 m；导槽支腿在箱北 1.15 m' % (B['sizeM'][0], B['sizeM'][1], B['sizeM'][2]), fill=(160, 80, 0), font=FS)
P_ = np.load(MJ.replace('.json', '_path.npy')); pts = [(X(p[0]), Y(p[1])) for p in P_ if y0 <= p[1] <= y1]; d.line(pts, fill=(30, 120, 200), width=3)
rt = R['routeToBerthPad']; d.text((X(-58), Y(96)), '至泊位板边 %.1f m' % rt['lengthM'], fill=(30, 120, 200), font=F)
ln = R['straightSouthLane']; ya_, yb_ = ln['eastGapRangeY']
d.line([(X(bx1), Y(yb_)), (X(bx1), Y(ya_))], fill=(200, 30, 30), width=2); d.text((X(-46.5), Y(66.5)), '箱宽正南直推：东边距门架 %.2f m\n（y %.1f–%.1f）' % (ln['eastMinGapM'], ya_, yb_), fill=(200, 30, 30), font=FS)
NC = R['narrowestCrossSection']; yn = (NC['yRange'][0] + NC['yRange'][1]) / 2
d.line([(X(NC['xFrom']), Y(yn)), (X(NC['xTo']), Y(yn))], fill=(200, 30, 30), width=2); d.text((X(NC['xFrom']) + 4, Y(yn) + 4), '最窄处 %.1f m（reuse00 东墙至门架西端，y %.1f–%.1f）' % (NC['widthM'], *NC['yRange']), fill=(200, 30, 30), font=F)
fo = R['firstObstacleSouth']['nearest']; d.ellipse([X(fo['x']) - 6, Y(fo['y']) - 6, X(fo['x']) + 6, Y(fo['y']) + 6], outline=(200, 30, 30), width=3)
d.text((X(fo['x']) - 160, Y(fo['y']) + 8), '第一处障碍：泊位板 0.40 m 台阶，离箱前 %.2f m' % fo['distanceFromBinFrontM'], fill=(200, 30, 30), font=F)
rv = R['rover']; cx, cy = -52.0, 112.0; d.rectangle([X(cx - 1.245 / 2), Y(cy + 1.48 / 2), X(cx + 1.245 / 2), Y(cy - 1.48 / 2)], outline=(30, 120, 200), width=2)
d.rectangle([X(cx - 1.08 / 2), Y(cy + 1.18 / 2), X(cx + 1.08 / 2), Y(cy - 1.18 / 2)], fill=(170, 205, 235)); d.text((X(cx) - 70, Y(cy) + 14), '搬运车 1.245 × 1.48 m\n载货 1.08 × 1.18 × 1.32 m（同比例）', fill=(30, 120, 200), font=FS)
tx = L + int((x1 - x0) * sc) + 20; ty = T
TXT = ['结论', '1. 最近可用空地紧贴箱南沿：009 甲板 x −67.9…−44.0、y 60.0…119.9，', '   23.9 × 59.9 m，平整（−2.05），距箱 0 m。',
       '2. 最窄处：y 76.0–81.9，reuse00 东墙与门架 000 西端之间 23.9 m；', '   其上 reuse03 架空，净高 3.17 m（x −70.3…−46.2），', '   不受架空限制的通道只剩 x −46.2…−44.0 = 2.2 m。',
       '3. 第一处障碍：正南 59.97 m 处泊位板北立面，台阶 0.40 m，', '   现装无坡道。', '4. 搬运车带载通过最窄处：平面上可以（1.48 m 对 23.9 m；', '   载货高 1.32 m 对净高 3.17 m，车身高度未知）。',
       '   但车只在泊位板 / 舷梯上跑，下到甲板要过 0.40 m 台阶，', '   爬台能力无数据，列为缺口。', '5. 搬运车不能搬这只箱：箱 3.06 × 3.06 × 2.12 m，', '   是载货平面 7.3 倍；矿堆约 7.85 m³（按 1.6–2.0 t/m³', '   估 12.6–15.7 t，密度为假设）；无吊耳、叉孔朝南被',
       '   南滑木封住，只能从东 / 西插入 0.15 m 高缝。', '6. 箱与导槽同在一个显示网格里，要动箱须先拆成', '   独立件；几何上槽尾离箱沿 0.49 m，平移不碰；',
       '   3 块落料石悬在箱内，须归属或删去。', '7. 箱宽正南直推：东边距门架西端仅 0.40 m', '   （y 68.2–81.9），箱顶 2.12 m 过 reuse03 余 1.05 m。',
       '', '缺口（未在已读数据中）：搬运车额定载重、车身高、', '爬台能力；带载转弯不适用（车体不偏航）；', '矿石密度；甲板 009 是否有车。',
       '', '图例：深灰 = 现装件（甲板以上 0.05–2.55 m 带）；', '蓝虚线 = 带上方架空件；橙框 = 箱；黑 = 滑木；', '灰框 = 导槽支腿；绿 = 可用空地；蓝线 = 至泊位板路线。']
for t in TXT:
    d.text((tx, ty), t, fill=(150, 30, 20) if t[:2] in ('结论', '缺口') else (40, 40, 40), font=F if t[:2] not in ('结论',) else FB); ty += 24
Wd.save(OUTP); print('SHEET_OK', Wd.size)
