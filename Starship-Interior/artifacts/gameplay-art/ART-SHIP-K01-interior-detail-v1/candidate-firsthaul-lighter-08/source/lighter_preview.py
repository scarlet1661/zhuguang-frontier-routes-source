# ZG-K01-FIRSTHAUL-LIGHTER-08: CPU clay model of the four variants of portLighter.
# NOT a client capture: grey by slot, one light, no engine materials, estimated cameras. The triangles are the ones
# the compiled function emits (lighter_cxx.py). The 1.8 m figures are a preview prop only; they are not in lighter.inl.
# Run:  python -B -X utf8 lighter_preview.py      -> ../preview/*.png
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import lighter_kit as K
import lighter_build as B
import lighter_cxx as CX

GREY = [.17, .30, .43, .80, .55, .62, .22, 1., 1.]      # Seal HardSteel Primer Porcelain Edge Mark Glass (Lamp, Frost glow)
GLOW = {7: (1.0, .80, .46), 8: (.66, .93, 1.0)}
MARK = np.array([.86, .36, .14]); GLASS = np.array([.10, .20, .24]); FIGURE = np.array([.95, .85, .2])
LIGHT = K.nrm((.45, -.55, .70)); SKY = np.array([.035, .045, .06])
YEL = (255, 235, 60)
FONT = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)


def colours(slot):
    c = np.zeros((len(slot), 3)); e = np.zeros(len(slot), bool)
    for s in range(9):
        m = slot == s
        if s in GLOW:
            c[m] = GLOW[s]; e[m] = True
        elif s == 5:
            c[m] = MARK
        elif s == 6:
            c[m] = GLASS
        else:
            c[m] = GREY[s]
    return c, e


def figure(p):
    """a 1.8 m person standing at p (feet), as triangles"""
    p = np.asarray(p, float); c = p + K.Z * 90.; h = np.array([15., 25., 90.]); t = []
    for a in range(3):
        for s in (-1, 1):
            n = np.eye(3)[a] * h[a] * s; u, v = np.eye(3)[(a + 1) % 3] * h[(a + 1) % 3], np.eye(3)[(a + 2) % 3] * h[(a + 2) % 3]
            q = [c + n - u - v, c + n + u - v, c + n + u + v, c + n - u + v]; t += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    return np.array(t)


PEOPLE = [(700, 475, -54), (0, -160, 206)]              # on the gangway and on the walkway (near versions only)


def camera(eye, at, fov, W, H):
    eye, at = np.asarray(eye, float), np.asarray(at, float); f = K.nrm(at - eye); r = K.nrm(np.cross(f, K.Z)); u = np.cross(r, f)
    return eye, np.array([r, u, f]), (W / 2) / math.tan(math.radians(fov) / 2), W, H


def project(cam, P):
    eye, R, f, W, H = cam; q = (P - eye) @ R.T; z = np.maximum(q[..., 2], 1.)
    return W / 2 + f * q[..., 0] / z, H / 2 - f * q[..., 1] / z, q[..., 2]


def render(cam, tris, col, glow):
    eye, R, f, W, H = cam; img = np.empty((H, W, 3)); img[:] = SKY; zb = np.zeros((H, W))
    sx, sy, sz = project(cam, tris); n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]); ln = np.linalg.norm(n, axis=1); n = n / np.maximum(ln, 1e-9)[:, None]
    n *= np.sign(-np.einsum('ij,ij->i', n, tris.mean(1) - eye))[:, None]
    shade = np.where(glow[:, None], col, col * (.26 + .74 * np.clip(n @ LIGHT, 0, 1))[:, None])
    keep = (sz.min(1) > 20.) & (sx.max(1) >= 0) & (sx.min(1) < W) & (sy.max(1) >= 0) & (sy.min(1) < H) & (ln > 1e-6)
    for i in np.nonzero(keep)[0]:
        x, y, z = sx[i], sy[i], 1. / sz[i]
        den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(den) < 1e-9:
            continue
        x0, x1 = max(int(math.floor(x.min())), 0), min(int(math.ceil(x.max())) + 1, W); y0, y1 = max(int(math.floor(y.min())), 0), min(int(math.ceil(y.max())) + 1, H)
        if x0 >= x1 or y0 >= y1:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den; b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den; c = 1 - a - b
        zz = a * z[0] + b * z[1] + c * z[2]; m = (a >= 0) & (b >= 0) & (c >= 0) & (zz > zb[y0:y1, x0:x1])
        zb[y0:y1, x0:x1][m] = zz[m]; img[y0:y1, x0:x1][m] = shade[i]
    return img


def to_img(a, down, up):
    if down > 1:
        h, w = a.shape[0] // down, a.shape[1] // down; a = a[:h * down, :w * down].reshape(h, down, w, down, 3).mean((1, 3))
    im = Image.fromarray((np.clip(a, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))
    return im.resize((im.width * up, im.height * up), Image.NEAREST) if up > 1 else im


class Scene:
    def __init__(self):
        fn, slot, tri = CX.run()['tris']; self.v = [(tri[fn == i], slot[fn == i]) for i in range(4)]

    def cell(self, variant, label, eye, at, fov, W, H, ss=2, up=1, marks=(), people=False):
        tris, slot = self.v[variant]; col, glow = colours(slot)
        if people:
            for p in PEOPLE:
                t = figure(p); tris = np.concatenate([tris, t]); col = np.concatenate([col, np.tile(FIGURE, (len(t), 1))]); glow = np.concatenate([glow, np.ones(len(t), bool)])
        cam = camera(eye, at, fov, W * ss, H * ss); im = to_img(render(cam, tris, col, glow), ss, up); d = ImageDraw.Draw(im)
        for tg, pt, hb in marks:
            x, y, _ = project(cam, np.asarray(pt, float)); x, y = x / ss * up, y / ss * up
            d.rectangle((x - hb[0], y - hb[1], x + hb[0], y + hb[1]), outline=YEL, width=2)
            d.text((x - hb[0] + 3, y - hb[1] - 27), tg, fill=YEL, font=FONT(22), stroke_width=2, stroke_fill=(0, 0, 0))
        d.text((8, 6), label, fill=(255, 255, 255), font=FONT(18), stroke_width=2, stroke_fill=(0, 0, 0))
        return im


def sheet(name, title, rows, notes=()):
    Wt = max(sum(c.width for c in r) + 10 * (len(r) + 1) for r in rows); Ht = 48 + sum(max(c.height for c in r) + 10 for r in rows) + 30 * len(notes) + 12
    S = Image.new('RGB', (Wt, Ht), (16, 18, 20)); d = ImageDraw.Draw(S); y = 44
    d.text((12, 8), title + ' · CPU 灰模，非客户端实拍（按色槽分灰度、单光源、估算机位）', fill=YEL, font=FONT(21))
    for r in rows:
        x = 10
        for c in r:
            S.paste(c, (x, y)); x += c.width + 10
        y += max(c.height for c in r) + 10
    for tg, text in notes:
        d.text((14, y), tg + '  ' + text, fill=(230, 230, 230), font=FONT(20)); y += 30
    os.makedirs(os.path.join(OUT, 'preview'), exist_ok=True); S.save(os.path.join(OUT, 'preview', name)); print(name, S.size)


NAMES = ('载货 · 近景', '空载 · 近景', '载货 · 远景', '空载 · 远景')


def quarter(d, az, el, at=(0, 0, 0)):
    """camera position d metres from the lighter; az 0 = dead ahead, 90 = starboard beam, 180 = dead astern"""
    a, e = math.radians(az), math.radians(el)
    return np.asarray(at, float) + np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]) * d * 100.


def main(only=None):
    S = Scene(); bx = lambda w, h: (w, h)
    if only in (None, 'views'):
        rows = []
        for v in range(4):
            fov = 2 * math.degrees(math.atan(18.5 / 400.))
            rows.append([S.cell(v, NAMES[v] + ' · 右舷侧视', (0, 40000, 0), (0, 0, 0), fov, 700, 300),
                         S.cell(v, '正视（船头）', (40000, 0, 0), (0, 0, 0), fov * 380 / 700, 380, 300),
                         S.cell(v, '尾视', (-40000, 0, 0), (0, 0, 0), fov * 380 / 700, 380, 300),
                         S.cell(v, '俯视', (0, 0, 40000.), (0, 1, 0), fov, 700, 300) if False else
                         S.cell(v, '左舷侧视', (0, -40000, 0), (0, 0, 0), fov, 700, 300)])
        sheet('lighter_views.png', '港勤拖运器 · 四个变体的侧、正、尾三视（同比例，长焦近似正交）', rows,
              [('', '外包络限定 33 × 15.5 × 11.5 m；实际几何边界见 check_results.json。空载时货架整体拿掉，抱架、叉趾、底梁和锁柱都在。')])
    if only in (None, 'player'):
        f55 = 2 * math.degrees(math.atan(450 / 960.)); rows = []
        for label, az, el in (('尾斜视（左舷后方）', 205, 8), ('船头斜视（右舷前方）', 35, 6)):
            rows.append([S.cell(v, '%s · 55 m · %s · 1920 宽 90° 的原始像素' % (NAMES[v], label), quarter(55, az, el), (0, 0, 0), f55, 900, 520, people=True) for v in (0, 1)])
        f150 = 2 * math.degrees(math.atan(225 / 960.))
        rows.append([S.cell(v, '%s · 150 m 尾斜视 · 像素放大 2 倍' % NAMES[v], quarter(150, 200, 10), (0, 0, 0), f150, 450, 260, ss=4, up=2) for v in (0, 1)])
        rows.append([S.cell(v, '%s · 180 m 侧后 · 像素放大 2 倍（近景与远景版交接处）' % NAMES[v], quarter(180, 240, 6), (0, 0, 0), f150, 450, 260, ss=4, up=2) for v in (0, 2)])
        f430 = 2 * math.degrees(math.atan(112.5 / 960.))
        rows.append([S.cell(v, '%s · 430 m · 放大 4 倍' % NAMES[v], quarter(430, az, 8), (0, 0, 0), f430, 225, 130, ss=4, up=4)
                     for v, az in ((2, 205), (3, 205))])
        sheet('lighter_player.png', '港勤拖运器 · 玩家视距（55 / 150 / 180 / 430 m），左列载货，右列空载或远景版', rows,
              [('', '黄色小人是 1.8 m 的预览参照，不在 lighter.inl 里。430 m 时整车约 70 像素长，靠脊梁、驾驶头、抱架、货架和两只推力筒五个大块辨认。')])
    if only in (None, 'callouts'):
        a = [('1', (-600, 0, 480), bx(100, 50)), ('2', (0, -110, 275), bx(170, 30)), ('3', (-600, -545, -120), bx(40, 130)), ('4', (-600, -470, -400), bx(50, 28)),
             ('5', (-1250, -430, 20), bx(110, 150)), ('6', (-1600, -235, -150), bx(70, 70)), ('7', (-770, -650, -530), bx(50, 40)), ('8', (0, -420, -110), bx(300, 120))]
        b = [('9', (1270, 600, 100), bx(110, 80)), ('10', (1215, 140, 262), bx(100, 34)), ('11', (810, 520, -10), bx(80, 60)), ('12', (652, 555, -230), bx(22, 80)),
             ('13', (-600, 610, -96), bx(22, 22)), ('14', (1530, 0, 275), bx(34, 34)), ('1', (600, 0, 480), bx(90, 50)), ('15', (1405, -330, 140), bx(34, 34))]
        c = [('3', (600, -545, -120), bx(40, 130)), ('4', (600, -470, -400), bx(50, 28)), ('16', (0, -565, -400), bx(220, 20)), ('17', (235, 0, 170), bx(40, 26))]
        fov = 34.
        rows = [[S.cell(0, '载货 · 近景 · 左舷后方 62 m', quarter(62, 212, 12), (-100, 0, -30), fov, 1500, 800, marks=a, people=True)],
                [S.cell(0, '载货 · 近景 · 右舷前方 60 m', quarter(60, 40, 10), (0, 0, -20), fov, 1500, 800, marks=b, people=True)],
                [S.cell(1, '空载 · 近景 · 左舷前下方 60 m', quarter(60, 320, -12), (0, 0, -60), fov, 1500, 800, marks=c)]]
        notes = [('1', '轨道小车：每台四只裸露驱动轮（朱橙轮毂）压在转运轨下翼缘上，整车吊在轨上。受力：轨 → 轮 → 颊板 → 鞍座 → 脊梁'),
                 ('2', '脊梁：一根 2.2 × 1.5 m 的银白箱梁，从动力笼一直到对接头，所有东西都挂在它上面'),
                 ('3', '抱臂：前后两道门架，肩梁穿在脊梁底下，两侧抱臂垂到货架底；上段外斜、下段垂直，臂上有白色护板和朝外的泊位灯'),
                 ('4', '叉趾和朱橙座垫：货架的底梁就坐在这四只座垫上，朱橙夹靴从两侧顶住立柱。担货方向 = 从下托、从侧夹、从上锁'),
                 ('5', '动力笼：两道开口环框加四根纵梁，是裸露的铁灰骨架；上半挂两只推进剂罐，下半是推力筒，中间留空，从后面看不是一堵墙'),
                 ('6', '筒形推力器：筒身用耳轴挂在后环框上，推力拉杆接前环框；喇叭口内侧一圈冷色光环'),
                 ('7', '检修支腿：四条，前后外撇，脚垫底面在 z = -575；只在检修位落地'),
                 ('8', '货架：独立模块，三跨两层，标准货件 4.0 × 3.45 × 2.1 m；留一格空位，两格是罐，避免一墙箱子'),
                 ('9', '短驾驶头：偏在右舷，斜风挡，窗下一条暖色斜面灯，檐下一条暖灯'),
                 ('10', '驾驶头与脊梁：两只钢领圈加两根斜吊杆，中间留 60 cm 缝，不是一个盒子贴另一个盒子'),
                 ('11', '走道和舱门：门 90 × 200 cm，走道扶手 110 cm'),
                 ('12', '爬梯：沿右前抱臂，梯级间距 30 cm，从支腿一直到走道'),
                 ('13', '泊位灯：四只，在抱臂外侧'),
                 ('14', '对接头和两只对接灯；后面一圈朱橙识别带'),
                 ('15', '左舷传感臂和信标，让船头左右不对称'),
                 ('16', '空载：货架拿掉后，底梁把前后门架连成一个完整托架，中间是通透的'),
                 ('17', '锁柱：四只，从上面扣住货架顶梁')]
        sheet('lighter_callouts.png', '港勤拖运器 · 受力连接、灯位和人尺度（黄框编号对应下方说明）', rows, notes)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
