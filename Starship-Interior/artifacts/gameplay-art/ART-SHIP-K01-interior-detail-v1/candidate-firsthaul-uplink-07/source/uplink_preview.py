# ZG-K01-FIRSTHAUL-UPLINK-07: CPU clay model, arcade69 skin (before) / relay_work.inl (after), same cameras, same light.
# NOT a client capture: grey by slot, one light, no engine materials, estimated cameras, P1 originals as plain solids
# (blue-grey). Both sides are the triangles the compiled functions emit (uplink_cxx.py).
# Run:  python -B -X utf8 uplink_preview.py      -> ../preview/*.png
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import uplink_kit as K
import uplink_cxx as CX
import uplink_check as C

GREY = [.20, .30, .43, .74, .56, .62, .25, 1., 1.]      # Seal HardSteel Primer Porcelain Edge Mark Glass (Lamp, Frost glow)
GLOW = {7: (1.0, .80, .46), 8: (.66, .93, 1.0)}
P1 = np.array([.27, .33, .41]); P1_RED = np.array([.55, .20, .17]); MARK = np.array([.80, .43, .18])
LIGHT = K.nrm((.55, .35, .76)); SKY = np.array([.035, .045, .06])


def box_tris(o):
    c, A, h = o; t = []
    for a in range(3):
        for s in (-1, 1):
            n = A[a] * h[a] * s; u, v = A[(a + 1) % 3] * h[(a + 1) % 3], A[(a + 2) % 3] * h[(a + 2) % 3]
            q = [c + n - u - v, c + n + u - v, c + n + u + v, c + n - u + v]; t += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    return t


def lathe(c, ax, prof, n=24):
    """surface of revolution about ax through c; prof = [(station, radius)]"""
    ax = K.nrm(ax); s = K.nrm(np.cross(ax, K.Z) if abs(ax[2]) < .9 else np.cross(ax, K.X)); t = np.cross(ax, s); T = []
    ring = lambda st, r, u: np.asarray(c, float) + ax * st + (s * math.cos(u) + t * math.sin(u)) * r
    for (s0, r0), (s1, r1) in zip(prof, prof[1:]):
        for i in range(n):
            u, v = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            T += [[ring(s0, r0, u), ring(s0, r0, v), ring(s1, r1, v)], [ring(s0, r0, u), ring(s1, r1, v), ring(s1, r1, u)]]
    return T


class Ctx:
    def __init__(self):
        self.T, self.col = [], []

    def add(self, tris, colour=P1):
        self.T.extend(tris); self.col.extend([colour] * len(tris))

    def done(self):
        return np.array(self.T), np.array(self.col)


def context_gantry():
    X_ = Ctx()
    for k, s in K.crown().items():
        if k.startswith('beacon_') and s[0] == 'seg':
            X_.add(box_tris((s[1], np.eye(3), np.array([60., 60., 60.]))), P1_RED); continue
        X_.add(box_tris(C.as_obb(s)), P1 * (.55 if k == 'roof' else 1.))
    X_.add(box_tris((K.V(3570, 0, 1050), np.eye(3), np.array([1300., 3400., 1060.]))), P1 * .45)
    for a in K.DISH_Y:                                 # P1 bowl (r <= 3.2 m), the part the skin never replaced
        Cc = K.dish_centre(a); ring = lambda r, t: Cc + K.D_AX * 110. * (r / 320.) ** 2 + (math.cos(t) * K.Y + math.sin(t) * K.B_AX) * r
        for i in range(24):
            u, v = i * math.pi / 12, (i + 1) * math.pi / 12
            for r0, r1 in ((0, 110), (110, 215), (215, 320)):
                X_.add([[ring(r0, u), ring(r1, u), ring(r1, v)], [ring(r0, u), ring(r1, v), ring(r0, v)]], P1 * 1.5)
    return X_.done()


def context_fan():
    X_ = Ctx()
    for k, s in K.radiator_p1().items():
        if s[0] == 'seg':
            a, b, r = s[1], s[2], s[3]; L = float(np.linalg.norm(b - a))
            X_.add(lathe(a, b - a, [(0, 0), (0, r), (L, r), (L, 0)], 8 if r < 100 else 16), P1_RED if k.startswith('band') else P1)
        else:
            X_.add(box_tris(C.as_obb(s)), P1 * 1.25 if '_' not in k[6:] else P1)
    for q in range(4):                                 # the four mast chords (10 m square on its corners, 1.1 m rods) through the fan
        e = K.X * math.cos(q * math.pi / 2) + K.Y * math.sin(q * math.pi / 2)
        X_.add(box_tris((K.MAST + e * 707. + K.Z * 7700., np.eye(3), np.array([55., 55., 3900.]))), P1 * .8)
    return X_.done()


def context_cabin():
    X_ = Ctx()
    for k, s in C.cabin_seats().items():
        if 'tank' not in k:
            X_.add(box_tris(C.as_obb(s)), P1 if 'ServiceModule' in k else P1 * .6)
    T = K.TANK
    X_.add(lathe(T, K.Y, [(-400, 0), (-400, 550), (-340, 700), (-240, 700), (-240, 725), (-180, 725), (-180, 700), (180, 700), (180, 725), (240, 725),
                          (240, 700), (340, 700), (400, 550), (400, 0)]), P1_RED)
    X_.add(lathe(T, K.Y, [(370, 150), (630, 150)], 12), P1 * .7)
    for y in (10100., 13900.):
        X_.add(box_tris((K.V(-9500, y, 5145), np.eye(3), np.array([500., 250., 150.]))), P1 * .7)
    for a, z in ((-354., 3250.), (354., 3250.), (0., 3604.), (0., 2896.)):     # the four chords of the P1 supply boom
        p, q = K.V(-8160, 12000 + a, z), K.V(-5850, 12000 + a, z + 150.)
        X_.add(box_tris(C.as_obb(K.beam_obb(p, q, 60.))), P1 * .8)
    return X_.done()


def colours(slot):
    c = np.zeros((len(slot), 3)); e = np.zeros(len(slot), bool)
    for s in range(9):
        m = slot == s
        if s in GLOW:
            c[m] = GLOW[s]; e[m] = True
        elif s == 5:
            c[m] = MARK
        else:
            c[m] = GREY[s]
    return c, e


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
    shade = np.where(glow[:, None], col, col * (.30 + .70 * np.clip(n @ LIGHT, 0, 1))[:, None])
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


FONT = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
YEL = (255, 235, 60)


def sheet(name, title, ctx, old, new, views, notes):
    """views: (label, eye, at, fov, W, H, supersample, upscale, [(tag, point, half box px)])"""
    rows = []
    for label, eye, at, fov, W, H, ss, up, marks in views:
        cam = camera(eye, at, fov, W * ss, H * ss); pair = []
        for which, (tris, slot) in enumerate((old, new)):
            col, glow = colours(slot)
            a = render(cam, np.concatenate([ctx[0], tris]), np.concatenate([ctx[1], col]), np.concatenate([np.zeros(len(ctx[0]), bool), glow]))
            im = to_img(a, ss, up); d = ImageDraw.Draw(im)
            for tg, pt, hb in marks:
                x, y, _ = project(cam, np.asarray(pt, float)); x, y = x / ss * up, y / ss * up
                d.rectangle((x - hb[0], y - hb[1], x + hb[0], y + hb[1]), outline=YEL, width=2)
                d.text((x - hb[0] + 3, y - hb[1] - 27), tg, fill=YEL, font=FONT(22), stroke_width=2, stroke_fill=(0, 0, 0))
            d.text((8, 6), ('改前 arcade69 现装' if which == 0 else '改后 UPLINK-07') + ' · ' + label, fill=(255, 255, 255), font=FONT(19), stroke_width=2, stroke_fill=(0, 0, 0))
            pair.append(im)
        rows.append(pair)
    Wt = max(p[0].width * 2 + 30 for p in rows); Ht = sum(p[0].height + 12 for p in rows) + 60 + 30 * len(notes)
    S = Image.new('RGB', (Wt, Ht), (16, 18, 20)); d = ImageDraw.Draw(S); y = 48
    d.text((12, 8), title + ' · CPU 灰模，非客户端实拍（按色槽分灰度、单光源、估算机位；蓝灰 = P1 原件）。黄框编号在两侧同一位置 = 改动处', fill=YEL, font=FONT(21))
    for a, b in rows:
        S.paste(a, (10, y)); S.paste(b, (20 + a.width, y)); y += a.height + 12
    for tg, text in notes:
        d.text((14, y), tg + '  ' + text, fill=(230, 230, 230), font=FONT(20)); y += 30
    os.makedirs(os.path.join(OUT, 'preview'), exist_ok=True); S.save(os.path.join(OUT, 'preview', name)); print(name, S.size)


def main(only=None):
    cx = CX.run(); part = lambda k, f: (cx[k][2][cx[k][0] == f], cx[k][1][cx[k][0] == f])
    B_ = lambda w, h: (w, h)
    # ------------------------------------------------------------ gantry
    if only in (None, 'gantry'):
        m = {'1': ((4140, 2290, 3650), B_(34, 110)), '2': ((4140, 2180, 2600), B_(46, 60)), '3': ((4140, 1990, 2640), B_(60, 50)), '4': ((4140, 1980, 4170), B_(46, 46)),
             '5': ((4140, 2290, 4500), B_(34, 34)), '6': ((4140, -1990, 2640), B_(60, 50))}
        def far(d, up, w, h, scale):
            fov = 2 * math.degrees(math.atan(w / 1920.))
            marks = [(k, p, (hb[0] * scale, hb[1] * scale)) for k, (p, hb) in m.items() if k in '1236']
            return ('正面 %d m · 1920 宽 90° 视场的座位像素放大 %d 倍' % (d, up), (3975 + d * 100, 0, 2000), (3975, 0, 3800), fov, w, h, 4, up, marks)
        mk = lambda keys, sc=1.: [(k, m[k][0], (m[k][1][0] * sc, m[k][1][1] * sc)) for k in keys]
        views = [far(300, 4, 230, 150, .16 * 4 / 2.1), far(145, 2, 460, 300, .33 * 2 / 2.1),
                 ('右塔正面 · 约 20 m（能否读懂受力）', (6000, 1500, 3500), (3975, 2200, 3450), 58., 900, 620, 2, 1, mk('12345', 1.)),
                 ('侧背面 · 从屋面后上方看右塔和右腿（推翻正面用）', (2300, 4300, 4700), (3975, 2150, 3300), 55., 900, 620, 2, 1,
                  [('1', (3810, 2290, 3650), B_(60, 110)), ('2', (3855, 2180, 2600), B_(60, 60)), ('7', (3896, 2108, 2650), B_(18, 90))]),
                 ('左塔底与踏步 · 约 13 m', (5150, -1250, 2950), (3975, -2150, 2800), 55., 900, 560, 2, 1, [('6', (4140, -1990, 2640), B_(90, 60)), ('2', (4140, -2180, 2600), B_(60, 80))]),
                 ('梁端和右盘 · 约 16 m', (5450, 1150, 4250), (3975, 1950, 4400), 55., 900, 560, 2, 1, [('4', (4140, 1980, 4170), B_(80, 80)), ('5', (4140, 2290, 4500), B_(44, 60))])]
        notes = [('1', '塔身：06 是前后两根 1 m 立柱，正面只有 1 m 宽。现在加两根内弦杆成四肢格构塔，正面 3.2 m 宽，面内有横缀和斜缀，300 m 处约 10 个像素'),
                 ('2', '塔底：内弦杆一直落到屋面底座，底座间有系梁和交叉撑；斜撑穿过处是节点箱和销轴。原来塔脚悬在 29 m 高的膝部，下面是空的'),
                 ('3', '斜撑：套管截面从 64 加到 72×110，仍落在屋面支座和销轴上，橙色腿标保留'),
                 ('4', '梁端：内弦杆到下弦之间一根 44 cm 斜撑，梁和塔之间有了刚接的样子；06 那根 34 cm 小角撑撤掉'),
                 ('5', '塔顶和塔脚各一块腹板，把两肢连成整体；中段仍透空，左塔内直梯和右塔立管照旧'),
                 ('6', '左腿踏步保留，穿过塔底处踏板收窄让开弦杆，扶手统一到踏面上 110 cm'),
                 ('7', '右塔馈线改沿内弦杆内侧下到底座上的接线盒，两道管卡；原来走斜撑顶面，会被新弦杆截断')]
        sheet('uplink_gantry_clay.png', '接收高架', context_gantry(), part('old', 1), part('new', 1), views, notes)
    # ------------------------------------------------------------ radiator fan
    if only in (None, 'fan'):
        fr = K.blade_frames(); at = lambda n, s, v, w: fr[n][0] + K.V(s, v, w) @ fr[n][1]
        fan = K.MAST + K.Z * 7700.
        views = [('进近方向 · 距扇心约 370 m，放大到整扇（4 号片结构面朝外，0 号片散热面朝外）', (33975, 0, 2000), fan, 26., 900, 600, 2, 1,
                  [('1', at(4, 3800, 0, -150), B_(80, 70)), ('5', at(0, 3800, 0, 40), B_(70, 60)), ('4', at(4, 900, 3000, 0), B_(26, 40))]),
                 ('背面 · 从站内一侧回看整扇（推翻正面用）', (-26000, 30000, 12000), fan, 26., 900, 600, 2, 1,
                  [('1', at(0, 3800, 0, -150), B_(80, 70)), ('5', at(4, 3800, 0, 40), B_(70, 60))]),
                 ('4 号片结构面 · 约 75 m', at(4, 3600, 600, -7500), at(4, 3800, 0, 0), 46., 900, 600, 2, 1,
                  [('1', at(4, 3287, 1200, -200), B_(120, 26)), ('2', at(4, 930, 0, -100), B_(34, 150)), ('3', at(4, 6740, 0, -84), B_(22, 150)), ('6', at(4, 4409, -2290, -84), B_(110, 18))]),
                 ('4 号片根部（集热端）· 约 16 m', at(4, 2100, 500, -1500), at(4, 950, 100, -60), 60., 900, 600, 2, 1,
                  [('2', at(4, 932, 600, -94), B_(90, 60)), ('1', at(4, 1000, 1200, -200), B_(80, 70))]),
                 ('2 号片片尖沿片身回看 · 看厚度', at(2, 9200, 900, -1500), at(2, 3800, 0, -100), 34., 900, 600, 2, 1,
                  [('1', at(2, 5531, 1200, -130), B_(90, 40)), ('3', at(2, 6740, 0, -84), B_(40, 120))]),
                 ('4 号片上端与轴环 · 约 30 m', at(5, 2600, 3200, -2400), at(4, 900, 2900, 0), 50., 900, 600, 2, 1,
                  [('4', at(4, 890, 2850, 0), B_(40, 120))])]
        notes = [('1', '结构面：每片背面两根渐变桁梁（根部离片面 2.9 m，片尖 1.0 m），立杆落在分段缝上，五道横系杆加交叉撑；背板改深色。原来两面都是同一套贴片，没有骨架'),
                 ('2', '集热端：根部一只歧管箱包住 P1 根管，背面供回两根集管、每排一只阀、一台回路泵。正面是检修盖板和原来的 5 只橙色标记'),
                 ('3', '散热端：片尖一根回流集管落在托座上，上下两只回弯'),
                 ('4', '根部受力：偶数片坐在下轴环上（座块加销轴），另有一根拉杆和冷却液供管接到上轴环；奇数片反过来。P1 原件每片只有一个角连着轴环'),
                 ('5', '散热面：20 块贴片的位置、大小和配色不变，去掉 57 cm 大倒角和内收包边；流道和毛细回流条保留。5 条分段缝贯通全高'),
                 ('6', '回路导管：供液沿上缘、回液沿下缘，过每道分段缝有一只管卡；分段缝背面是竖肋，上下各一只锁扣')]
        sheet('uplink_fan_clay.png', '散热阵列', context_fan(), part('old', 0), part('new', 0), views, notes)
    # ------------------------------------------------------------ module, tank, trunk
    if only in (None, 'cabin'):
        T = K.TANK
        P = K.V(4470.9473, 8033.0566, 1757.264); Span = K.V(.9180891, .35697466, .17228313); Out = K.V(.36239338, -.93202525, 0.); Top = K.V(-.16057222, -.06243426, .98504746)
        wp = lambda u, v, dp: P + Span * u + Top * v + Out * dp
        Foot, Base = K.V(2800, 5100, 0), K.V(3500, 8800, 0); Run = K.nrm(Base - Foot); Nw = np.cross(Run, K.Z)
        ww = lambda u, z, dp: Foot + Run * u + K.Z * z + Nw * dp
        mod = lambda a, y, dp: K.V(-8100 + dp, 12000 + a, 4000 + y)
        views = [('红罐 · 进近方向约 150 m', (5000, 6500, 5600), T + K.Y * 300., 13., 900, 520, 2, 1,
                  [('1', T - K.Y * 480., B_(46, 110)), ('2', T + K.Y * 500., B_(44, 110)), ('3', T + K.Z * 745., B_(110, 16))]),
                 ('红罐 · 外端侧背面约 28 m（推翻正面用）', T + K.V(-1700, -2300, 1100), T + K.Y * 100., 52., 900, 560, 2, 1,
                  [('1', T - K.Y * 560., B_(120, 120)), ('2', T + K.V(-560, 500, 560), B_(70, 60)), ('3', T + K.V(0, 0, 745), B_(120, 18))]),
                 ('通信舱立面 · 约 70 m', mod(-500, 300, 7000), mod(0, 100, 0), 42., 900, 480, 2, 1,
                  [('4', mod(-766, 0, 60), B_(150, 30)), ('5', mod(0, -620, 60), B_(60, 50))]),
                 ('斜连接段 · 约 60 m', wp(-300, 500, 6000), wp(0, 0, 500), 40., 900, 420, 2, 1, [('6', wp(1384, 0, 560), B_(26, 110)), ('7', wp(550 + 185, -104, 520), B_(26, 34))]),
                 ('斜连接段一跨 · 约 9 m', wp(60, 0, 1450), wp(120, -20, 500), 55., 900, 520, 2, 1, [('7', wp(185, -104, 520), B_(60, 110)), ('8', wp(0, 205, 572), B_(160, 40))]),
                 ('长窗墙 · 约 45 m', ww(1900, 1900, 4500), ww(1883, 1495, 0), 46., 900, 380, 2, 1, [('8', ww(1569, 1631, 120), B_(120, 34)), ('7', ww(941, 1245, 100), B_(26, 40))])]
        notes = [('1', '红罐外端：P1 原件是直径 14 m、长 8 m 的平头圆柱。现在外端加一只碟形封头、法兰圈和人孔盖，读作一只压力容器'),
                 ('2', '红罐内端：锥形颈裙接到通信舱端墙，包住 P1 那根短管；内侧箍带上 4 根托架纵梁落到端墙垫板。原来罐和舱之间只有一根管'),
                 ('3', '罐身 8 条纵向箍带压在两道箍带之间；顶上一根排气管从外封头走到舱墙，两只托座'),
                 ('4', '通信舱立面：两排窗改到 5 m 层距（和 P1 背面窗带一致），窗高统一到 150 cm；20 只窗的平面位置、宽度和亮窗不变'),
                 ('5', 'P1 补给臂根部：三根弦杆原来直接戳进立面（两根中柱还和上弦撞在一起）。现在是三只弦杆座加三根系板，中柱在其上方收住'),
                 ('6', '斜连接段两端各三道波纹肋，读作伸缩节；走道下那 8 条斜托片撤掉'),
                 ('7', '检修门统一到 90×200 cm（原 150×180 和 150×196）；斜连接段门上小灯原来埋在走道台肩里，现在移到门楣上'),
                 ('8', '走道窗高 64 → 90 cm，长窗墙窗高 284 → 150 cm，18 只窗的平面位置、宽度和亮窗不变')]
        sheet('uplink_cabin_clay.png', '通信舱、红罐与斜连接段', context_cabin(), part('old', 2), part('new', 2), views, notes)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
