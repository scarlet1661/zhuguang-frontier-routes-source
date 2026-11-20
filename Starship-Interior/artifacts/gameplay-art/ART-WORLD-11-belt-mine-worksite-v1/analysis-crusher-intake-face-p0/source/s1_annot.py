# MAIN703 (Claude): annotated berth-wide original (review only): visible crusher faces from the per-pixel map, hidden outlines of the north face
# and the head-unit inlet, gantry 000 as the first occluder, the cut-face feed direction, and the conveyor 001 head chute (the likeliest misread).
# Usage: python s1_annot.py <photo.png> <site.npz> <idmap.npz> <regions.json> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
PH, NPZ, IDM, RJ, OUT = sys.argv[1:6]; S = np.load(NPZ); M = np.load(IDM); names = list(M['names']); PID, TID, HP = M['pid'], M['tid'], M['hit']; RG = json.load(open(RJ))
E, F_, R_, U_, f = M['eye'], M['fwd'], M['right'], M['up'], float(M['fpx'])
def proj(p): d = np.asarray(p, float) - E; z = d @ F_; return (640 + f * (d @ R_) / z, 360 - f * (d @ U_) / z)
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 15); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 13)
im = Image.open(PH).convert('RGB'); W0, H0 = im.size; big = im.resize((W0 * 2, H0 * 2), Image.LANCZOS); d = ImageDraw.Draw(big); k = 2
P2 = lambda q: (q[0] * k, q[1] * k)
def outline(mask, col, w=2):
    e = np.zeros(mask.shape, bool); e[:, 1:] |= mask[:, 1:] != mask[:, :-1]; e[1:, :] |= mask[1:, :] != mask[:-1, :]; ys, xs = np.nonzero(e & mask)
    for x, y in zip(xs, ys): d.rectangle([x * k, y * k, x * k + w - 1, y * k + w - 1], fill=col)
def dashed(pts, col, w=3, on=10, off=7):
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); t = 0.0
        while t < L: d.line([tuple(a + (b - a) * t / L), tuple(a + (b - a) * min(t + on, L) / L)], fill=col, width=w); t += on + off
ci, gi, ki = names.index('002'), names.index('000'), names.index('001')
crusher = PID == ci; outline(crusher, (255, 230, 60), 2)
headE = crusher & np.isin(TID, [t for t in range(156, 184)]); outline(headE, (60, 230, 90), 3)
chute = (PID == ki) & (HP[..., 1] > 105.0) & (HP[..., 2] > 22.5); outline(chute, (255, 140, 30), 3)
gant = (PID == gi); gm = np.zeros_like(gant); gm[40:140, 60:420] = True; outline(gant & gm, (255, 80, 80), 2)
# hidden outlines (dashed): crusher north face (y 127, x +-12.5, z 7..29) and head-unit inlet top (x +-7, y 123..130, z 35)
for poly, col in (([(-12.5, 127.0, 7.0), (12.5, 127.0, 7.0), (12.5, 127.0, 29.0), (-12.5, 127.0, 29.0), (-12.5, 127.0, 7.0)], (230, 60, 60)),
                  ([(-7.0, 123.0, 35.0), (7.0, 123.0, 35.0), (7.0, 130.0, 35.0), (-7.0, 130.0, 35.0), (-7.0, 123.0, 35.0)], (230, 60, 230))):
    dashed([P2(proj(p)) for p in poly], col, 3)
# feed direction from the cut face (004, y 126..162) towards the head unit
a, b = proj((0.0, 150.0, 20.0)), proj((0.0, 129.0, 33.0)); dashed([P2(a), P2(b)], (80, 160, 255), 4, 12, 6)
bx, by = P2(b); ax_, ay_ = P2(a); ang = math.atan2(by - ay_, bx - ax_)
d.polygon([(bx, by), (bx - 18 * math.cos(ang - .4), by - 18 * math.sin(ang - .4)), (bx - 18 * math.cos(ang + .4), by - 18 * math.sin(ang + .4))], fill=(80, 160, 255))
hu = RG['head unit top-north (156-183) / east (+X)']; bd = RG['body (112-155) / east (+X)']
L = [((620, 120), (255, 230, 60), '破碎机 belt_mine/002（黄线：现画面可见轮廓，约 5.4–5.8 px/m）'),
     ((620, 150), (230, 60, 60), '虚线红：靠采面的北立面（y 127，x ±12.5，z 7–29）——背对相机，且伸入采面 004（y ≥ 126），0 px'),
     ((620, 180), (230, 60, 230), '虚线紫：顶部头部进料口（x ±7，y 123–130，z 35）——90/90 采样被门架 000 挡住'),
     ((620, 210), (255, 80, 80), '红线：首个遮挡物 = 门架 belt_mine/000（立柱与顶梁）'),
     ((620, 240), (60, 230, 90), '绿线：头部东侧窄条（x 7，y 123–130，z 29.3–32），可见 %d px，约 %d×%d px，其余在门架后' % (hu['visPx'], hu['bboxPx'][2] - hu['bboxPx'][0] + 1, hu['bboxPx'][3] - hu['bboxPx'][1] + 1)),
     ((620, 270), (80, 160, 255), '蓝虚箭头：采面来料方向（自 004 向头部），全程在破碎机与门架之后'),
     ((620, 300), (255, 140, 30), '橙线：最易误认的“接料口” = 输送机 001 端头斗框（y 105.5–107.6，z 23–28，南侧）')]
crop = big.crop((0, 60, 1160, 700))
SH = Image.new('RGB', (1160 + 760, 640 + 400 + 50), (24, 24, 24)); D = ImageDraw.Draw(SH); SH.paste(crop, (0, 50))
D.text((14, 14), 'MAIN703 破碎机靠采面一侧接料立面判断 · Access698 berth-wide 720p 原图（左：破碎机区 2 倍；下：原图整帧 50%；标注仅供审阅）', fill=(255, 255, 255), font=F)
y = 70
for _, col, t in L:
    while t:
        D.text((1180, y), t[:42], fill=col, font=F); t = t[42:]; y += 24
    y += 12
ex = ['结论：靠采面一侧没有玩家看得见的接料立面；', '首个遮挡物 = 门架 000（顶部进料口），', '北立面背向相机并伸入采面，不另做草图。',
      '可见尺寸：本体东面到 y 123.8，约 %d×%d px；' % (bd['bboxPx'][2] - bd['bboxPx'][0] + 1, bd['bboxPx'][3] - bd['bboxPx'][1] + 1), '头部东侧窄条 %d px（%d×%d px）。' % (hu['visPx'], hu['bboxPx'][2] - hu['bboxPx'][0] + 1, hu['bboxPx'][3] - hu['bboxPx'][1] + 1)]
y += 10
for t in ex: D.text((1180, y), t, fill=(240, 240, 240), font=F); y += 26
SH.paste(im.resize((640, 360)), (0, 700)); D.text((660, 700), '原图整帧（无标注）', fill=(200, 200, 200), font=FS)
SH.save(os.path.join(OUT, 'review-sheet.png')); big.save(os.path.join(OUT, 'berth-wide_annotated_2x.png')); print('ANNOT_OK')
