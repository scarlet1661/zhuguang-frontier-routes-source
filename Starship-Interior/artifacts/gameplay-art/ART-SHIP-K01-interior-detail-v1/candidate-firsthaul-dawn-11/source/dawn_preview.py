# ZG-K01-FIRSTHAUL-DAWN-11: CPU previews of dawnDrydock. NOT client captures: one light, no shadows, no engine
# materials, no post process. Two kinds of picture:
#   seat   - eye on the departure line (x, 0, 3.6 m), looking +X, 80 degrees across 1920 x 1080, slot colours taken from the
#            paint table of relayEquipment(); the cockpit, door and HUD pixels of a real rail frame (tests/passage64) are laid
#            over it so that what is left is what the pilot could see through the glass. The real frames were not taken at
#            these exact distances: the cockpit is fixed to the eye, the hangar door and the port arms in them are not.
#   clay   - orbit views, one grey per silhouette layer (ship / dock / lifting gear / freight and machines / root boom).
# Run:  python -B -X utf8 dawn_preview.py [seat|clay|detail]      -> ../preview/*.png
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import dawn_kit as K
import dawn_build as B

ROOT = os.path.abspath(os.path.join(OUT, '..', '..', '..', '..', '..'))
RAIL64 = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'K01FirstHaul', 'tests', 'passage64')
LIN = [(.009, .013, .016), (.045, .055, .062), (.146, .175, .168), (.464, .437, .369), (.249, .254, .244), (.714, .288, .054), (.014, .073, .087)]
PAINT = [tuple(c ** (1 / 2.2) for c in q) for q in LIN]
GLOW = {7: (1.0, .80, .46), 8: (.62, .92, 1.0)}
LAYER = {'ship': (.86, .84, .78), 'dock': (.42, .47, .52), 'gantry': (.90, .55, .22), 'yard': (.55, .70, .62), 'support': (.30, .34, .40)}
LIGHT = K.nrm((-.55, .50, .67)); SKY = np.array([.012, .014, .02])
EYE_Z = 360.


def mesh(items=None):
    items = items or B.S.items(); T, slot, layer = [], [], []
    names = list(LAYER)
    for it in items:
        for s, p in it['polys']:
            for k in range(1, len(p) - 1):
                T.append((p[0], p[k], p[k + 1])); slot.append(K.SLOTS.index(s)); layer.append(names.index(it['layer']))
    return np.array(T), np.array(slot), np.array(layer)


def camera(eye, at, fov, W, H, up=K.Z):
    eye, at = np.asarray(eye, float), np.asarray(at, float); f = K.nrm(at - eye); r = K.nrm(np.cross(up, f)); u = np.cross(f, r)   # left-handed: +Y is screen right looking +X
    return eye, np.array([r, u, f]), (W / 2) / math.tan(math.radians(fov) / 2), W, H


def project(cam, P):
    eye, R, f, W, H = cam; q = (P - eye) @ R.T; z = np.maximum(q[..., 2], 1.)
    return W / 2 + f * q[..., 0] / z, H / 2 - f * q[..., 1] / z, q[..., 2]


def render(cam, tris, col, glow, ident=None, amb=.22):
    """-> image, id buffer (index of ident per pixel, -1 = sky)"""
    eye, R, f, W, H = cam; img = np.empty((H, W, 3)); img[:] = SKY; zb = np.zeros((H, W)); idb = np.full((H, W), -1, int)
    sx, sy, sz = project(cam, tris); n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]); ln = np.linalg.norm(n, axis=1); n = n / np.maximum(ln, 1e-9)[:, None]
    n *= np.sign(-np.einsum('ij,ij->i', n, tris.mean(1) - eye))[:, None]
    shade = np.where(glow[:, None], col, col * (amb + (1 - amb) * np.clip(n @ LIGHT, 0, 1))[:, None])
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
        if ident is not None:
            idb[y0:y1, x0:x1][m] = ident[i]
    return img, idb


def slot_colours(slot):
    c = np.zeros((len(slot), 3)); e = np.zeros(len(slot), bool)
    for s in range(9):
        m = slot == s
        if s in GLOW:
            c[m] = GLOW[s]; e[m] = True
        else:
            c[m] = PAINT[s]
    return c, e


def layer_colours(layer, slot):
    c = np.array([LAYER[k] for k in LAYER])[layer]; e = np.zeros(len(slot), bool)
    for s in GLOW:
        c[slot == s] = GLOW[s]; e |= slot == s
    return c, e


def seat_cam(x, W=1920, H=1080, back=False):
    eye = K.V(x, 0, EYE_Z); return camera(eye, eye + (K.V(-1, -.9, 0) if back else K.X) * 1000, 80., W, H)


def font(size):
    for n in ('msyh.ttc', 'simhei.ttf', 'arial.ttf'):
        try:
            return ImageFont.truetype(os.path.join(r'C:\Windows\Fonts', n), size)
        except OSError:
            pass
    return ImageFont.load_default()


def pil(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def cockpit(name):
    """pixels of a real rail frame that are not open space: cockpit, HUD, hangar door, port arms (kept on top of the render)"""
    p = os.path.join(RAIL64, name)
    if not os.path.exists(p):
        return None, None
    im = np.asarray(Image.open(p).convert('RGB').resize((1920, 1080)), float) / 255.
    solid = im.max(2) > .075
    k = np.ones((1080, 1920), bool)                                   # drop single star pixels: keep a pixel only if its 3x3 neighbourhood is mostly solid
    acc = sum(np.roll(np.roll(solid, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    return im, solid & (acc >= 6) & k


def label(im, lines, size=22, pad=8, fill=(255, 226, 120)):
    d = ImageDraw.Draw(im); F = font(size); y = pad
    for t in lines:
        d.text((pad + 1, y + 1), t, font=F, fill=(0, 0, 0)); d.text((pad, y), t, font=F, fill=fill); y += size + 6
    return im


def boxed(im, boxes, size=24):
    d = ImageDraw.Draw(im); F = font(size)
    for n, (x0, y0, x1, y1) in boxes:
        d.rectangle((x0, y0, x1, y1), outline=(255, 226, 60), width=3); d.text((x0 + 4, max(0, y0 - size - 6)), str(n), font=F, fill=(255, 226, 60))
    return im


def bbox_px(cam, items, pred, margin=8):
    P = np.concatenate([p for it in items if pred(it) for _, p in it['polys']]); sx, sy, sz = project(cam, P); m = sz > 20
    return (max(0, int(sx[m].min()) - margin), max(0, int(sy[m].min()) - margin), min(cam[3] - 1, int(sx[m].max()) + margin), min(cam[4] - 1, int(sy[m].max()) + margin))


def sheet(tiles, cols, notes, path, title):
    w, h = tiles[0].size; rows = (len(tiles) + cols - 1) // cols; F = font(24); nh = (len(notes) + 1) * 34 + 20
    im = Image.new('RGB', (cols * w + (cols + 1) * 10, rows * h + (rows + 1) * 10 + 50 + nh), (14, 15, 18)); d = ImageDraw.Draw(im)
    d.text((12, 10), title, font=F, fill=(255, 226, 120))
    for i, t in enumerate(tiles):
        im.paste(t, (10 + (i % cols) * (w + 10), 50 + (i // cols) * (h + 10)))
    y = 50 + rows * (h + 10) + 10
    for t in notes:
        d.text((14, y), t, font=F, fill=(225, 228, 232)); y += 34
    os.makedirs(os.path.join(OUT, 'preview'), exist_ok=True); im.save(path, optimize=True); print(os.path.basename(path), im.size)


SEATS = ((0., 'launch2.png', '闸内 0 m'), (4200., 'launch5.png', '出闸 42 m'), (9000., 'launch10.png', '90 m'), (15000., 'launch10.png', '150 m'))
PARTS = (('1', '驳船', lambda it: it['layer'] == 'ship'), ('2', '门架与吊重', lambda it: it['mod'].startswith('gantry A')), ('3', '未完门架', lambda it: it['mod'].startswith('gantry B')),
         ('4', '变幅吊臂', lambda it: it['mod'].startswith('jib')), ('5', '货箱与卷板机', lambda it: it['layer'] == 'yard' ),
         ('6', '根部悬臂', lambda it: it['layer'] == 'support' and 'collar' not in it['mod']))


def seat_views(items, T, slot):
    col, glow = slot_colours(slot); tiles = []
    for x, frame, name in SEATS:
        cam = seat_cam(x); img, _ = render(cam, T, col, glow, amb=.30)
        real, solid = cockpit(frame)
        if real is not None:
            img[solid] = real[solid]
        im = pil(img)
        bx = []
        for n, _, pred in PARTS:
            b = bbox_px(cam, items, pred)
            if b[2] - b[0] > 6 and b[0] < 1900 and b[2] > 20:
                bx.append((n, b))
        boxed(im, bx); label(im, ['驾驶位 %s · 眼位 (%.0f, 0, 3.6) m · 水平视场 80° · 1920×1080' % (name, x / 100), 'CPU 预览叠在实拍帧 %s 的座舱/门框像素上（非客户端实拍）' % frame])
        tiles.append(im.resize((1440, 810), Image.LANCZOS))
        # left half, twice the size: what a glance to the left shows
        cl = im.crop((0, 200, 960, 740)).resize((1440, 810), Image.LANCZOS); label(cl, ['同一帧左半窗放大 1.5 倍'])
        tiles.append(cl)
    notes = ['黄框（同一编号 = 同一件）：' + '  '.join('%s %s' % (n, t) for n, t, _ in PARTS),
             '座舱、门框、航道臂、HUD 来自 tests/passage64 的实拍帧（那几帧不是在这些距离拍的：座舱随眼位不变，门框和港臂只作遮挡参考）。',
             '材质按 relayEquipment() 色表换算成 sRGB：铅白船壳、航运橘标识、深色钢构；单光源、无阴影、无曝光与后处理，实机会更暗、对比更强。']
    sheet(tiles, 2, notes, os.path.join(OUT, 'preview', 'dawn_seat.png'), '启明港左前修造船坞 · 驾驶位同焦距预览（CPU，非实拍）')


def orbit(T, col, glow, eye, at, fov=42., W=1440, H=810, up=K.Z):
    return pil(render(camera(eye, at, fov, W, H, up), T, col, glow)[0])


def clay_views(items, T, slot, layer):
    col, glow = layer_colours(layer, slot); C = B.CEN; L, Tt, U = B.DL, B.DT, B.DU
    views = (('航道一侧 3/4（船、坞、吊具三层）', C + Tt * 13000 + L * -5500 + U * 5200, C + U * 900),
             ('背面：从坞墙外侧回看（推翻正面用）', C - Tt * 14500 + L * 3000 + U * 3500, C + U * 900),
             ('底面：从龙骨下方仰视', C - U * 13000 + Tt * 3500 - L * 2500, C + U * 300),
             ('顶面：正上方俯视', C + U * 17500 + L * 800, C + L * 800),
             ('船尾方向：沿根部悬臂从港体看过去', K.V(12800, -6200, 2600), C + U * 600),
             ('船首方向：从船首外回看', C + L * 13500 + Tt * 4500 + U * 2600, C + U * 800))
    tiles = []
    for name, eye, at in views:
        up = K.Z if abs(np.dot(K.nrm(at - eye), K.Z)) < .95 else L
        im = orbit(T, col, glow, eye, at, up=up); label(im, [name]); tiles.append(im)
    notes = ['按轮廓层着色：米白 = 驳船，蓝灰 = 坞（龙骨脊梁、坞墙、走廊、矮臂、工作台），橙 = 吊具与吊重，绿灰 = 货箱和机器，深灰 = 根部悬臂。',
             'CPU 灰模：单光源、无阴影、无引擎材质。坞整体偏航 22°、向航道侧倾 10°、船首抬 3°；航道一侧只有矮臂，船身不被遮。']
    sheet(tiles, 2, notes, os.path.join(OUT, 'preview', 'dawn_clay.png'), '启明港左前修造船坞 · 分层灰模（CPU，非实拍）')


def detail_views(items, T, slot):
    col, glow = slot_colours(slot); col = np.where(glow[:, None], col, np.clip(col * 1.25 + .05, 0, 1)); W_ = B.W
    views = (('敞开的货舱段：环肋、储罐、吊在半空的机组（约 45 m）', W_((300, 4200, 1900)), W_((300, 0, 800)), 50.),
             ('有顶生产线：2.4 m 净高、栏杆 1.1 m、工位灯（约 30 m）', W_((-600, 1500, 2300)), W_((-300, -1300, 2000)), 50.),
             ('工作台：标准货箱 6.06×2.44×2.59 m 和卷板机（约 30 m）', W_((-2300, 4800, 700)), W_((-2200, 1800, -150)), 50.),
             ('主机段对接口：定位销、推力框和喷管（约 35 m）', W_((-3400, 3600, 1500)), W_((-2700, 0, 600)), 50.),
             ('驾驶舱段与船首托架（约 35 m）', W_((4300, 3000, 1300)), W_((2600, 0, 550)), 50.),
             ('龙骨下：储罐组和散热翅（约 60 m）', W_((2600, 3200, -3600)), W_((300, 0, -1300)), 50.))
    tiles = []
    for name, eye, at, fov in views:
        im = orbit(T, col, glow, eye, at, fov); label(im, [name]); tiles.append(im)
    notes = ['近看只为核对装配和人的尺度：门 0.9×2.0 m、栏杆 1.1 m、梯档 0.3 m、货箱 6.06×2.44×2.59 m。玩家最近也在 54 m 以外，不会这样看。',
             'CPU 预览，颜色比色表提亮了 25% 以便看清暗部；非客户端实拍。']
    sheet(tiles, 2, notes, os.path.join(OUT, 'preview', 'dawn_detail.png'), '启明港左前修造船坞 · 装配与尺度近看（CPU，非实拍）')


if __name__ == '__main__':
    which = sys.argv[1:] or ['seat', 'clay', 'detail']
    items = B.S.items(); T, slot, layer = mesh(items)
    if 'seat' in which:
        seat_views(items, T, slot)
    if 'clay' in which:
        clay_views(items, T, slot, layer)
    if 'detail' in which:
        detail_views(items, T, slot)
