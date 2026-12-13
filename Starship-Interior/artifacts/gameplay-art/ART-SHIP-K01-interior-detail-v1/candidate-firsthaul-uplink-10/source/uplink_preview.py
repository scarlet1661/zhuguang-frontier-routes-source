# ZG-K01-FIRSTHAUL-UPLINK-10: CPU clay model, crossing77 fixture (before) / relay_work.inl (after), same cameras, same light.
# NOT a client capture: grey by slot, one light, no engine materials, no shadows, estimated cameras, P1 originals as plain
# solids (blue-grey). Both sides are the triangles the compiled functions emit (uplink_cxx.py).
# Run:  python -B -X utf8 uplink_preview.py [approach|gantry|wings|buildings]      -> ../preview/*.png
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import uplink_kit as K
import uplink_build as B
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


def add_gantry(X_):
    for k, s in K.crown().items():
        if k.startswith('dish_'):
            continue
        if k.startswith('beacon_') and s[0] == 'seg':
            X_.add(box_tris((s[1], np.eye(3), np.array([60., 60., 60.]))), P1_RED); continue
        X_.add(box_tris(C.as_obb(s)), P1 * (.55 if k == 'roof' else 1.))
    X_.add(box_tris((K.V(3570, 0, 1050), np.eye(3), np.array([1300., 3400., 1060.]))), P1 * .45)          # hangar block (estimate)
    X_.add(box_tris((K.V(4873, 0, 1830), np.eye(3), np.array([3., 801., 121.]))), np.array([.75, .78, .76]))   # P1 berth sign face
    for a in K.DISH_Y:                                 # the P1 bowls (r <= 3.2 m), still loaded in the client
        Cc = K.dish_centre(a); ring = lambda r, t: Cc + K.D_AX * 110. * (r / 320.) ** 2 + (math.cos(t) * K.Y + math.sin(t) * K.B_AX) * r
        for i in range(24):
            u, v = i * math.pi / 12, (i + 1) * math.pi / 12
            for r0, r1 in ((0, 110), (110, 215), (215, 320)):
                X_.add([[ring(r0, u), ring(r1, u), ring(r1, v)], [ring(r0, u), ring(r1, v), ring(r0, v)]], P1 * 1.5)


def add_fan(X_):
    for k, s in K.radiator_p1().items():
        if s[0] == 'seg':
            a, b, r = s[1], s[2], s[3]; L = float(np.linalg.norm(b - a))
            X_.add(lathe(a, b - a, [(0, 0), (0, r), (L, r), (L, 0)], 8 if r < 100 else 16), P1_RED if k.startswith('band') else P1)
        else:
            X_.add(box_tris(C.as_obb(s)), P1 * 1.25 if '_' not in k[6:] else P1)
    for q in range(4):                                 # the four mast chords through the fan, and the P1 pod
        e = K.X * math.cos(q * math.pi / 2) + K.Y * math.sin(q * math.pi / 2)
        X_.add(box_tris((K.MAST + e * 707. + K.Z * 7000., np.eye(3), np.array([55., 55., 4600.]))), P1 * .8)
    X_.add(lathe(K.MAST + K.Z * 5100., K.Z, [(0, 0), (0, 940), (1800, 940), (1800, 0)], 16), P1 * .9)


def add_cabin(X_):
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


def context(*parts):
    X_ = Ctx()
    for p in parts:
        {'gantry': add_gantry, 'fan': add_fan, 'cabin': add_cabin}[p](X_)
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
    eye, at = np.asarray(eye, float), np.asarray(at, float); f = K.nrm(at - eye); r = K.nrm(np.cross(K.Z, f)); u = np.cross(f, r)     # the client frame is left-handed: +Y is screen left on the approach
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
            d.text((8, 6), ('改前 crossing77 现装' if which == 0 else '改后 UPLINK-10') + ' · ' + label, fill=(255, 255, 255), font=FONT(19), stroke_width=2, stroke_fill=(0, 0, 0))
            pair.append(im)
        rows.append(pair)
    Wt = max(p[0].width * 2 + 30 for p in rows); Ht = sum(p[0].height + 12 for p in rows) + 60 + 30 * len(notes)
    S = Image.new('RGB', (Wt, Ht), (16, 18, 20)); d = ImageDraw.Draw(S); y = 48
    d.text((12, 8), title + ' · CPU 灰模，非客户端实拍（按色槽分灰度、单光源无阴影、估算机位；蓝灰 = P1 原件）。黄框编号在两侧同一位置 = 改动处', fill=YEL, font=FONT(21))
    for a, b in rows:
        S.paste(a, (10, y)); S.paste(b, (20 + a.width, y)); y += a.height + 12
    for tg, text in notes:
        d.text((14, y), tg + '  ' + text, fill=(230, 230, 230), font=FONT(20)); y += 30
    os.makedirs(os.path.join(OUT, 'preview'), exist_ok=True); S.save(os.path.join(OUT, 'preview', name)); print(name, S.size)


def main(only=None):
    cx = CX.run(); part = lambda k, f: (cx[k][2][np.isin(cx[k][0], f)], cx[k][1][np.isin(cx[k][0], f)])
    B_ = lambda w, h: (w, h)
    Hc = B.HOUSE[0]; Dc = B.DRUM[0]; Rc = B.RADOME[0]; dish = B.VX + B.A_AX * 150.; mast = K.V(K.XM, B.MASTY, 5600.)
    fr = K.blade_frames(); at = lambda n, s, v, w: fr[n][0] + K.V(s, v, w) @ fr[n][1]
    Foot, Base = K.V(2800, 5100, 0), K.V(3500, 8800, 0); Run = K.nrm(Base - Foot); Nw = np.cross(Run, K.Z)
    ww = lambda u, z, dp: Foot + Run * u + K.Z * z + Nw * dp
    mod = lambda a, v, dp: K.V(-8100 + dp, 12000 + a, 4000 + v)
    P = K.V(4470.9473, 8033.0566, 1757.264); Span = K.V(.9180891, .35697466, .17228313); Out = K.V(.36239338, -.93202525, 0.); Top = K.V(-.16057222, -.06243426, .98504746)
    wp = lambda u, v, dp: P + Span * u + Top * v + Out * dp
    # ------------------------------------------------------------ the approach, everything in one frame
    if only in (None, 'approach'):
        def seat(d, fov, k):
            m = [('1', dish, B_(46 * k, 46 * k)), ('2', Dc + K.Z * 500., B_(26 * k, 30 * k)), ('3', Rc, B_(26 * k, 28 * k)), ('4', mast + K.Z * 300., B_(12 * k, 52 * k)),
                 ('5', at(4, 3800, 0, 0), B_(110 * k, 100 * k)), ('6', ww(1900, 1600, 100), B_(80 * k, 34 * k))]
            return ('进近线 %d m · 座位高度，视场 %d°（1920 宽 90° 的座位画面放大 %.1f 倍）' % (d, fov, 1200. / 1920. / math.tan(math.radians(fov / 2))),
                    (4870 + d * 100, 0, 1900), (4870, 5200, 4300), fov, 1200, 640, 2, 1, m)
        views = [seat(500, 44, .5), seat(245, 76, .78), seat(150, 96, 1.0),
                 ('侧背面 · 从站体一侧回看（桅杆后上方，推翻正面用）', (-9000, 30000, 14000), (3000, 9000, 5200), 62., 1200, 640, 2, 1,
                  [('1', dish, B_(40, 40)), ('5', at(0, 3800, 0, 0), B_(120, 90)), ('7', mod(0, 600, 0), B_(70, 50))])]
        notes = [('1', '主天线：一只 18 m 反射面，方位偏向桅杆一侧 40°、仰角 38°，不再正对来船；背架、俯仰齿弧、配重、四脚馈源架都露在外面，顶到 70 m'),
                 ('2', '中间的 P1 小盘包进一只深色转发器鼓，鼓顶是三只朝向不同的喇叭和鞭天线'),
                 ('3', '右边的 P1 小盘包进天线罩（裙座 + 球壳），4 是带拉杆的格构桅、两只链路鼓和一只障碍灯。四件四种、高低不一，重心在桅杆一侧'),
                 ('5', '散热翼：P1 平板两侧各加一幅折叠幕（偶数翼折深 1.2 m，奇数翼 2.5 m），上下缘是总管，翼外有两根展开撑杆回到另一只轴环，奇数翼上下缘加斜 40° 的襟翼，环形总管和立管回到站体'),
                 ('6', '转接楼：整面落地大窗改成三层 3.3 m 的小窗（60×80），加楼梯间、披屋、排气筒，高低错落；只留 3 只亮窗和门头小灯'),
                 ('7', '通信舱立面：20 只 1.9 m 大窗改成控制室一排小窗、泵房、货舱口和检修廊；屋顶加机房、冷却筒、排气筒和栏杆')]
        sheet('uplink_approach_clay.png', '进近全景', context('gantry', 'fan', 'cabin'), part('old', (0, 1, 2)), part('new', (0, 1, 2)), views, notes)
    # ------------------------------------------------------------ antenna field
    if only in (None, 'gantry'):
        views = [('正面 · 进近线 245 m 放大到整架', (4870 + 24500, 0, 1900), (3975, 0, 5200), 16., 1100, 640, 2, 1,
                  [('1', dish, B_(170, 170)), ('2', Dc + K.Z * 520., B_(80, 110)), ('3', Rc + K.Z * 80., B_(100, 100)), ('4', mast + K.Z * 250., B_(40, 190))]),
                 ('背面 · 从机库屋面后上方回看（推翻正面用）', (-2600, -3600, 7600), (3975, 300, 5300), 42., 1100, 640, 2, 1,
                  [('1', dish, B_(150, 150)), ('5', B.PE - B.A_AX * 200., B_(80, 80)), ('4', mast + K.Z * 250., B_(40, 170))]),
                 ('桅杆一侧 · 沿梁看过去（看主次和错位）', (5600, 9200, 5600), (3975, 0, 5300), 40., 1100, 640, 2, 1,
                  [('1', dish, B_(170, 190)), ('6', K.V(3975, 2050, 4980), B_(90, 80))]),
                 ('主天线座 · 约 22 m（门、平台、爬梯是人的尺度）', (5350, -500, 5350), (3975, 1150, 5150), 50., 1100, 640, 2, 1,
                  [('7', K.V(3915, 1040, 4800), B_(46, 80)), ('5', B.PE, B_(150, 130)), ('6', K.V(4095, 760, 4980), B_(60, 110))]),
                 ('天线罩和格构桅 · 约 20 m', (5500, -900, 5250), (3975, -1750, 5250), 52., 1100, 640, 2, 1,
                  [('3', Rc, B_(190, 190)), ('4', K.V(3975, B.MASTY, 5850), B_(60, 110)), ('8', K.V(3975, B.MASTY, 4760), B_(150, 46))])]
        notes = [('1', '18 m 反射面（P1 小盘 6.4 m）：五环面板，背面十二根肋、两道环梁；正面看是一只朝左上方的椭圆，不是三只朝着人的圆'),
                 ('2', '转发器鼓：直径 7.7 m，两道箍、锥顶、检修口；三只喇叭大小和朝向都不同'),
                 ('3', '天线罩：直径 9.6 m 球壳坐在裙座上，赤道箍和底法兰；检修口朝梁上的平台'),
                 ('4', '格构桅：四肢 0.9 m 见方，高 16 m，每 1.8 m 一道缀条；链路鼓两只、鞭天线、障碍灯（唯一的桅顶灯）'),
                 ('5', '俯仰机构：轭架两臂、俯仰轴承、齿弧和驱动箱、两块配重；波导沿轭臂下到座内'),
                 ('6', '受力：座子四角各一根 40 cm 斜撑落到梁弦杆（外侧落在塔顶节点），不再是三根细支柱顶着盘'),
                 ('7', '人的尺度：90×200 的门、门头小灯、110 cm 栏杆、30 cm 一档的爬梯，从桁架内走道上来'),
                 ('8', '桅杆拉杆：前后四根落在撑梁两端，沿梁两根落在塔顶和锚梁，各带一只花篮螺丝')]
        sheet('uplink_gantry_clay.png', '天线场', context('gantry'), part('old', 1), part('new', 1), views, notes)
    # ------------------------------------------------------------ wings
    if only in (None, 'wings'):
        fan = K.MAST + K.Z * 7700.
        views = [('进近方向 · 距扇心约 370 m，放大到整扇', (33975, 0, 2000), fan, 26., 1100, 660, 2, 1,
                  [('1', at(4, 3800, 0, 0), B_(100, 90)), ('2', at(4, 3600, 3050, 0), B_(100, 30)), ('3', fan + K.Z * 2750., B_(60, 30))]),
                 ('背面 · 从站内一侧回看整扇（推翻正面用）', (-26000, 30000, 12000), fan, 26., 1100, 660, 2, 1,
                  [('1', at(0, 3800, 0, 0), B_(100, 90)), ('2', at(6, 3600, 3050, 0), B_(100, 30))]),
                 ('沿 3 号翼翼尖回看 · 看厚度和折幕', at(3, 9600, 1500, 2600), at(3, 3600, 0, 0), 40., 1100, 660, 2, 1,
                  [('1', at(3, 5500, 0, 300), B_(150, 120)), ('4', at(3, 6800, 0, 0), B_(40, 200))]),
                 ('4 号翼根部 · 约 25 m（铰座、环形总管、立管、泵撬）', at(4, 2500, -1500, 2300), at(4, 950, -2100, 250), 55., 1100, 660, 2, 1,
                  [('5', at(4, 900, -2340, 0), B_(70, 60)), ('3', at(4, 905, -2295, 300), B_(130, 30)), ('6', at(4, 1007, -800, 417), B_(40, 200)), ('7', at(4, 924, -2420, 383), B_(80, 70))]),
                 ('5 号翼（奇数，吊在上轴环）下缘和撑杆 · 约 60 m', at(5, 3800, -5200, 4200), at(5, 2800, -2700, 0), 48., 1100, 660, 2, 1,
                  [('2', at(5, 2776, -2900, 0), B_(190, 60)), ('1', at(5, 4000, -1500, 300), B_(120, 80))])]
        notes = [('1', '折叠幕：每翼两幅，各十块 5.8 m 的板折成锯齿，折缝有铰轴和拉杆；偶数翼总厚 3.4 m、奇数翼 6.0 m（P1 平板 0.5 m）。相邻板用两种灰，正对时是竖向明暗条，不再是一块平墙'),
                 ('2', '展开撑杆：每翼两根 30 cm 撑杆从另一只轴环斜拉到翼缘 28 m 和 45 m 处，偶数翼在上、奇数翼在下，翼的外形从矩形变成带斜撑的三角。奇数翼上下缘另有三块 9 m 深的襟翼，向两侧各斜 40°，整翼像一片扭转的叶片'),
                 ('3', '环形总管：上轴环下一圈供液、下轴环上一圈回液，每翼根部一只接头'),
                 ('4', '翼缘总管沿上下缘走到翼尖，翼尖一只封头'),
                 ('5', '铰座：座块两侧夹板加销轴，偶数翼坐在下轴环、奇数翼吊在上轴环；另一端是拉杆和供液管'),
                 ('6', '立管：四根总管（一根橙色）在 4、5 号翼之间沿桅杆上下，七道管卡，离 P1 桅杆舱 36 cm 以上'),
                 ('7', '泵撬坐在下轴环上，正对 P1 桁架鞍座和桁架里通往通信舱的 P1 管')]
        sheet('uplink_wings_clay.png', '散热翼', context('fan'), part('old', 0), part('new', 0), views, notes)
    # ------------------------------------------------------------ buildings
    if only in (None, 'buildings'):
        L = float(np.linalg.norm(Base - Foot))
        views = [('转接楼正面 · 约 50 m', ww(L / 2, 1700, 5000), ww(L / 2, 1560, 0), 44., 1100, 520, 2, 1,
                  [('1', ww(730, 1620, 210), B_(70, 190)), ('2', ww(2575, 1200, 250), B_(150, 70)), ('3', ww(1200, 1640, 60), B_(50, 60)), ('4', ww(300, 1700, 100), B_(60, 200))]),
                 ('转接楼侧上方 · 从进近一侧斜看（看进出和屋面）', ww(L + 1500, 3300, 3400), ww(L / 2, 1500, 0), 40., 1100, 520, 2, 1,
                  [('1', ww(730, 1900, 210), B_(60, 150)), ('2', ww(2575, 1300, 250), B_(170, 80))]),
                 ('通信舱立面 · 约 75 m', mod(-300, 700, 7500), mod(0, 400, 0), 44., 1100, 560, 2, 1,
                  [('5', mod(1250, 485, 150), B_(130, 34)), ('6', mod(-1850, -615, 260), B_(56, 62)), ('7', mod(-590, 60, 110), B_(140, 26)), ('8', mod(600, 2050, -300), B_(120, 70))]),
                 ('通信舱背面上方 · 看屋顶设备（推翻正面用）', K.V(-14500, 8500, 8600), K.V(-9300, 12200, 5400), 46., 1100, 560, 2, 1,
                  [('8', K.V(-8800, 12300, 6000), B_(300, 110))]),
                 ('斜连接段 · 约 60 m', wp(-300, 500, 6000), wp(0, 0, 500), 40., 1100, 420, 2, 1,
                  [('9', wp(0, 205, 572), B_(400, 30)), ('10', wp(-365, -104, 520), B_(26, 40))])]
        notes = [('1', '楼梯间：4.2 m 宽、凸出 1.5 m、高出檐口 2.6 m，三只 45 cm 舷窗标出三层平台，底下一扇 90×200 的门'),
                 ('2', '披屋：10.5 m 长、3.85 m 高的修理间，卷帘、门、两只小窗；屋面上冷凝机组、气瓶和 110 cm 栏杆，二层有门通屋面'),
                 ('3', '窗：原来 18 只 131×150 的大窗连成一条带，现在 14 只 60×80 的小窗按房间分组，只亮 2 只'),
                 ('4', '左端是管架和排气筒（风机箱在墙脚，筒顶高出檐口 3 m），右端是高百叶和门：是工作站房，不是办公楼'),
                 ('5', '控制室：17 m × 3 m 的挑出体块，九只小窗亮三只，底下五只牛腿'),
                 ('6', '泵房：6.6 × 7.3 m、凸出 2.6 m，门、两只小窗，三根立管上屋面；旁边是货舱口和 P1 补给臂根部'),
                 ('7', '检修廊：18 m 长，栏杆 110 cm，两扇门各一只门头灯'),
                 ('8', '屋顶：机房、两只冷却筒、带箍排气筒、鞭天线、沿口栏杆；冷却百叶只留左半'),
                 ('9', '斜连接段：5 只 3 m 长窗（2 只常亮）改成每跨两只 45 cm 舷窗，共亮 2 只；橙色跨标缩到 120×22 且不再发光'),
                 ('10', '门只留两跨，另三跨是接口板；门头灯 5 只减到 2 只')]
        sheet('uplink_buildings_clay.png', '转接楼、通信舱与斜连接段', context('cabin'), part('old', 2), part('new', 2), views, notes)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
