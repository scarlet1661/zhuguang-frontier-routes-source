# ZG-K01-FIRSTHAUL-YARD-05: CPU schematic of the yard from the estimated pilot seat, YARD-04 (before) / YARD-05 (after).
# NOT a client capture: flat colours, one light, no engine materials. It only shows shape, value and pixel size.
# Run:  python -B -X utf8 yard_preview.py   -> ../preview/yard_cpu_preview.png
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import yard_check as C

LIGHT = np.array([0.5, 0.62, 0.6]); LIGHT /= np.linalg.norm(LIGHT)
COL = {'Seal': (.022, .032, .042), 'HardSteel': (.094, .132, .152), 'Primer': (.257, .38, .257), 'Porcelain': (.69, .676, .567), 'Edge': (.43, .49, .51),
       'dark': (.03, .034, .038), 'amber': (.80, .47, .06), 'green': (.16, .40, .17), 'rust': (.42, .17, .08), 'hull': (.42, .45, .44), 'mirror': (.08, .16, .40),
       'drum': (.20, .36, .20)}


def box_quads(c, A, h):
    q = []
    for a in range(3):
        for s in (-1, 1):
            n = A[a] * s; u, v = A[(a + 1) % 3] * h[(a + 1) % 3], A[(a + 2) % 3] * h[(a + 2) % 3]; o = c + n * h[a]
            q.append((np.array([o - u - v, o + u - v, o + u + v, o - u + v]), n))
    return q


def prism(c, axis, r, t0, t1, n=24):
    axis = np.asarray(axis, float); u = np.array([1.0, 0, 0]) if abs(axis[0]) < 0.9 else np.array([0, 0, 1.0]); u = u - axis * (u @ axis); u /= np.linalg.norm(u); w = np.cross(axis, u)
    ring = lambda t: [np.asarray(c) + axis * t + (u * math.cos(2 * math.pi * k / n) + w * math.sin(2 * math.pi * k / n)) * r for k in range(n)]
    a, b = ring(t0), ring(t1); q = []
    for k in range(n):
        m = (k + 1) % n; nm = (a[k] + a[m]) / 2 - (np.asarray(c) + axis * t0)
        q.append((np.array([a[k], a[m], b[m], b[k]]), nm / np.linalg.norm(nm)))
    for k in range(1, n - 1):
        q.append((np.array([a[0], a[k], a[k + 1], a[k + 1]]), -axis)); q.append((np.array([b[0], b[k], b[k + 1], b[k + 1]]), axis))
    return q


def scene(prims, yard):
    Q = []
    add = lambda quads, col: Q.extend((p, n, COL[col]) for p, n in quads)
    X, Y, Z = np.eye(3)
    add(prism((165, 15, 0), Z, 9.0, -118, 148), 'hull'); add(prism((165, 15, 0), Z, 11.5, -26, 6), 'hull')
    for xc, zc, r, hl in ((265.0, 100.0, 44.0, 100.0), (245.0, -55.0, 30.0, 66.0)):
        add(prism((xc, 15, zc), Y, r, -hl + 3, hl - 3, 32), 'drum')
        for s in (-1, 1):
            add(prism((xc, 15, zc), Y, r + 2, s * hl - 3, s * hl + 3, 32), 'green'); add(prism((xc, 15, zc), Y, 12, min(s * hl, s * (hl + 11)), max(s * hl, s * (hl + 11)), 16), 'dark')
    v = np.array([1.0, .55, 0]); v /= np.linalg.norm(v)                 # apron52: lower forward mirror turned 90 deg about the drum axis
    add(box_quads(np.array([281.5, 100.3, -55.0]), np.array([-Z, v, np.cross(-Z, v)]), (38.0, 26.0, 0.25)), 'mirror')
    for k in ('deck', 'post_175_87', 'post_175_123', 'post_235_87', 'post_235_123', 'rail_87', 'rail_123', 'crane_hook', 'greenhouse_bracket'):
        add(box_quads(yard[k]['c'], yard[k]['A'], yard[k]['h']), 'dark')
    add(box_quads(yard['crane_boom']['c'], yard['crane_boom']['A'], yard['crane_boom']['h']), 'amber')
    add(prism((235, 123, 0), Z, 2.0, 12.3, 14.4, 16), 'dark')
    for i, sx in enumerate(C.SX):
        for j, sy in enumerate(C.SY):
            for l in range(3):
                add(box_quads(np.array([sx, sy, C.ZB[l] + 3.6]), np.eye(3), (C.HX, C.HY, 3.55)), ('amber', 'green', 'rust')[(i + j + l) % 3])
    a, b = np.array([175.0, 87.0, -10.0]), np.array([173.6, 21.0, -10.0]); d = b - a; ax = d / np.linalg.norm(d)
    u = np.array([ax[1], -ax[0] - ax[2], ax[1]]); u /= np.linalg.norm(u); w = np.cross(ax, u); cs = [(u + w) * 2.5, (-u + w) * 2.5, (-u - w) * 2.5, (u - w) * 2.5]
    for k in cs:
        add(box_quads((a + b) / 2 + k, np.array([u, w, ax]), (0.3, 0.3, np.linalg.norm(d) / 2)), 'dark')
    for i in range(7):                                                   # battens and one diagonal per face and bay (K.truss)
        p = a + d * i / 6
        for j in range(4):
            e0, e1 = p + cs[j], p + cs[(j + 1) % 4]; m = e1 - e0; L = np.linalg.norm(m); m /= L; s = np.cross(m, ax)
            add(box_quads((e0 + e1) / 2, np.array([s, np.cross(m, s), m]), (0.21, 0.21, L / 2)), 'dark')
            if i < 6:
                e1 = a + d * (i + 1) / 6 + cs[(j + 1) % 4]; m = e1 - e0; L = np.linalg.norm(m); m /= L; s = np.cross(m, (0, 0, 1.0) if abs(m[2]) < .9 else (1.0, 0, 0)); s /= np.linalg.norm(s)
                add(box_quads((e0 + e1) / 2, np.array([s, np.cross(m, s), m]), (0.165, 0.165, L / 2)), 'dark')
    base = len(Q)
    for p in prims:
        quads = box_quads(p['c'], p['A'], p['h'])
        if p['open']:
            axn = 'xyz'.index(p['open'][1]); sg = -1 if p['open'][0] == '-' else 1
            quads = [q for q in quads if not (abs(abs(q[1][axn]) - 1) < 1e-9 and q[1][axn] * sg > 0)]
        Q.extend((pp, n, COL[p['mat']]) for pp, n in quads)
    return Q, base


def render(Q, port, win, ss):
    """win = (cx, cz, w, h): seat pixels centred on site point (205, 119.5, cz-ish); returns float image w*ss x h*ss"""
    cam = C.CAM(port); f = C.FOCAL * ss; W, H = win[2] * ss, win[3] * ss
    ox = W / 2 + f * (win[0] - cam[0]) / (cam[1] - 119.5); oy = H / 2 + f * (win[1] - cam[2]) / (cam[1] - 119.5)
    img = np.zeros((H, W, 3)); zb = np.zeros((H, W))
    proj = lambda p: (ox - f * (p[:, 0] - cam[0]) / (cam[1] - p[:, 1]), oy - f * (p[:, 2] - cam[2]) / (cam[1] - p[:, 1]), 1.0 / (cam[1] - p[:, 1]))
    for pts, n, col in Q:
        sx, sy, iw = proj(pts)
        if sx.max() < 0 or sx.min() > W or sy.max() < 0 or sy.min() > H:
            continue
        shade = np.array(col) * (0.2 + 0.8 * max(0.0, float(n @ LIGHT)))
        for t in ((0, 1, 2), (0, 2, 3)):
            x, y, z = sx[list(t)], sy[list(t)], iw[list(t)]
            den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(den) < 1e-9:
                continue
            x0, x1 = max(int(math.floor(x.min())), 0), min(int(math.ceil(x.max())) + 1, W); y0, y1 = max(int(math.floor(y.min())), 0), min(int(math.ceil(y.max())) + 1, H)
            if x0 >= x1 or y0 >= y1:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den; b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den; c = 1 - a - b
            zz = a * z[0] + b * z[1] + c * z[2]; m = (a >= 0) & (b >= 0) & (c >= 0) & (zz > zb[y0:y1, x0:x1])
            zb[y0:y1, x0:x1][m] = zz[m]; img[y0:y1, x0:x1][m] = shade
    return img, (ox, oy, f, cam)


def to_img(a, down=1, up=1):
    if down > 1:
        h, w = a.shape[0] // down, a.shape[1] // down; a = a[:h * down, :w * down].reshape(h, down, w, down, 3).mean((1, 3))
    im = Image.fromarray((np.clip(a, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))
    return im.resize((im.width * up, im.height * up), Image.NEAREST) if up > 1 else im


NOTES = [('1', (196, 119.5, -17.5), '暖色货批：三只箱撤掉门板，露出原箱的锈红和琥珀漆，漆面上留四根锁杆、门缝和锁盒'),
         ('2', (217, 119.5, -6.5), '顶层单箱：一只琥珀箱压在深钢色货批上，箱顶也保留原漆'),
         ('3', (223, 119.5, -17.5), '深钢色货批：吊车下方四只箱改深钢色门板，和灰绿、米白两批分开'),
         ('4', (187, 119.5, -3.0), '格架加深：导柱凸出 1.0 m、层梁凸出 0.7 m，侧看有厚度，箱门退在架内'),
         ('5', (213, 146, 19.3), '吊臂外段：灰壳只留根部 16 m，外面 40 m 露出原黄臂，拉索落点加两道暗色箍'),
         ('6', (195, 165, 16.5), '吊索和滑轮组：0.4 m 吊索外套加暗色滑轮座，原黄钩留在下面'),
         ('7', (236.2, 124.2, 18.2), '绞车：机房顶加米白卷筒')]


def sheet():
    prims = C.parse(open(os.path.join(OUT, 'yard.inl'), encoding='utf-8').read()); yard = C.p1()[0]
    old = os.path.join(OUT, '..', 'candidate-firsthaul-yard-04', 'yard.inl')           # before = the YARD-04 dress this one replaces
    Q, base = scene(prims, yard); Q0 = scene(C.parse(open(old, encoding='utf-8').read()), yard)[0]; font = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
    rows = [(399, (200.0, -3.0, 470, 330), 3, 1, 1, '距港 399 m · 3 倍放大看构造'), (533, (198.0, -3.0, 340, 230), 4, 4, 3, '距港 533 m · 座位实际像素放大 3 倍'),
            (807, (195.0, -3.0, 230, 150), 4, 4, 5, '距港 807 m · 座位实际像素放大 5 倍')]
    tiles, Wt = [], 0
    for port, win, ss, down, up, label in rows:
        pair = []
        for which in (0, 1):
            a, cal = render(Q0 if which == 0 else Q, port, win, ss); im = to_img(a, down, up); k = ss / down * up; d = ImageDraw.Draw(im)
            if which == 1 and port == 399:
                for tag, pt, _ in NOTES:
                    ox, oy, f, cam = cal; x = (ox - f * (pt[0] - cam[0]) / (cam[1] - pt[1])) * k / ss; y = (oy - f * (pt[2] - cam[2]) / (cam[1] - pt[1])) * k / ss
                    d.ellipse((x - 17, y - 17, x + 17, y + 17), fill=(255, 235, 60), outline=(0, 0, 0), width=2); d.text((x, y), tag, fill=(0, 0, 0), font=font(22), anchor='mm')
            d.text((10, 8), ('改前 YARD-04' if which == 0 else '改后 YARD-05') + ' · ' + label, fill=(255, 255, 255), font=font(22), stroke_width=2, stroke_fill=(0, 0, 0))
            pair.append(im)
        tiles.append(pair); Wt = max(Wt, pair[0].width * 2 + 30)
    Ht = sum(p[0].height + 14 for p in tiles) + 70 + 32 * len(NOTES)
    S = Image.new('RGB', (Wt, Ht), (16, 18, 20)); d = ImageDraw.Draw(S); y = 52
    d.text((12, 10), 'YARD-05 · CPU 示意图，非客户端实拍（平涂色、单光源、估算机位）。黄圈编号 = 相对 YARD-04 的改动处', fill=(255, 235, 60), font=font(24))
    for a, b in tiles:
        S.paste(a, (10, y)); S.paste(b, (20 + a.width, y)); y += a.height + 14
    for tag, _, text in NOTES:
        d.text((14, y), tag + '  ' + text, fill=(230, 230, 230), font=font(22)); y += 32
    os.makedirs(os.path.join(OUT, 'preview'), exist_ok=True); S.save(os.path.join(OUT, 'preview', 'yard_cpu_preview.png'))
    print(S.size)


if __name__ == '__main__':
    sheet()
