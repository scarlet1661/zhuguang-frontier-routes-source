# ART-WORLD-11 candidate-crew-link-p0 (Claude, MAIN617): cut-outs of the two CPU frames, numbers read from them, one design drawing.
# Plain Python + numpy + PIL; nothing is rendered here.
#   views/crew-link_crop-pair.png        the same rectangle of the two full frames, at the original size (top) and three times enlarged, before left / after right (no marks)
#   views/crew-link_corner-section.png   design drawing (annotated): section through the west end of the link at the corner of the body, and the plan with the tank saddle
#   data/frame-metrics.json              changed pixels of the two frames
# Usage: python n1_figure.py <package dir>
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
from n1_common import *
PK = sys.argv[1]; ME = jl(os.path.join(PK, 'data', 'measurements.json')); BR = jl(os.path.join(PK, 'data', 'build-report.json')); PAR = BR['parameters']
F17 = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 17); F14 = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 14); INK = (25, 25, 25); RED = (190, 30, 30); BLUE = (30, 90, 200); DARK = (45, 48, 54); BODY = (198, 202, 205)
fb = Image.open(os.path.join(PK, 'views', 'crew-link_berth-wide_before_720.png')).convert('RGB'); fa = Image.open(os.path.join(PK, 'views', 'crew-link_berth-wide_after_720.png')).convert('RGB'); assert fb.size == fa.size == (1280, 720)
RECT = (560, 150, 680, 260); Z = 3; w, h = RECT[2] - RECT[0], RECT[3] - RECT[1]; sheet = Image.new('RGB', (2 * w * Z + 12, h + 12 + h * Z), (255, 255, 255)); sheet.paste(fb.crop(RECT), (0, 0)); sheet.paste(fa.crop(RECT), (w * Z + 12, 0))
sheet.paste(fb.crop(RECT).resize((w * Z, h * Z), Image.LANCZOS), (0, h + 12)); sheet.paste(fa.crop(RECT).resize((w * Z, h * Z), Image.LANCZOS), (w * Z + 12, h + 12)); sheet.save(os.path.join(PK, 'views', 'crew-link_crop-pair.png'), optimize=True)
d = np.abs(np.asarray(fb, np.int16) - np.asarray(fa, np.int16)).max(2); ys, xs = np.where(d > 6); er = ME['screen']['engineeringRectOfTheExposedEndPx']; tb = ME['screen']['trialPartsBoxPx720']; tr = (int(tb[0][0]) - 2, int(tb[0][1]) - 2, int(tb[1][0]) + 3, int(tb[1][1]) + 3)
def reg(r): x = d[r[1]:r[3], r[0]:r[2]]; return {'rect': list(r), 'pixelCount': int(x.size), 'changedOver6': int((x > 6).sum()), 'changedOver12': int((x > 12).sum()), 'changedOver24': int((x > 24).sum()), 'max': float(x.max())}
MET = {'task': 'MAIN617', 'frames': {'before': 'views/crew-link_berth-wide_before_720.png (shared LOD2)', 'after': 'views/crew-link_berth-wide_after_720.png (visual mesh)'}, 'units': 'largest channel difference of the 8-bit CPU design frames (not the game)',
       'wholeFrame': {'changedOver6': int((d > 6).sum()), 'changedOver12': int((d > 12).sum()), 'changedOver24': int((d > 24).sum()), 'max': float(d.max()), 'boxOfChangesOver6': [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None},
       'engineeringRectOfTheExposedEnd': reg(tuple(er)), 'boxOfTheTrialParts': reg(tr), 'cropPair': {'file': 'views/crew-link_crop-pair.png', 'rectPx': list(RECT), 'rows': 'original size, then enlarged %d times' % Z}}
json.dump(MET, open(os.path.join(PK, 'data', 'frame-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
# ---------------------------------------------------------------- drawing: section looking west (north to the right) and plan (north up, east right)
SC = 26.0; W, H = 1660, 800; im = Image.new('RGB', (W, H), (250, 250, 248)); dr = ImageDraw.Draw(im); YX = lambda y: 60 + (y - 66.0) * SC; ZY = lambda z: 680 - (z + 3.0) * SC
dr.text((30, 12), '连廊 reuse03 西端与值班舱东南角：截面（左）与平面（右）', font=F17, fill=INK); dr.text((30, 38), '左：过墙线以西（x = -69）向西看的截面，右侧是舱体。右：俯视，上北右东。场地坐标，米。只读量测，未改任何资源。', font=F14, fill=INK)
dr.rectangle([YX(WALL_Y), ZY(17.85), YX(84.0), ZY(-2.15)], fill=BODY, outline=INK); dr.line([YX(66.0), ZY(DECK_TOP), YX(84.0), ZY(DECK_TOP)], fill=(110, 110, 110), width=2); dr.text((YX(66.0) + 4, ZY(DECK_TOP) + 4), '甲板顶面 z %.2f' % DECK_TOP, font=F14, fill=INK); dr.text((YX(77.2), ZY(16.8)), '值班舱舱体（y ≥ 76）', font=F14, fill=INK); dr.text((YX(WALL_Y) - 150, ZY(16.8)), '南端壁外侧（露天）', font=F14, fill=INK)
ch = {'top': (76.0, 10.243), 'bottom': (76.0, 1.757), 'south': (71.757, 6.0), 'north': (80.243, 6.0)}
for a, b in (('top', 'south'), ('south', 'bottom'), ('bottom', 'north'), ('north', 'top')): dr.line([YX(ch[a][0]), ZY(ch[a][1]), YX(ch[b][0]), ZY(ch[b][1])], fill=DARK, width=int(0.68 * SC * 0.7))
for k, (y, z) in ch.items(): r = 0.495; dr.polygon([(YX(y - r), ZY(z)), (YX(y), ZY(z + r)), (YX(y + r), ZY(z)), (YX(y), ZY(z - r))], fill=DARK)
oct_ = [(76.0 + 2.2 * math.cos(math.radians(a)), 6.0 + 2.2 * math.sin(math.radians(a))) for a in range(0, 360, 45)]; dr.polygon([(YX(y), ZY(z)) for y, z in oct_], outline=(120, 124, 130), fill=None); dr.line([(YX(y), ZY(z)) for y, z in oct_ + oct_[:1]], fill=(120, 124, 130), width=3)
dr.line([YX(WALL_Y), ZY(17.85), YX(WALL_Y), ZY(-2.15)], fill=RED, width=2)
J = ME['joint']['summary']; lab = lambda y, z, s, col=INK, dx=0, dy=0: dr.text((YX(y) + dx, ZY(z) + dy), s, font=F14, fill=col)
lab(80.9, 6.0, '北弦：进东墙，有真实承托', dx=4, dy=-9); lab(76.0, 10.9, '上弦：压在转角棱线上', dx=-70, dy=-26); lab(76.0, 1.2, '下弦：压在转角棱线上', dx=-70, dy=10); lab(66.2, 6.0, '南弦：悬空', RED, dy=-78); lab(66.2, 6.0, '离南端壁 %.2f m，高出甲板 %.2f m' % (WALL_Y - 72.252, 5.505 - DECK_TOP), RED, dy=-56)
lab(74.0, 6.0, '通道筒', (90, 94, 100), dx=10, dy=-9); dr.text((30, H - 96), '截面里南半边（红线以左）的两根环杆、南弦和通道筒南半都在舱体之外，沿南端壁外侧向西悬出 2.0–2.34 m。', font=F14, fill=INK)
dr.text((30, H - 72), '上、下弦各有一半杆宽（0.50 m）嵌在舱体里；真正进墙的只有北弦和北半边的环杆。', font=F14, fill=INK)
# plan
PS = 17.0; PX = lambda x: 900 + (x + 92.0) * PS; PY = lambda y: 600 - (y - 62.0) * PS; cl = ME['clearance']; bx = lambda b, **kw: dr.rectangle([PX(b[0][0]), PY(b[1][1]), PX(b[1][0]), PY(b[0][1])], **kw)
dr.rectangle([PX(-92.0), PY(88.0), PX(WALL_X), PY(WALL_Y)], fill=BODY, outline=INK); bx(cl['tankSaddleCandidate']['tankBoxSiteM'], fill=(215, 150, 145), outline=(176, 40, 34)); bx(cl['tankSaddleCandidate']['saddleAndPadBoxSiteM'], fill=(96, 100, 108), outline=INK)
L = ME['link']['boxSiteM']; dr.rectangle([PX(L[0][0]), PY(L[1][1]), PX(-58.0), PY(L[0][1])], fill=(120, 124, 130), outline=INK); dr.rectangle([PX(L[0][0]), PY(WALL_Y), PX(WALL_X), PY(L[0][1])], outline=RED, width=3)
tp = ME['trial']['addedPartBoxSiteM']; dr.rectangle([PX(tp[0][0]), PY(tp[1][1]), PX(tp[1][0]), PY(tp[0][1])], outline=BLUE, width=2)
dr.text((PX(-91.5), PY(86.5)), '值班舱舱体', font=F14, fill=INK); dr.text((PX(-89.0), PY(65.2)), '储罐（MAIN616 候选）', font=F14, fill=INK); dr.text((PX(-88.8), PY(75.6)), '鞍座', font=F14, fill=(240, 240, 240)); dr.text((PX(-66.5), PY(83.0)), '连廊 reuse03（向东延伸）', font=F14, fill=INK)
dr.text((PX(-73.5), PY(70.6)), '悬出半边', font=F14, fill=RED); dr.text((PX(-67.0), PY(79.4)), '新过渡框范围', font=F14, fill=BLUE)
xa, xb = cl['tankSaddleCandidate']['saddleAndPadBoxSiteM'][1][0], L[0][0]; dr.line([PX(xa), PY(73.5), PX(xb), PY(73.5)], fill=INK, width=1); dr.text((PX(xa) + 6, PY(73.5) - 20), '%.2f m' % cl['linkWestEndToTheSaddleAlongXM'], font=F14, fill=INK)
for k, s in enumerate(('连廊西端到鞍座 %.2f m，到储罐 %.2f m；新过渡框到鞍座 %.2f m，互不干涉。' % (cl['linkWestEndToTheSaddleAlongXM'], cl['linkWestEndToTheTankAlongXM'], cl['trialFrameToTheSaddleAlongXM']), '红框＝越过东南角悬在外面的半边（宽 4.74 m，伸出 2.34 m）。蓝框＝新过渡框所在位置，全部在东墙一侧。',
                       '设计图，可带标注。比例：截面 1 m = %d px，平面 1 m = %d px。' % (SC, PS))): dr.text((900, H - 96 + 24 * k), s, font=F14, fill=INK)
im.save(os.path.join(PK, 'views', 'crew-link_corner-section.png'), optimize=True); print('N1_FIGURE', json.dumps({k: MET[k] for k in ('wholeFrame', 'engineeringRectOfTheExposedEnd', 'boxOfTheTrialParts')}))
