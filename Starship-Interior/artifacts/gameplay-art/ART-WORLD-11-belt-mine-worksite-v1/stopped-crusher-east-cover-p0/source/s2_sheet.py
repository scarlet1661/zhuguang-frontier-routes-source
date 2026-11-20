# MAIN704 (Claude): review sheet (annotated, review only) of the same-camera same-exposure 720p before / after at native size and x4, plus the
# backup clearance section along the removal direction (+x) through the handle (y = cover north edge - 0.35) and through the nearest point.
# Usage: python s2_sheet.py <site.npz> <before png> <after png> <cover.npz> <cover.json> <out dir>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
NPZ, BEF, AFT, CNZ, CJ, OUT = sys.argv[1:7]; os.makedirs(OUT, exist_ok=True)
S = np.load(NPZ); CR = S['002'].astype(float); C = np.load(CNZ); NEW, GRP = C['NEW'], C['GRP']; R = json.load(open(CJ)); P = R['params']
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 15); FB = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 20); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 13)
b = Image.open(BEF).convert('RGB'); a = Image.open(AFT).convert('RGB'); box = (70, 85, 160, 245)
W = Image.new('RGB', (1500, 1720), (248, 248, 245)); d = ImageDraw.Draw(W)
d.text((24, 14), 'MAIN704 · 破碎机 002 东面检修盖 · 泊位 berth-wide 同机位同曝光 720p（审阅页，可标注；玩家图见 views/*_720.png）', fill=(20, 20, 20), font=FB)
cb, ca = b.crop(box), a.crop(box); w, h = cb.size
d.text((24, 52), '原大 1:1（前 / 后）', fill=(40, 40, 40), font=F); W.paste(cb, (24, 76)); W.paste(ca, (24 + w + 12, 76))
d.text((260, 52), '放大 ×4 最近邻（前 / 后）', fill=(40, 40, 40), font=F); W.paste(cb.resize((w * 4, h * 4), Image.NEAREST), (260, 76)); W.paste(ca.resize((w * 4, h * 4), Image.NEAREST), (260 + w * 4 + 16, 76))
T = ['判定：不交私有显示件。盖板在原大只读成约 1 px 的暗色矩形描线（变暗 > 20 的像素 %d，> 8 的 %d），0.10 m 内凹厚度与 +X 抽出方向都看不出。' % (R['changedPx>20'], R['changedPx>8']),
     '试件：工程量测框 X = 12.5、Y %.1f–%.1f、Z %.1f–%.1f m；周边缝 %.2f m、深 %.2f m，盖面内凹 %.2f m，顶边两吊耳槽、北边一根把手（开启侧），全部在 x ≤ 12.5 的原箱体内。' % (*P['coverY'], *P['coverZ'], P['slotM'], P['slotDepthM'], P['plateInsetM']),
     '光照：本处没有星光直射（原星光方向被洞体挡住），按原图拟合为破碎机南侧约 (6.75, 97.5, 20.75) m 的点灯加一路补光，r² 0.84；东面只受补光，朝上的缝底更暗。',
     '视角：东面与视线成 67°，沿 Y 仅 2.49 px/m、沿 Z 5.82 px/m；0.30 m 缝宽只有 0.7–1.7 px，0.10 m 台阶不足 1 px。',
     '备用 · 沿拆卸方向净空：盖面沿 +X 到东缓冲仓（002 东仓壁，24 边形）最近 %.3f m，位于 Y %.2f、Z %.2f；187 个取样全部先碰东仓，无其他构件。' % (R['removalPlusX']['minClearM'], *R['removalPlusX']['atYZ']),
     '  盖板厚 0.35 m（x 12.05–12.40），先沿 +X 抽出 0.45 m 离开缝口，再下放；抽出后与东仓壁仍余约 1.6 m。']
yy = 76 + h * 4 + 20
for t in T:
    d.text((24, yy), t, fill=(150, 30, 20) if t.startswith(('判定', '备用')) else (40, 40, 40), font=F); yy += 26
# section y = const: slice triangles (crusher + cover) with the plane, x 11.0..15.5, z 11..21
def slice_y(T, y0):
    segs = []
    for t in T:
        s = t[:, 1] - y0; pts = []
        for i in range(3):
            p, q = t[i], t[(i + 1) % 3]; sp, sq = s[i], s[(i + 1) % 3]
            if sp == 0: pts.append(p)
            if sp * sq < 0: pts.append(p + (q - p) * (sp / (sp - sq)))
        if len(pts) >= 2:
            c = clipseg(pts[0], pts[1])
            if c: segs.append(c)
    return segs
def clipseg(p, q):
    """Liang-Barsky clip of the x-z segment to the section window"""
    t0, t1 = 0.0, 1.0; dx, dz = q[0] - p[0], q[2] - p[2]
    for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dz, p[2] - z0), (dz, z1 - p[2])):
        if pp == 0:
            if qq < 0: return None
            continue
        r = qq / pp
        if pp < 0: t0 = max(t0, r)
        else: t1 = min(t1, r)
        if t0 > t1: return None
    return p + (q - p) * t0, p + (q - p) * t1
base_no_east = np.delete(CR, list(range(146, 156)), axis=0)
x0, x1, z0, z1 = 11.3, 15.3, 11.6, 20.4; sc = 80; ox, oy = 44, yy + 30
for k, y0 in enumerate((P['coverY'][1] - 0.35, R['removalPlusX']['atYZ'][0])):                               # through the handle; through the nearest point
    gx = ox + k * 520; d.text((gx, oy - 26), '剖面 Y = %.2f m（沿拆卸方向 +X，站点米；1 格 = 0.5 m）' % y0, fill=(40, 40, 40), font=F)
    X = lambda x: gx + (x - x0) * sc; Z = lambda z: oy + (z1 - z) * sc
    for xv in np.arange(11.5, 15.3, 0.5):
        d.line([(X(xv), Z(z1)), (X(xv), Z(z0))], fill=(225, 225, 220))
        if abs(xv - round(xv)) < 1e-9 or abs(xv - 12.5) < 1e-9 or abs(xv - 14.5) < 1e-9: d.text((X(xv) - 14, Z(z0) + 4), '%.1f' % xv, fill=(110, 110, 110), font=FS)
    for zv in np.arange(12.0, 20.5, 1.0): d.line([(X(x0), Z(zv)), (X(x1), Z(zv))], fill=(225, 225, 220)); d.text((X(x0) - 4, Z(zv) - 8), '%.0f' % zv, fill=(110, 110, 110), font=FS)
    for p, q in slice_y(base_no_east, y0):
        d.line([(X(p[0]), Z(p[2])), (X(q[0]), Z(q[2]))], fill=(120, 90, 20), width=3)
    for g, col in (('face', (120, 90, 20)), ('slot', (60, 60, 60)), ('edge', (30, 60, 160)), ('plate', (30, 60, 160)), ('lug', (30, 60, 160)), ('handle', (200, 60, 30))):
        for p, q in slice_y(NEW[GRP == g], y0): d.line([(X(p[0]), Z(p[2])), (X(q[0]), Z(q[2]))], fill=col, width=3)
    cy = (P['coverZ'][0] + P['coverZ'][1]) / 2
    d.line([(X(12.4), Z(cy)), (X(12.4 + 0.45), Z(cy))], fill=(30, 140, 60), width=3); d.text((X(12.45), Z(cy) - 22), '抽出 0.45 m', fill=(30, 140, 60), font=FS)
    d.text((gx + 4, Z(z1) + 4), '箱体东面 x = 12.5（虚线外不得突出）', fill=(120, 90, 20), font=FS)
    for zz in np.arange(z0, z1, 0.3): d.line([(X(12.5), Z(zz)), (X(12.5), Z(zz + 0.15))], fill=(150, 150, 150))
d.text((ox, oy + (z1 - z0) * sc + 30), '图例：棕 = 现装箱体 / 东仓壁；灰 = 缝壁与缝底；蓝 = 盖板与吊耳槽；红 = 把手（开启侧）；绿 = 抽出行程。', fill=(40, 40, 40), font=F)
W.save(os.path.join(OUT, 'review-sheet.png')); print('SHEET_OK')
