# ART-WORLD-11 candidate-crew-module-p0 (Claude, MAIN616): cut-outs of the two CPU frames, numbers read from them, and two design drawings.
# Plain Python + numpy + PIL; nothing is rendered here.
#   views/crew-module_crop-pair_3x.png     the same rectangle of the two full frames, three times enlarged, before left / after right (no marks)
#   views/crew-module_tank-section.png     design drawing (annotated): side section of the port tank with the new head, saddle and mount pad
#   views/crew-module_access-plan.png      design drawing (annotated), READ ONLY backup: plan of the module, the port tank and the dark link (reuse03)
#   data/frame-metrics.json                changed pixels of the two frames in the rectangles the engineering read-back used
# Usage: python m1_figure.py <package dir>
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
from m1_common import *
PK = sys.argv[1]; BR = jl(os.path.join(PK, 'data', 'build-report.json')); CH = jl(os.path.join(PK, 'data', 'check-report.json')); PAR = BR['parameters']; assert CH['candidate']['sha256'] == BR['candidate']['sha256'] == sha(os.path.join(PK, BR['candidate']['fbx']))
F17 = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 17); F14 = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 14); INK = (25, 25, 25); COL = {'hull': (150, 156, 160), 'dark': (40, 44, 50), 'red': (176, 40, 34), 'old': (70, 90, 210), 'body': (198, 202, 205)}
fb = Image.open(os.path.join(PK, 'views', 'crew-module_berth-wide_before_720.png')).convert('RGB'); fa = Image.open(os.path.join(PK, 'views', 'crew-module_berth-wide_after_720.png')).convert('RGB'); assert fb.size == fa.size == (1280, 720)
RECT = (580, 120, 740, 260); Z = 3; cb, ca = (x.crop(RECT).resize((Z * (RECT[2] - RECT[0]), Z * (RECT[3] - RECT[1])), Image.LANCZOS) for x in (fb, fa)); pair = Image.new('RGB', (cb.width * 2 + 12, cb.height), (255, 255, 255)); pair.paste(cb, (0, 0)); pair.paste(ca, (cb.width + 12, 0)); pair.save(os.path.join(PK, 'views', 'crew-module_crop-pair_3x.png'), optimize=True)
a_, b_ = np.asarray(fb, np.int16), np.asarray(fa, np.int16); d = np.abs(a_ - b_).max(2)
def reg(r): x = d[r[1]:r[3], r[0]:r[2]]; return {'rect': list(r), 'pixelCount': int(x.size), 'changedOver6': int((x > 6).sum()), 'changedOver12': int((x > 12).sum()), 'changedOver24': int((x > 24).sum()), 'max': float(x.max())}
MR, TR = (543, 82, 722, 247), (654, 160, 725, 236); out = d.copy(); out[MR[1]:MR[3], MR[0]:MR[2]] = 0; VCP = os.path.join(EV, 'CutFace616', 'service-lod', 'verified-comparison.json'); vc = jl(VCP)['regions']
MET = {'task': 'MAIN616', 'frames': {'before': 'views/crew-module_berth-wide_before_720.png (shared LOD0)', 'after': 'views/crew-module_berth-wide_after_720.png (candidate)'}, 'units': 'largest channel difference of the 8-bit CPU design frames (not the game)', 'wholeModuleRect': reg(MR), 'tankEndRect': reg(TR),
       'outsideTheWholeModuleRect': {'changedOver6': int((out > 6).sum()), 'changedOver12': int((out > 12).sum()), 'max': float(out.max())},
       'forScaleEngineeringReadBack': {'source': rel(VCP), 'sha256': sha(VCP), 'what': 'real client, lowest level (LOD2) against highest level (LOD0) of the shared mesh, same rectangles', 'module': vc['module'], 'redTank': vc['redTank']}, 'cropPair': {'file': 'views/crew-module_crop-pair_3x.png', 'rectPx': list(RECT), 'enlarged': Z}}
json.dump(MET, open(os.path.join(PK, 'data', 'frame-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
# ---------------------------------------------------------------- side section through the tank axis (x 87 .. 99.6 to the right, z 30.4 .. 48 up)
SCL = 56.0; W, H = int(12.6 * SCL) + 400, int(17.6 * SCL) + 150; im = Image.new('RGB', (W, H), (250, 250, 248)); dr = ImageDraw.Draw(im); X = lambda x: 40 + (x - 87.0) * SCL; Y = lambda z: 76 + (48.0 - z) * SCL
dr.text((30, 12), '左侧储罐（tank_port）竖剖面：朝泊位的一端在左，舱体端壁在右', font=F17, fill=INK); dr.text((30, 38), '粗线＝候选新做的面；细蓝线＝共享件 LOD0 原有并照抄的外形；蓝色虚线＝被换掉的平端面', font=F14, fill=INK)
hd = PAR['head']; dep = hd['baseX'] - PAR['headApexX']; hb = hd['baseRadiusM']; fbx_ = PAR['firstBand']; sd = PAR['saddle']; mp = PAR['mountPad']; zt = AXIS_Z - sd['wallRadiusM'] * math.sin(math.radians(sd['cheekAngleDeg']))
def poly(pts, col, wd=5): dr.line([(X(x), Y(z)) for x, z in pts], fill=col, width=wd, joint='curve')
def both(pts, col, wd): poly([(x, AXIS_Z + r) for x, r in pts], col, wd); poly([(x, AXIS_Z - r) for x, r in pts], col, wd)
dr.rectangle([X(98.0), Y(48.0), X(99.6), Y(30.4)], fill=COL['body']); dr.line([(X(87), Y(AXIS_Z)), (X(99.6), Y(AXIS_Z))], fill=(150, 150, 150), width=1)
both([(89.6, 7.25), (90.2, 7.25), (90.2, 7.0), (93.8, 7.0), (93.8, 7.25), (94.4, 7.25), (94.4, 7.0), (95.4, 7.0), (96.0, 5.5), (96.0, 1.5), (98.0, 1.5)], COL['old'], 1)
for sgn in (1, -1):
    old = [(88.0, 0.0), (88.0, 5.5), (88.6, 7.0), (89.6, 7.0), (89.6, 7.25)]
    for (xa, ra), (xb, rb) in zip(old[:-1], old[1:]):
        for k in range(8):
            if k % 2 == 0: dr.line([(X(xa + (xb - xa) * k / 8), Y(AXIS_Z + sgn * (ra + (rb - ra) * k / 8))), (X(xa + (xb - xa) * (k + 1) / 8), Y(AXIS_Z + sgn * (ra + (rb - ra) * (k + 1) / 8)))], fill=COL['old'], width=1)
both([(hd['baseX'] - dep * math.cos(t), hb * math.sin(t)) for t in np.linspace(0, math.pi / 2, 30)], COL['red'], 5); both([(fbx_['frontX'], hb), (fbx_['frontX'], fbx_['radiusM'])], COL['dark'], 5)
dr.polygon([(X(sd['frontX']), Y(AXIS_Z - 7.0)), (X(mp['x'][0]), Y(AXIS_Z - 7.0)), (X(mp['x'][0]), Y(sd['bottomZ'])), (X(sd['frontX']), Y(sd['bottomZ']))], fill=(96, 100, 108)); poly([(sd['frontX'], AXIS_Z - 7.0), (sd['frontX'], sd['bottomZ']), (mp['x'][0], sd['bottomZ'])], COL['dark'], 5)
poly([(sd['topFromX'], zt), (mp['x'][0], zt)], COL['dark'], 3); dr.rectangle([X(mp['x'][0]), Y(mp['z'][1]), X(mp['x'][1]), Y(mp['z'][0])], fill=COL['hull'], outline=INK)
def lab(x, z, s, dx=0, dy=0): dr.text((X(x) + dx, Y(z) + dy), s, font=F14, fill=INK)
lab(88.1, AXIS_Z + 3.4, '浅弧封头', 22, 0); lab(88.1, AXIS_Z + 2.6, '半椭圆，深 %.1f m' % dep, 22, 0); lab(89.0, AXIS_Z + 8.0, '第一道箍：前端面收进到封头（唇宽 %.2f m）' % (fbx_['radiusM'] - hb), -60, 0); lab(90.6, AXIS_Z + 5.8, '罐壁和两道箍带照抄 LOD0', 0, 0)
lab(sd['frontX'], sd['bottomZ'], '鞍座：前端面贴罐壁，两片侧板，底板，', -250, 10); lab(sd['frontX'], sd['bottomZ'], '后段顶板（细线）；侧板顶在罐壁 −%.0f° 棱线上' % sd['cheekAngleDeg'], -250, 30); lab(98.15, 34.3, '安装垫'); lab(98.15, 44.0, '舱体端壁'); lab(96.2, AXIS_Z + 1.5, '原接管（照抄）', 0, -22)
for k, (c, s) in enumerate(((COL['red'], 'MI_W02_SignalRed'), (COL['hull'], 'MI_AGP006_HullPanel'), (COL['dark'], 'MI_AGP006_StructureDark'))): dr.rectangle([X(100.0), 110 + 30 * k, X(100.0) + 26, 126 + 30 * k], fill=c); dr.text((X(100.0) + 36, 107 + 30 * k), s, font=F14, fill=INK)
dr.text((30, H - 58), '封头在 LOD0 储罐包络内（半径 7.25 m，不过原端面 x = 88）；鞍座和安装垫在罐体下方、罐宽之内；整件包围盒、轴心、旋转与四个槽名不变。', font=F14, fill=INK); dr.text((30, H - 34), '设计图，比例 1 m = %d px。' % SCL, font=F14, fill=INK)
im.save(os.path.join(PK, 'views', 'crew-module_tank-section.png'), optimize=True)
# ---------------------------------------------------------------- READ ONLY backup: plan of module, tank and link in site metres (north up, east right)
AC = CH['access']; SP = 9.0; x0, x1, y0, y1 = -100.0, -40.0, 60.0, 126.0; W2, H2 = int((x1 - x0) * SP) + 140, int((y1 - y0) * SP) + 190; im = Image.new('RGB', (W2, H2), (250, 250, 248)); dr = ImageDraw.Draw(im); PX = lambda x: 30 + (x - x0) * SP; PY = lambda y: 96 + (y1 - y) * SP
box = lambda b, **kw: dr.rectangle([PX(b[0][0]), PY(b[1][1]), PX(b[1][0]), PY(b[0][1])], **kw)
dr.text((20, 12), '备用项（只读）：值班舱、左侧储罐与黑色连廊 reuse03 的平面关系', font=F17, fill=INK); dr.text((20, 38), '场地坐标（m），上北右东；泊位机位在右下方向', font=F14, fill=INK); dr.text((20, 60), '连廊西端一半接在东壁上，另一半越过东南角悬在外面', font=F14, fill=(170, 30, 30))
box(AC['moduleBodyBoxSiteM'], fill=COL['body'], outline=INK); n = AC['tankBoxSiteM']; box(n, fill=(215, 150, 145), outline=COL['red']); L = AC['linkBoxSiteM']; box(L, fill=(120, 124, 130), outline=INK); hf = AC['linkRow']['elements']['link_hatch_frame']['boxSiteM']; box(hf, fill=(30, 90, 200), outline=(30, 90, 200))
ex, ey = AC['bodyEastWallX'], AC['bodySouthEndWallY']; w = AC['linkWestEndSiteM']; dr.rectangle([PX(w['x']), PY(ey), PX(ex), PY(w['y'][0])], outline=(200, 30, 30), width=3); dr.ellipse([PX(ex) - 5, PY(ey) - 5, PX(ex) + 5, PY(ey) + 5], fill=(200, 30, 30))
dr.text((PX(-94), PY(100)), '值班舱舱体', font=F14, fill=INK); dr.text((PX(n[0][0]) + 4, PY(n[0][1]) + 4), '左侧储罐', font=F14, fill=INK); dr.text((PX(-66), PY(L[1][1]) - 22), '黑色连廊 reuse03', font=F14, fill=INK); dr.text((PX(hf[1][0]) + 6, PY(hf[1][1]) + 2), '舱口框', font=F14, fill=(30, 90, 200)); dr.text((PX(hf[1][0]) + 6, PY(hf[1][1]) + 20), '（在东端）', font=F14, fill=(30, 90, 200))
dr.text((PX(ex) + 8, PY(ey) + 6), '东南角 (%.0f, %.0f)' % (ex, ey), font=F14, fill=(170, 30, 30)); m = AC['measured']
for k, s in enumerate(('连廊西端宽 %.2f m，伸过东壁线 %.2f m' % (m['widthOfTheLinkEndM'], m['linkEndPassesTheEastWallByM']), '其中接到东壁的 %.2f m；越过东南角、悬在外面的 %.2f m（红框）' % (m['partOfThatWidthThatMeetsTheEastWallM'], m['partThatPassesTheSouthEastCornerIntoTheOpenM']),
                       '红框到储罐还有 %.2f m 净空；连廊底面高出甲板顶面 %.2f m' % (m['clearFromThatPartToTheTankM'], m['linkUndersideAboveTheDeckTopM']), '值班舱各档网格里没有门或舱口件；连廊的 link_hatch_frame 在它的东端。只读记录，未改任何资源。')): dr.text((20, H2 - 92 + 21 * k), s, font=F14, fill=INK)
cam = berth_camera(); c = np.array([ex, ey]); v = cam['eye'][:2] - c; v = v / np.linalg.norm(v); p1 = c + v * 9; p2 = c + v * 20; dr.line([PX(p2[0]), PY(p2[1]), PX(p1[0]), PY(p1[1])], fill=(30, 90, 200), width=2); dr.text((PX(p2[0]) - 30, PY(p2[1]) + 2), '泊位机位方向', font=F14, fill=(30, 90, 200))
im.save(os.path.join(PK, 'views', 'crew-module_access-plan.png'), optimize=True)
print('M1_FIGURE', json.dumps({k: MET[k] for k in ('wholeModuleRect', 'tankEndRect', 'outsideTheWholeModuleRect')}))
