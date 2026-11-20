# MAIN706 (Claude): review sheet (annotated, review only): native 1:1 and x5 before / after crops of the same-camera 720p frames, and the backup
# section x = -46 m through the upper lip, the chute tail and the heap in the bin, with heights. Usage:
# python s2_sheet.py <site.npz> <before png> <after png> <mesh.npz> <build.json> <params.json> <out png>
import sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
NPZ, BEF, AFT, MZ, BJ, PJ, OUTP = sys.argv[1:8]
S = np.load(NPZ); M = np.load(MZ); NEW, GRP = M['NEW'], M['GRP'].astype(str); R = json.load(open(BJ)); P = json.load(open(PJ)); B = P['bin']
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 15); FB = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 20); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 13)
b = Image.open(BEF).convert('RGB'); a = Image.open(AFT).convert('RGB'); box = (335, 180, 435, 255)
Wd = Image.new('RGB', (1500, 1560), (248, 248, 245)); d = ImageDraw.Draw(Wd)
d.text((24, 14), 'MAIN706 · 004 第一层南缘重力导槽 + 敞口接料箱 · 泊位 berth-wide 同机位 720p（审阅页，可标注；玩家图见 views/*_720.png）', fill=(20, 20, 20), font=FB)
cb, ca = b.crop(box), a.crop(box); w, h = cb.size
d.text((24, 50), '原大 1:1（前 / 后）', fill=(40, 40, 40), font=F); Wd.paste(cb, (24, 74)); Wd.paste(ca, (24 + w + 10, 74))
d.text((260, 50), '放大 ×5 最近邻（前 / 后）', fill=(40, 40, 40), font=F); Wd.paste(cb.resize((w * 5, h * 5), Image.NEAREST), (260, 74)); Wd.paste(ca.resize((w * 5, h * 5), Image.NEAREST), (260 + w * 5 + 14, 74))
T = ['判定：交私有显示件。原大下黄色槽帮从岩边斜下约 30 px，槽内有深色矿带，槽尾落在一只黄色矮前沿的箱子上方，箱内露出灰色矿堆；能读出"岩边→斜槽→箱"的交接。',
     '  弱点：单块矿石只有 1–2 px，读成槽内深色条和箱内灰堆，不能分出单块；落料段 3 块只有零星像素。光照为同帧拟合（南侧灯 + 补光），以工程实拍为准。',
     '几何：槽长 %.2f m、坡度 %.1f°、内宽 %.1f m、帮高 %.1f m；上唇压在台面 z 6.0（底板嵌 1 cm），槽底在台缘上方 6 cm、离台面立面 2 cm 越过，不入岩。' % (R['chuteLenM'], R['chuteSlopeDeg'], P['chuteInnerW'], P['wallH']),
     '  箱 %.1f × %.1f m，底放 009 甲板（滑木嵌 2 cm），后壁顶 %.2f、朝泊位前壁顶 %.2f m（比箱底高 0.75 m），矿堆顶 %.2f m；槽尾 z %.2f 在箱内上方。' % (B['x'][1] - B['x'][0], B['y'][1] - B['y'][0], B['backTop'], B['frontTop'], B['heap']['crest'][2], P['floorTopEnd'][1]),
     '检查：与现装场景的三角相交只有设计接触（支腿 / 滑木入 009、唇板 / 台面矿块入 004），无其他穿插；FBX 自身绕序一致、共面重叠 0。',
     '投影：变亮 > 20 的像素 %d，> 8 的 %d；新件覆盖约 %.0f px（720p）。' % (R['changedPx>20'], R['changedPx>8'], R['coveredPx_equiv'])]
yy = 74 + h * 5 + 18
for t in T:
    d.text((24, yy), t, fill=(150, 30, 20) if t.startswith(('判定', '检查')) else (40, 40, 40), font=F); yy += 26
# section x = -46
x0s = -46.0; y0, y1, z0, z1 = 117.5, 129.0, -3.0, 7.5; sc = 70; ox, oy = 60, yy + 40
Y = lambda y: ox + (y1 - y) * sc; Z = lambda z: oy + (z1 - z) * sc                 # south (camera side) to the right
def slice_x(Tr, xv):
    segs = []
    for t in Tr:
        s = t[:, 0] - xv; pts = []
        for i in range(3):
            p, q = t[i], t[(i + 1) % 3]; sp, sq = s[i], s[(i + 1) % 3]
            if sp == 0: pts.append(p)
            if sp * sq < 0: pts.append(p + (q - p) * (sp / (sp - sq)))
        if len(pts) >= 2: segs.append((pts[0], pts[1]))
    return segs
d.text((ox, oy - 30), '备用剖面 x = −46.0 m（站点米，左 = 北 / 岩体，右 = 南 / 泊位相机侧；1 格 = 1 m）', fill=(40, 40, 40), font=F)
for yv in range(118, 130): d.line([(Y(yv), Z(z1)), (Y(yv), Z(z0))], fill=(228, 228, 222)); d.text((Y(yv) - 14, Z(z0) + 4), str(yv), fill=(110, 110, 110), font=FS)
for zv in range(-3, 8): d.line([(Y(y1), Z(zv)), (Y(y0), Z(zv))], fill=(228, 228, 222)); d.text((Y(y1) - 30, Z(zv) - 8), str(zv), fill=(110, 110, 110), font=FS)
d.polygon([(Y(126), Z(6)), (Y(129), Z(6)), (Y(129), Z(-2.19)), (Y(126), Z(-2.19))], fill=(205, 200, 190)); d.text((Y(128.6), Z(5.6)), '004 第一层', fill=(80, 70, 60), font=FS)
d.polygon([(Y(129), Z(-2.05)), (Y(117.5), Z(-2.05)), (Y(117.5), Z(-2.6)), (Y(129), Z(-2.6))], fill=(215, 220, 225)); d.text((Y(119.5), Z(-2.2)), '009 甲板顶 −2.05', fill=(70, 80, 90), font=FS)
col = {'chuteFloor': (110, 110, 110), 'chuteWall': (210, 150, 30), 'chuteTailLip': (110, 110, 110), 'lipPlate': (110, 110, 110), 'binWall': (210, 150, 30), 'binFloor': (210, 150, 30), 'binRim': (110, 110, 110),
       'legs': (60, 60, 60), 'skids': (60, 60, 60), 'heap': (90, 80, 70), 'oreChute': (90, 80, 70), 'oreStream': (90, 80, 70), 'oreBench': (90, 80, 70)}
for gname, c in col.items():
    for p, q in slice_x(NEW[GRP == gname], x0s): d.line([(Y(p[1]), Z(p[2])), (Y(q[1]), Z(q[2]))], fill=c, width=3)
# side walls are at x +-0.7..0.8: draw their outline (projected) dashed for context
for p, q in slice_x(NEW[GRP == 'chuteWall'], x0s - 0.75): d.line([(Y(p[1]), Z(p[2])), (Y(q[1]), Z(q[2]))], fill=(230, 190, 110), width=1)
for p, q in slice_x(NEW[GRP == 'binWall'], x0s - 1.42): d.line([(Y(p[1]), Z(p[2])), (Y(q[1]), Z(q[2]))], fill=(230, 190, 110), width=1)
lab = [((126.0, 6.0), '上唇 z 6.00（台缘 y 126）'), (tuple(P['floorTopEnd']), '槽尾底板顶 z %.2f' % P['floorTopEnd'][1]), ((B['heap']['crest'][1], B['heap']['crest'][2]), '堆顶 z %.2f' % B['heap']['crest'][2]),
       ((B['y'][1], B['backTop']), '后壁顶 %.2f' % B['backTop']), ((B['y'][0], B['frontTop']), '前壁顶 %.2f' % B['frontTop']), ((B['y'][0], -1.80), '箱底面 −1.80')]
for (yv, zv), t in lab:
    d.ellipse([Y(yv) - 4, Z(zv) - 4, Y(yv) + 4, Z(zv) + 4], outline=(180, 30, 30), width=2); d.text((Y(yv) + 8, Z(zv) - 18), t, fill=(180, 30, 30), font=FS)
d.text((ox, oy + (z1 - z0) * sc + 30), '图例：黄 = MineShell 槽帮 / 箱壁（细线 = 侧壁外形）；灰 = MineFrame 耐磨底板 / 唇板 / 围沿；深灰 = 支腿与滑木；褐 = RockLoose 矿料；米色 = 现装岩体与甲板。', fill=(40, 40, 40), font=F)
Wd.save(OUTP); print('SHEET_OK')
