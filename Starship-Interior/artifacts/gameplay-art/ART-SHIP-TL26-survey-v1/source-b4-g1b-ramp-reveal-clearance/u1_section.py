# ART-SHIP-TL26 TL26-BATCH-04 group 1, rework of the upper flight (Claude): section drawing of the two ends, drawn from data/group.json
# (model coordinates in the ramp frame: s from the hinge line to the head, v = normal of the tread; looking along the ship's X, door closed).
# Usage: python u1_section.py <work dir> <out.png>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
WORK, OUT = sys.argv[1:3]; G = json.load(open(os.path.join(WORK, 'data', 'group.json'), encoding='utf-8')); CK = json.load(open(os.path.join(WORK, 'data', 'check.json'), encoding='utf-8'))
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', n); PW, PH, K, TOP = 760, 600, 40.0, 96; im = Image.new('RGB', (PW * 2 + 60, PH + TOP + 64), (247, 247, 245)); top = ImageDraw.Draw(im)
INK, MUTE, HULL, DOOR, OLD, DIM = (28, 30, 34), (104, 108, 114), (182, 186, 192), (226, 233, 240), (196, 60, 48), (20, 96, 160)
top.text((20, 14), '听澜 TL-26 · 登船坡道上段两端让位 · 截面示意（沿船体 X 方向看，门关闭）', fill=INK, font=F(26))
top.text((20, 56), '按模型坐标绘制的作者示意图，不是渲染图。红色虚线 = 第一组原件的直角端头，越过船壳斜面 %.3f cm；黑色实线 = 本次返修，与斜面平行并留 %.1f cm。' % (CK['info']['closed']['group1']['deepestBehindLeaningFaceCm']['sill'], G['gapCm']), fill=MUTE, font=F(17))
for k, end in enumerate(('sill', 'head')):
    E = G['ends'][end]; a, b = np.array(E['revealFaceLocalSV'][0]), np.array(E['revealFaceLocalSV'][1]); o0, o1 = np.array(E['outerCorner']['from']), np.array(E['outerCorner']['to']); t0, t1 = np.array(E['treadCorner']['from']), np.array(E['treadCorner']['to'])
    sgn = 1.0 if end == 'sill' else -1.0; c_s = a[0] + sgn * 5.0; c_v = 4.3; pn = Image.new('RGB', (PW, PH), (255, 255, 255)); dr = ImageDraw.Draw(pn)
    X = lambda p: (PW / 2 + (p[0] - c_s) * K, PH / 2 - (p[1] - c_v) * K)
    def dashed(p, q, col, w=3, on=9, off=6):
        p, q = np.array(X(p), float), np.array(X(q), float); L = np.linalg.norm(q - p); u = (q - p) / L
        for i in range(int(L // (on + off)) + 1): dr.line([tuple(p + u * i * (on + off)), tuple(p + u * min(i * (on + off) + on, L))], fill=col, width=w)
    d = (b - a) / np.linalg.norm(b - a); away = np.array([-d[1], d[0]]) * sgn; u = (o1 - o0) / np.linalg.norm(o1 - o0)                # away = out of the opening, into the hull shell; u = along the skin panel, into the door
    dr.polygon([X(a), X(b), X(b + away * 30), X(a + away * 30)], fill=HULL); dr.line([X(a + away * 30), X(a), X(b), X(b + away * 30)], fill=INK, width=3)       # hull shell beside the opening
    far = lambda p: p + np.array([sgn * 30.0, 0.0])
    dr.polygon([X(o1), X(t1), X(far(t1)), X(o1 + u * 34)], fill=DOOR); dr.line([X(o1 + u * 34), X(o1), X(t1), X(far(t1))], fill=INK, width=4)
    dashed(o0 + u * 3.0, o0, OLD); dashed(o0, t0, OLD); dashed(t0, t0 + np.array([sgn * 3.0, 0.0]), OLD)
    m = (o1 + t1) / 2; foot = m + away * G['gapCm']; dr.line([X(foot), X(m)], fill=DIM, width=3)                                      # the gap, normal to the reveal face
    for p in (foot, m): q = X(p); dr.ellipse([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], fill=DIM)
    def T(p, s, col=INK, f=17, anchor='l', dx=0, dy=0, lead=None):
        w = dr.textlength(s, font=F(f)); x, y = X(p); x = x + dx - (w if anchor == 'r' else 0); y += dy
        if lead is not None: dr.line([X(lead), (x + (w + 4 if anchor == 'r' else -4), y + f * 0.7)], fill=MUTE, width=1)
        dr.text((x, y), s, fill=col, font=F(f))
    side = 'l' if end == 'sill' else 'r'; o = 1 if end == 'sill' else -1
    T(a + away * 3.4 + d * 8.2, '船壳（%s）' % ('门槛' if end == 'sill' else '门楣'), INK, 19, 'r' if end == 'sill' else 'l')
    T(a + d * 9.0, '开口斜面', MUTE, 16, side, 14 * o, -8)
    T(t1 + np.array([sgn * 6.5, 0.0]), '踏面 v = 2.0（高度不变）', INK, 17, side, 0, -30)
    T(t0, '原直角端头', OLD, 16, 'r' if end == 'sill' else 'l', -14 * o, -30)
    T(t1 + np.array([sgn * 1.2, 0.0]), '踏面%s s %.2f → %.2f' % ('起点' if end == 'sill' else '终点', abs(t0[0]), t1[0]), INK, 16, side, 0, 8)
    T(m, '留 %.1f cm' % G['gapCm'], DIM, 18, side, 16 * o, 2)
    T(o1 + np.array([sgn * 4.6, -0.2]), '外蒙皮端沿自身平面缩回 %.2f cm' % E['outerCorner']['slidAlongTheSkinPanelCm'], INK, 16, side, 0, 0, lead=o1)
    if end == 'sill':
        q = X(a); dr.ellipse([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], outline=INK, width=2); T(a, '枢轴线 = 船壳开口边', MUTE, 16, 'r', -14, 16)
    dr.text((14, 10), '门槛端（枢轴侧）' if end == 'sill' else '门楣端', fill=INK, font=F(21)); dr.line([20, PH - 26, 20 + K, PH - 26], fill=INK, width=3); dr.text((26 + K, PH - 38), '1 cm', fill=INK, font=F(15)); dr.text((PW - 236, PH - 34), '上 = 舱内（v）   下 = 船外', fill=MUTE, font=F(15))
    dr.rectangle([0, 0, PW - 1, PH - 1], outline=(206, 208, 212)); im.paste(pn, (20 + k * (PW + 20), TOP))
f = CK['info']['fold']; top.text((20, TOP + PH + 16), '完整上段对原船壳：关门位交线 %d（原件 %d）；0–134.03° 每 1° 共 %d 个姿态交线 %d，每 0.25° 交线 %d，float32 顶点交线 %d。改面 15 个多边形 / 20 个三角，三角总数 840 不变。'
         % (CK['info']['closed']['crossingsVsShip'], CK['info']['closed']['group1']['crossingsVsShip'], f['poses'], f['crossingsVsShip'], f['fine']['crossingsVsShip'], f['float32']['crossingsVsShip']), fill=INK, font=F(16))
im.save(OUT); print('U1_SECTION', OUT, im.size)
