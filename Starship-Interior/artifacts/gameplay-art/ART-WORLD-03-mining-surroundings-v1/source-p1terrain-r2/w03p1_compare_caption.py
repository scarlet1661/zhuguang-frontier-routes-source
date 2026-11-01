# ART-WORLD-03 P1 terrain r2 (Claude): captions and place labels for the two same-camera ramp-top renders of w03p1_compare_render.py
# (read-only on the renders; writes two new PNGs). Labels sit on the height function of each side, projected with the saved camera:
# the ramp end b (s = L), the cut step / fade slope 10 m right of the road (s = L + 5) and the outer end of the fade (s = L + 5 + fade).
# Usage: python w03p1_compare_caption.py <P0 source> <游戏 root> <render dir> <fade m> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
P0SRC, ROOT, RD, FADE, OUT = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5]
HERE = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, P0SRC); sys.dont_write_bytecode = True
import w03_kit as K, w03p1_formula as WF
os.makedirs(OUT, exist_ok=True); cam = json.load(open(os.path.join(RD, 'ramp-top-camera.json'), encoding='utf-8'))
C, T = np.array(cam['cameraB']), np.array(cam['targetB']); Wd, Ht = cam['resolution']; f = (Wd / 2) / math.tan(math.radians(cam['hfovDeg'] / 2))
fw = (T - C) / np.linalg.norm(T - C); rt = np.cross(fw, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw)
R = K.DUMP_RAMP; a, b = np.array(R['a']), np.array(R['b']); L = float(np.linalg.norm(b - a)); u = (b - a) / L; nv = np.array([-u[1], u[0]])
FONT = 'C:/Windows/Fonts/msyh.ttc'; f22, f17 = ImageFont.truetype(FONT, 22), ImageFont.truetype(FONT, 17)
SIDES = {'before': (K.Ground(ROOT), '改前 run-09：P0 坡顶外侧截断台阶（运矿路右侧，最高 7.48 m 竖直落差）', '截断台阶'),
         'after': (WF.fade_ground(K, ROOT, FADE), '改后 r2 run-15：坡顶 %.0f m 渐出（最陡 48.8°，切缝跳差 0.257 m）' % FADE, '渐出坡面')}
SUB = ('同机位 B (%.1f, %.1f, %.1f) → (%.1f, %.1f, %.1f)，水平视野 %.0f°，%d×%d；CPU Cycles %d spp，非实机；MAIN257 太阳（仰角 %.0f°）+ 3%% 灰天光'
       % (*C, *T, cam['hfovDeg'], Wd, Ht, cam['samples'], math.degrees(math.asin(cam['sunB'][2]))))
NOTE = '改后中部细黑楔：太阳几乎掠过的坡面（n·L ≈ 0）上的 Cycles 阴影交界，不是破面'


def px(G, s, l):
    p = a + s * u + l * nv; P = np.r_[p, G.height(p[None, :])[0]]; v = P - C; z = v @ fw; return (Wd / 2 + f * (v @ rt) / z, Ht / 2 - f * (v @ up) / z)


for tag, (G, title, mid) in SIDES.items():
    im = Image.open(os.path.join(RD, 'ramp-top-%s.png' % tag)).convert('RGB'); d = ImageDraw.Draw(im)
    marks = [(px(G, L, 0.0), '坡顶 b（运矿路终点 s = L）', (-40, -70)), (px(G, L + 5.0, -10.0), mid + '（s = L + 5，路右 10 m）', (-330, 60)),
             (px(G, L + 5.0 + FADE, -5.0), '渐出终点 s = L + %.0f' % (5 + FADE), (30, 40))]
    for (x, y), text, (dx, dy) in marks:
        d.ellipse([x - 7, y - 7, x + 7, y + 7], outline=(255, 210, 60), width=3); tx, ty = x + dx, y + dy; d.line([(x, y), (tx, ty + 12)], fill=(255, 210, 60), width=2)
        bb = d.textbbox((tx, ty), text, font=f17); d.rectangle([bb[0] - 5, bb[1] - 3, bb[2] + 5, bb[3] + 3], fill=(0, 0, 0)); d.text((tx, ty), text, font=f17, fill=(255, 225, 120))
    d.rectangle([0, 0, Wd, 64], fill=(12, 12, 12)); d.text((16, 6), title, font=f22, fill=(255, 255, 255)); d.text((16, 38), SUB, font=f17, fill=(200, 200, 200))
    if tag == 'after':
        bb = d.textbbox((16, Ht - 34), NOTE, font=f17); d.rectangle([0, bb[1] - 6, Wd, Ht], fill=(12, 12, 12)); d.text((16, Ht - 34), NOTE, font=f17, fill=(200, 200, 200))
    im.save(os.path.join(OUT, 'ramp-top-%s.png' % tag)); print('W03P1_CAPTION', tag, [tuple(round(c) for c in m[0]) for m in marks], flush=True)
