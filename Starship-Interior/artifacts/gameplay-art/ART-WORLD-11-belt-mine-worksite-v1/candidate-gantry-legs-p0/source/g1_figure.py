# ART-WORLD-11 candidate-gantry-legs-p0 (Claude, MAIN618): cut-outs of the CPU frames, numbers read from them, and one design drawing.
# Plain Python + numpy + PIL; nothing is rendered here.
#   views/gantry-legs_berth-wide_crop-pair.png      the gantry rectangle of the two berth frames at the original size, before above / after below (no marks)
#   views/gantry-legs_approach-near_crop-pair_4x.png the gantry rectangle of the two approach frames, four times enlarged, before left / after right (no marks)
#   views/gantry-legs_column-section.png             design drawing (annotated): elevation and plan section of one column, and the foot on the rails with
#                                                    the measured overlaps (READ ONLY backup)
#   data/frame-metrics.json                          changed pixels of the frames
# Usage: python g1_figure.py <package dir>
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
from g1_common import *
PK = sys.argv[1]; BR = jl(os.path.join(PK, 'data', 'build-report.json')); CH = jl(os.path.join(PK, 'data', 'check-report.json')); PAR = BR['parameters']; assert CH['candidate']['sha256'] == BR['candidate']['sha256'] == sha(os.path.join(PK, BR['candidate']['fbx']))
F17 = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 17); F14 = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 14); INK = (25, 25, 25); OCH = (196, 140, 60); DRK = (52, 56, 64); RAIL = (30, 90, 200); RED = (190, 30, 30)
op = lambda v, s: Image.open(os.path.join(PK, 'views', 'gantry-legs_%s_%s_720.png' % (v, s))).convert('RGB'); MET = {'task': 'MAIN618', 'units': 'largest channel difference of the 8-bit CPU design frames (not the game)', 'views': {}}
for view, rect in (('berth-wide', (0, 40, 640, 380)), ('approach-near', (630, 100, 740, 200))):
    b, a = op(view, 'before'), op(view, 'after'); assert b.size == a.size == (1280, 720); d = np.abs(np.asarray(b, np.int16) - np.asarray(a, np.int16)).max(2); eb = SCOPE['views'][view]['box']; x = d[eb[1]:eb[3], eb[0]:eb[2]]; out = d.copy(); out[max(eb[1] - 12, 0):eb[3] + 12, max(eb[0] - 12, 0):eb[2] + 12] = 0
    MET['views'][view] = {'before': 'views/gantry-legs_%s_before_720.png' % view, 'after': 'views/gantry-legs_%s_after_720.png' % view, 'engineeringBox': eb, 'engineeringVisibleGeometryPixels': SCOPE['views'][view]['visibleGeometryPixels'],
                          'insideThatBox': {'pixelCount': int(x.size), 'changedOver6': int((x > 6).sum()), 'changedOver12': int((x > 12).sum()), 'changedOver24': int((x > 24).sum()), 'max': float(x.max())}, 'outsideTheBoxGrownBy12px': {'changedOver6': int((out > 6).sum()), 'changedOver12': int((out > 12).sum()), 'max': float(out.max())}}
    w, h = rect[2] - rect[0], rect[3] - rect[1]
    if view == 'berth-wide': sh = Image.new('RGB', (w, 2 * h + 10), (255, 255, 255)); sh.paste(b.crop(rect), (0, 0)); sh.paste(a.crop(rect), (0, h + 10)); fn = 'gantry-legs_berth-wide_crop-pair.png'; MET['views'][view]['cropPair'] = {'file': 'views/' + fn, 'rectPx': list(rect), 'enlarged': 1, 'layout': 'before above, after below'}
    else: z = 4; sh = Image.new('RGB', (2 * w * z + 12, h * z), (255, 255, 255)); sh.paste(b.crop(rect).resize((w * z, h * z), Image.LANCZOS), (0, 0)); sh.paste(a.crop(rect).resize((w * z, h * z), Image.LANCZOS), (w * z + 12, 0)); fn = 'gantry-legs_approach-near_crop-pair_4x.png'; MET['views'][view]['cropPair'] = {'file': 'views/' + fn, 'rectPx': list(rect), 'enlarged': z, 'layout': 'before left, after right'}
    sh.save(os.path.join(PK, 'views', fn), optimize=True)
json.dump(MET, open(os.path.join(PK, 'data', 'frame-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
# ---------------------------------------------------------------- drawing (site metres): elevation of the east face, plan section through the shaft, the foot on the rails
E = CH['envelope']['leg_east']['oldBoxSiteCm']; (xa, y0, zb), (xb, y1, zt) = [[c / 100.0 for c in p] for p in E]; pw = PAR['postWidth'] / 100.0; D = PAR['recessDepth'] / 100.0; z1 = PAR['footTop'] / 100.0; zg = PAR['gusset']['topZ'] / 100.0; z3, z4 = PAR['headHaunchBottom'] / 100.0, PAR['headBottom'] / 100.0; ya, yb = y0 + pw, y1 - pw
W, H = 1560, 900; im = Image.new('RGB', (W, H), (250, 250, 248)); dr = ImageDraw.Draw(im); dr.text((30, 12), '装载门架主柱（东柱；西柱相同）：立面、柱身横截面、柱脚与轨道', font=F17, fill=INK); dr.text((30, 38), '场地坐标，米。黄色＝壳体槽 MI_W04_GreyStructure，深色＝深色槽 MI_W04_GreyDark。蓝色＝现有轨道（未改）。只读量测见右下。', font=F14, fill=INK)
S1 = 21.0; EX = lambda y: 60 + (y - y0) * S1; EZ = lambda z: 850 - (z - zb) * S1      # elevation: y to the right (north), z up
dr.rectangle([EX(y0), EZ(zt), EX(y1), EZ(zb)], fill=OCH, outline=INK); dr.rectangle([EX(ya), EZ(z3), EX(yb), EZ(z1)], fill=DRK); dr.polygon([(EX(ya), EZ(z3)), (EX(yb), EZ(z3)), (EX(yb), EZ(z4)), (EX(ya), EZ(z4))], fill=(170, 120, 52))
for ra, rb in PAR['stiffeners']: dr.rectangle([EX(ya), EZ(rb / 100.0), EX(yb), EZ(ra / 100.0)], fill=OCH, outline=INK)
gt = PAR['gusset']['thickness'] / 100.0
for k in PAR['gusset']['atThirdsOfTheWeb']: c = ya + (yb - ya) * k / 3.0; dr.rectangle([EX(c - gt / 2), EZ(zg), EX(c + gt / 2), EZ(z1)], fill=OCH, outline=INK)
dr.line([EX(y0), EZ(26.0), EX(y1) + 40, EZ(26.0)], fill=(110, 110, 110), width=1); dr.text((EX(y1) + 8, EZ(26.0) - 20), '横梁底 z 26', font=F14, fill=INK); dr.line([EX(y0) - 30, EZ(-2.05), EX(y1) + 40, EZ(-2.05)], fill=(110, 110, 110), width=1); dr.text((EX(y1) + 8, EZ(-2.05) - 20), '甲板顶 z −2.05', font=F14, fill=INK)
lab = lambda x, y, s, col=INK: dr.text((x, y), s, font=F14, fill=col)
lab(EX(y1) + 8, EZ(30.0), '柱头实心块'); lab(EX(y1) + 8, EZ((z3 + z4) / 2) - 8, '柱头斜托 z %.1f–%.1f' % (z3, z4)); lab(EX(y1) + 8, EZ(15.3) - 8, '加劲板 z 15.0–15.6'); lab(EX(y1) + 8, EZ(8.3) - 8, '加劲板 z 8.0–8.6'); lab(EX(y1) + 8, EZ(11.5), '腹板内退 %.2f m（深色）' % D)
lab(EX(y1) + 8, EZ(3.0), '三角肋板 2 块，高到 z %.1f' % zg); lab(EX(y1) + 8, EZ(z1) + 2, '柱脚实心块顶 z %.1f' % z1); lab(EX(y0), EZ(zt) - 22, '南边柱 %.1f m' % pw); lab(EX(yb) - 10, EZ(zt) - 22, '北边柱 %.1f m' % pw); lab(EX(y0), 860, '立面（朝东的宽面），1 m = %d px' % S1)
# plan section through the shaft
S2 = 30.0; PXx = lambda y: 560 + (y - y0) * S2; PYy = lambda x: 250 - (x - xa) * S2; lab(560, 82, '柱身横截面（z 10 处，上东下西），1 m = %d px' % S2)
dr.rectangle([PXx(y0), PYy(xb), PXx(ya), PYy(xa)], fill=OCH, outline=INK); dr.rectangle([PXx(yb), PYy(xb), PXx(y1), PYy(xa)], fill=OCH, outline=INK); dr.rectangle([PXx(ya), PYy(xb - D), PXx(yb), PYy(xa + D)], fill=DRK, outline=INK)
lab(PXx(ya) + 60, PYy(xb) - 2, '内退 %.2f m' % D); lab(PXx(ya) + 60, PYy(xa + D) + 6, '腹板厚 %.2f m' % (xb - xa - 2 * D)); lab(PXx(y0), PYy(xa) + 8, '柱宽 %.1f m × 长 %.1f m，四角 0.12 m 倒角照旧' % (xb - xa, y1 - y0))
# foot on the rails: section looking north at the south post (x to the right)
S3 = 60.0; FX = lambda x: 640 + (x - 39.5) * S3; FZ = lambda z: 760 - (z + 2.4) * S3; ft = CH['foot']['leg_east']; r0 = ft['rails'][0]; rl, rh = [[c / 100.0 for c in p] for p in r0['railBoxSiteCm']]; dt = ft['deckTopZUnderTheColumn'] / 100.0
lab(560, 380, '柱脚与轨道（过南边柱、向北看的截面，右为东），1 m = %d px' % S3); dr.rectangle([FX(39.5), FZ(dt), FX(45.5), FZ(-2.4)], fill=(205, 207, 210)); dr.rectangle([FX(xa), FZ(z1), FX(xb), FZ(zb)], fill=OCH, outline=INK); dr.rectangle([FX(39.5), FZ(rh[2]), FX(rh[0]), FZ(rl[2])], fill=None, outline=RAIL, width=3)
dr.line([FX(39.5), FZ(dt), FX(45.5), FZ(dt)], fill=(90, 90, 90), width=2); lab(FX(44.2), FZ(dt) - 20, '甲板顶 z %.2f' % dt); lab(FX(39.6), FZ(rh[2]) - 22, '轨道（蓝框）顶 z %.2f' % rh[2], RAIL); lab(FX(xa) + 6, FZ(z1) + 6, '柱脚实心块'); lab(FX(xa) + 6, FZ(z1) - 22, '块顶 z %.1f' % z1)
for k, s in enumerate(('轨道伸入柱内 %.2f m，端头停在柱脚实心块里；柱体在轨道端头外还有 %.2f m' % (r0['railRunsIntoTheColumnAlongXCm'] / 100, r0['columnBeyondTheRailEndCm'] / 100), '两条轨道各落在一根边柱的宽度之内：轨道边到边柱外缘 %.2f m、到内侧 %.2f m' % (r0['postEdgeToRailCm'][0] / 100, r0['postEdgeToRailCm'][1] / 100),
                       '实测间隙 0：柱与轨道相互穿入，没有缝。柱底陷入甲板 %.2f m，轨道底陷入 %.2f m' % (ft['columnSunkIntoTheDeckCm'] / 100, ft['railSunkIntoTheDeckCm'] / 100), '现有支承已经足够，没有为它新增任何构件。设计图，可带标注。')): lab(560, 790 + 22 * k, s)
im.save(os.path.join(PK, 'views', 'gantry-legs_column-section.png'), optimize=True); print('G1_FIGURE', json.dumps({k: {'in': v['insideThatBox'], 'out': v['outsideTheBoxGrownBy12px']} for k, v in MET['views'].items()}))
