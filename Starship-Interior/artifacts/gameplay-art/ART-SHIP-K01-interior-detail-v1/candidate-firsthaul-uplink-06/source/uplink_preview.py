# ZG-K01-FIRSTHAUL-UPLINK-06: CPU schematic, current skin (before) / relay_work.inl (after), same cameras.
# NOT a client capture: flat slot colours, one light, no engine materials, estimated cameras, P1 solids as plain boxes.
# Both sides are the triangles the compiled functions emit (uplink_cxx.py). Run:  python -B -X utf8 uplink_preview.py
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import uplink_kit as K
import uplink_cxx as CX
import uplink_check as C

SLOT = [(.013, .024, .037), (.048, .084, .111), (.139, .234, .278), (.421, .433, .411), (.26, .305, .318), (.727, .298, .117), (.059, .136, .174)]
GLOW = {7: (1.0, .78, .42), 8: (.62, .92, 1.0)}
CTX = {'dark': (.03, .034, .038), 'amber': (.80, .47, .06), 'hull': (.42, .45, .44), 'white': (.72, .72, .69), 'roof': (.085, .10, .115), 'red': (.9, .12, .08),
       'block': (.11, .13, .15)}
LIGHT = K.nrm((.55, .35, .76)); SKY = np.array([.17, .23, .31])


def box_tris(o):
    c, A, h = o; t = []
    for a in range(3):
        for s in (-1, 1):
            n = A[a] * h[a] * s; u, v = A[(a + 1) % 3] * h[(a + 1) % 3], A[(a + 2) % 3] * h[(a + 2) % 3]
            q = [c + n - u - v, c + n + u - v, c + n + u + v, c + n - u + v]; t += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    return t


def context_gantry():
    T, col = [], []
    def add(tris, name):
        T.extend(tris); col.extend([CTX[name]] * len(tris))
    for k, s in K.crown().items():
        if k.startswith('beacon_') and s[0] == 'seg':
            add(box_tris((s[1], np.eye(3), np.array([60., 60., 60.]))), 'red'); continue
        add(box_tris(C.as_obb(s)), 'roof' if k == 'roof' else 'amber' if k.startswith('strut') else 'hull' if k[:4] in ('diag', 'stan', 'pede') else 'dark')
    add(box_tris((K.V(3570, 0, 1050), np.eye(3), np.array([1300., 3400., 1060.]))), 'block')
    for a in K.DISH_Y:                                 # P1 bowl (r <= 3.2 m), the part the skin never replaced
        Cc = K.dish_centre(a); ring = lambda r, t: Cc + K.D_AX * 110. * (r / 320.) ** 2 + (math.cos(t) * K.Y + math.sin(t) * K.B_AX) * r
        for i in range(24):
            u, v = i * math.pi / 12, (i + 1) * math.pi / 12
            for r0, r1 in ((0, 110), (110, 215), (215, 320)):
                add([[ring(r0, u), ring(r1, u), ring(r1, v)], [ring(r0, u), ring(r1, v), ring(r0, v)]], 'white')
    return np.array(T), np.array(col)


def context_cabin():
    T, col = [], []
    for k, s in C.cabin_seats().items():
        o = C.as_obb(s); T.extend(box_tris(o)); col.extend([CTX['hull' if 'ServiceModule' in k else 'block']] * 12)
    return np.array(T), np.array(col)


def colours(slot):
    c = np.zeros((len(slot), 3)); e = np.zeros(len(slot), bool)
    for s in range(9):
        m = slot == s
        if s in GLOW:
            c[m] = GLOW[s]; e[m] = True
        else:
            c[m] = np.array(SLOT[s]) * 2.6
    return c, e


def camera(eye, at, fov, W, H):
    eye, at = np.asarray(eye, float), np.asarray(at, float); f = K.nrm(at - eye); r = K.nrm(np.cross(f, K.Z)); u = np.cross(r, f)
    return eye, np.array([r, u, f]), (W / 2) / math.tan(math.radians(fov) / 2), W, H


def project(cam, P):
    eye, R, f, W, H = cam; q = (P - eye) @ R.T; z = np.maximum(q[..., 2], 1.)
    return W / 2 + f * q[..., 0] / z, H / 2 - f * q[..., 1] / z, q[..., 2]


def render(cam, tris, col, glow):
    eye, R, f, W, H = cam; img = np.empty((H, W, 3)); img[:] = SKY * np.linspace(1.25, .75, H)[:, None, None]; zb = np.zeros((H, W))
    sx, sy, sz = project(cam, tris); n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]); ln = np.linalg.norm(n, axis=1); n = n / np.maximum(ln, 1e-9)[:, None]
    n *= np.sign(-np.einsum('ij,ij->i', n, tris.mean(1) - eye))[:, None]
    shade = np.where(glow[:, None], col, col * (.28 + .72 * np.clip(n @ LIGHT, 0, 1))[:, None])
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


def sheet(name, title, ctx, old, new, views, notes):
    """views: (label, eye, at, fov, W, H, supersample, upscale, [(tag, point)])"""
    rows = []
    for label, eye, at, fov, W, H, ss, up, marks in views:
        cam = camera(eye, at, fov, W * ss, H * ss); pair = []
        for which, (tris, slot) in enumerate((old, new)):
            col, glow = colours(slot)
            a = render(cam, np.concatenate([ctx[0], tris]), np.concatenate([ctx[1], col]), np.concatenate([np.zeros(len(ctx[0]), bool), glow]))
            im = to_img(a, ss, up); d = ImageDraw.Draw(im)
            for tag, pt in marks:
                x, y, _ = project(cam, np.asarray(pt, float)); x, y = x / ss * up, y / ss * up
                d.ellipse((x - 15, y - 15, x + 15, y + 15), outline=(255, 235, 60), width=3)
                d.text((x + 17, y - 17), tag, fill=(255, 235, 60), font=FONT(22), stroke_width=2, stroke_fill=(0, 0, 0))
            d.text((8, 6), ('改前 现行蒙皮' if which == 0 else '改后 UPLINK-06') + ' · ' + label, fill=(255, 255, 255), font=FONT(20), stroke_width=2, stroke_fill=(0, 0, 0))
            pair.append(im)
        rows.append(pair)
    Wt = max(p[0].width * 2 + 30 for p in rows); Ht = sum(p[0].height + 12 for p in rows) + 60 + 30 * len(notes)
    S = Image.new('RGB', (Wt, Ht), (16, 18, 20)); d = ImageDraw.Draw(S); y = 48
    d.text((12, 8), title + ' · CPU 示意图，非客户端实拍（平涂槽色、单光源、估算机位）。黄圈编号在两侧同一位置 = 改动处', fill=(255, 235, 60), font=FONT(22))
    for a, b in rows:
        S.paste(a, (10, y)); S.paste(b, (20 + a.width, y)); y += a.height + 12
    for tag, text in notes:
        d.text((14, y), tag + '  ' + text, fill=(230, 230, 230), font=FONT(21)); y += 30
    os.makedirs(os.path.join(OUT, 'preview'), exist_ok=True); S.save(os.path.join(OUT, 'preview', name)); print(name, S.size)


def main():
    cx = CX.run(); part = lambda k, f: (cx[k][2][cx[k][0] == f], cx[k][1][cx[k][0] == f])
    G = [('1', (4135, -1990, 2640)), ('2', (4135, 1990, 2640)), ('3', (4150, -2400, 3650)), ('4', (4150, 2400, 3040)), ('5', (4140, 2250, 4240)),
         ('6', (4100, 700, 4440)), ('7', (3855, -700, 4730)), ('8', (3960, 0, 4790)), ('9', (3915, 1575, 4760))]
    far = lambda d, ss, up: ('正面 %d m · 1920 宽 90° 视场的座位像素放大 %d 倍' % (d, up), (3975 + d * 100, 0, 2000), (3975, 0, 3800), 90., 1920, 1080, ss, up, G[:6])
    crop = lambda v, w, h: v[:4] + (w, h) + v[6:]
    views = []
    for d, up, w, h in ((300, 4, 230, 150), (145, 2, 460, 300)):
        v = far(d, 4, up); fov = 2 * math.degrees(math.atan(w / 1920.)); views.append((v[0], v[1], v[2], fov, w, h, 4, up, v[8]))
    views += [('梁右段和中盘背面 · 约 22 m', (5650, 1900, 4350), (3975, 700, 4650), 55., 900, 560, 2, 1, [G[4], G[5], G[7], G[8]]),
              ('梁上俯看背脊与线槽 · 约 14 m', (3050, -1500, 5350), (3930, -900, 4640), 55., 900, 560, 2, 1, [G[6], ('8', (3880, -1400, 4780)), ('9', (3915, -1225, 4760))]),
              ('左腿踏步与膝部 · 约 13 m', (5050, -1250, 2850), (3975, -2100, 2800), 55., 900, 560, 2, 1, [G[0], G[2]]),
              ('右塔接线柜与立管 · 约 12 m', (5000, 1500, 3350), (3975, 2350, 3250), 55., 900, 560, 2, 1, [G[1], G[3]])]
    notes = [('1', '左腿：整块斜板改成两根斜撑套管，落在屋面支座和销轴上；两撑之间 30 级踏步加扶手，人从屋面走上膝部平台。橙色腿标保留'),
             ('2', '右腿：斜撑之间改缀条，馈线管沿后撑下到屋面接线盒'),
             ('3', '立柱：单块面板和三只药丸垫改成双柱套管、四道箍和两面缀条，中间留空；左塔内是通到栈桥的直梯'),
             ('4', '右塔膝部：接线柜（带小状态灯）和沿柱而下的馈线立管'),
             ('5', '梁端：节点板、销轴和斜角撑，梁和柱之间有了受力去向'),
             ('6', '桁架内栈桥：格栅板、踢脚、两道栏杆，全长可走；桁架腹杆之间仍透天'),
             ('7', '梁背：背脊梁落在托座上，后上弦下挂线槽，三路馈线从各盘接线盒一路进线槽到右塔'),
             ('8', '接收器根部：减速座、回转环、背轭、毂鼓和 8 根背肋。原来那只方塔伸进盘面 183 cm，已撤掉；三只盘面、三脚架和馈源原样'),
             ('9', '每只盘旁：检修平台、栏杆和从栈桥上来的爬梯，梁下一只小工作灯')]
    sheet('uplink_gantry_cpu.png', '接收高架', context_gantry(), part('old', 0), part('new', 0), views, notes)

    P = K.V(4470.9473, 8033.0566, 1757.264); Span = K.V(.9180891, .35697466, .17228313); Out = K.V(.36239338, -.93202525, 0.); Top = K.V(-.16057222, -.06243426, .98504746)
    wp = lambda u, v, dp: P + Span * u + Top * v + Out * dp
    Foot, Base = K.V(2800, 5100, 0), K.V(3500, 8800, 0); Run = K.nrm(Base - Foot); Nw = np.cross(Run, K.Z)
    ww = lambda u, z, dp: Foot + Run * u + K.Z * z + Nw * dp
    mod = lambda a, y, dp: K.V(-8100 + dp, 12000 + a, 4000 + y)
    views = [('斜连接段 · 约 60 m', wp(-300, 500, 6000), wp(0, 0, 500), 40., 900, 420, 2, 1, [('1', wp(0, 205, 572)), ('2', wp(825, 380, 585)), ('3', wp(-550, -95, 520))]),
             ('斜连接段一跨 · 约 9 m', wp(-80, 60, 1450), wp(0, -20, 500), 55., 900, 520, 2, 1, [('1', wp(0, 205, 572)), ('2', wp(275, -12, 585)), ('3', wp(-118, -95, 525))]),
             ('通信舱立面 · 约 70 m', mod(-500, 300, 7000), mod(0, 300, 0), 42., 900, 460, 2, 1, [('4', mod(-766, 23, 60)), ('5', mod(1840, 0, 80)), ('6', mod(0, 1344, 60))]),
             ('长窗墙 · 约 45 m', ww(1900, 1900, 4500), ww(1883, 1495, 0), 46., 900, 380, 2, 1, [('7', ww(1569, 1631, 120)), ('8', ww(941, 1250, 100))])]
    notes = [('1', '斜连接段：外凸一条压力走道筒（上下两道台阶肩），每跨一扇走道窗，共 5 扇、其中 2 扇亮'),
             ('2', '6 道环框、上下纵梁和走道下的斜托架，粗中两层；原来每跨三层等宽包边的圆角板撤掉'),
             ('3', '每跨维护接点：3 只快接头、检修门、门上一只小工作灯，下方扶手和线管。橙色标记和末跨亮条原位保留'),
             ('4', '通信舱立面：两块圆角皂盒底板撤掉，改成跨板、立柱和连续窗带；20 只窗的位置、大小和亮窗不变，立柱落在窗间'),
             ('5', '两端：药丸叠层改成端柱、两根立管和三道管卡'),
             ('6', '上部回风：7 只圆角盖板改成 7 组百叶'),
             ('7', '长窗墙：窗间墩、檐梁、窗下线架和一根管；18 只窗的位置、大小和亮窗不变'),
             ('8', '窗下：百叶和检修门交替，门上小灯')]
    sheet('uplink_cabin_cpu.png', '通信舱与斜连接段', context_cabin(), part('old', 1), part('new', 1), views, notes)


if __name__ == '__main__':
    main()
