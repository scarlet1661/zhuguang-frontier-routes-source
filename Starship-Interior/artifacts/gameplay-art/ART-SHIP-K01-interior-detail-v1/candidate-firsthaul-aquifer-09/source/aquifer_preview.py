# ZG-K01-FIRSTHAUL-AQUIFER-09: CPU clay model of aquifer() on the P1 station.
# NOT a client capture: flat colours close to the plant() palette, one light, no engine materials. The station behind
# the new parts is a hand-built stand-in for P1 (aquifer_site.context); Codex's drum() dress is only hinted (dark
# glazing bands, bright green end faces). The player cameras are fitted by eye to tests/wheat75 frames (hub and
# drum positions in the frame), not read from the client. The 1.8 m figures are a preview prop, not in glasshouse.inl.
# Run:  python -B -X utf8 aquifer_preview.py [player|around|near]      -> ../preview/*.png
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import aquifer_kit as K
import aquifer_site as S
import aquifer_build as B

ROOT = os.path.abspath(os.path.join(OUT, '..', '..', '..', '..', '..'))
SHOTS = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'K01FirstHaul', 'tests', 'wheat75')
PAL = {'Seal': (.04, .05, .05), 'HardSteel': (.17, .22, .22), 'Primer': (.24, .38, .22), 'Porcelain': (.34, .46, .56), 'Edge': (.56, .56, .50),
       'Mark': (.36, .78, .30), 'Glass': (.10, .2, .16), 'Lamp': (1., .8, .46), 'Frost': (.85, .95, .8)}
LIGHT = K.nrm((-.42, .58, .68)); SKY = np.array([.035, .05, .085]); YEL = (255, 235, 60); FIG = np.array([1., .9, .2])
FONT = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
F_PLAYER = 1352.                         # pixels at 1920 wide: fitted, about 71 degrees
CAMS = {'range1250': (114., 1382., 47.), 'range960': (102., 1072., 40.), 'range540': (58., 507., 29.)}


def new_parts(fn):
    T, C, E = [], [], []
    for it in fn.items:
        for slot, p in it['polys']:
            q = p[:, [1, 0, 2]] / 100.
            for k in range(1, len(q) - 1):
                T.append([q[0], q[k], q[k + 1]]); C.append(PAL[slot]); E.append(slot in ('Lamp', 'Frost', 'Mark'))
    return np.array(T), np.array(C), np.array(E)


def figure(p, up=(0, 0, 1)):
    p = np.asarray(p, float); c = p + np.asarray(up, float) * .9; h = np.array([.25, .25, .9]); t = []
    for a in range(3):
        for s in (-1, 1):
            n = np.eye(3)[a] * h[a] * s; u, v = np.eye(3)[(a + 1) % 3] * h[(a + 1) % 3], np.eye(3)[(a + 2) % 3] * h[(a + 2) % 3]
            q = [c + n - u - v, c + n + u - v, c + n + u + v, c + n - u + v]; t += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    return np.array(t)


def camera(eye, at, f, W, H, up=(0, 0, 1)):
    eye, at = np.asarray(eye, float), np.asarray(at, float); fw = K.nrm(at - eye); r = K.nrm(np.cross(fw, up)); u = np.cross(r, fw)
    return eye, np.array([r, u, fw]), f, W, H


def project(cam, P):
    eye, R, f, W, H = cam; q = (P - eye) @ R.T; z = np.maximum(q[..., 2], .01)
    return W / 2 + f * q[..., 0] / z, H / 2 - f * q[..., 1] / z, q[..., 2]


def render(cam, tris, col, glow):
    eye, R, f, W, H = cam; img = np.empty((H, W, 3)); img[:] = SKY; zb = np.zeros((H, W))
    sx, sy, sz = project(cam, tris); n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]); ln = np.linalg.norm(n, axis=1); n = n / np.maximum(ln, 1e-12)[:, None]
    n *= np.sign(-np.einsum('ij,ij->i', n, tris.mean(1) - eye))[:, None]
    shade = np.where(glow[:, None], col, col * (.30 + .85 * np.clip(n @ LIGHT, 0, 1))[:, None])
    keep = (sz.min(1) > .5) & (sx.max(1) >= 0) & (sx.min(1) < W) & (sy.max(1) >= 0) & (sy.min(1) < H) & (ln > 1e-10)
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


def to_img(a):
    return Image.fromarray((np.clip(a, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))


class Scene:
    def __init__(self):
        self.ctx = S.context(); self.new = new_parts(B.build())

    def shot(self, cam, new=True, people=()):
        t, c, e = self.ctx
        if new:
            t, c, e = np.concatenate([t, self.new[0]]), np.concatenate([c, self.new[1]]), np.concatenate([e, self.new[2]])
        for p in people:
            f = figure(p); t = np.concatenate([t, f]); c = np.concatenate([c, np.tile(FIG, (len(f), 1))]); e = np.concatenate([e, np.ones(len(f), bool)])
        return render(cam, t, c, e)


def label(im, text, size=18):
    ImageDraw.Draw(im).text((8, 6), text, fill=(255, 255, 255), font=FONT(size), stroke_width=2, stroke_fill=(0, 0, 0)); return im


def marks(im, cam, items, crop=(0, 0), scale=1.):
    d = ImageDraw.Draw(im)
    for tg, pt, hb in items:
        x, y, _ = project(cam, np.asarray(pt, float)); x, y = (x - crop[0]) * scale, (y - crop[1]) * scale
        d.rectangle((x - hb[0], y - hb[1], x + hb[0], y + hb[1]), outline=YEL, width=2)
        d.text((x - hb[0] + 3, y - hb[1] - 26), tg, fill=YEL, font=FONT(21), stroke_width=2, stroke_fill=(0, 0, 0))
    return im


def sheet(name, title, rows, notes=()):
    Wt = max(sum(c.width for c in r) + 10 * (len(r) + 1) for r in rows); Ht = 48 + sum(max(c.height for c in r) + 10 for r in rows) + 29 * len(notes) + 12
    Sh = Image.new('RGB', (Wt, Ht), (16, 18, 20)); d = ImageDraw.Draw(Sh); y = 44
    d.text((12, 8), title + ' · CPU 灰模，非客户端实拍', fill=YEL, font=FONT(21))
    for r in rows:
        x = 10
        for c in r:
            Sh.paste(c, (x, y)); x += c.width + 10
        y += max(c.height for c in r) + 10
    for tg, text in notes:
        d.text((14, y), (tg + '  ' if tg else '') + text, fill=(230, 230, 230), font=FONT(19)); y += 29
    os.makedirs(os.path.join(OUT, 'preview'), exist_ok=True); Sh.save(os.path.join(OUT, 'preview', name)); print(name, Sh.size)


A, Bd = S.DRUMS['A'], S.DRUMS['B']
NOTES = [('1', '筒支座：每只筒两道箍梁接住原有辐条，上下各加一根斜拉杆回到塔身，筒不再只靠两根细杆挂着'),
         ('2', '脊梁：沿筒身一根三弦桁架，底下是托筒的弧形鞍座；供水、回水两根总管走在桁架里，每个鞍座一根支管进筒'),
         ('3', '公用总管：塔身朝温室一面的立管束，带两处伸缩弯；在两筒的高度各出一座管桥'),
         ('4', '连接筒仓：上管桥上两只立式缓冲仓（有爬梯和顶部走道），下管桥下吊一只卧式回水罐，两处不是同一件换位置'),
         ('5', '外立柱：把上下两座管桥的外端连起来，和塔身一起成门架；轮廓不再是一根棍'),
         ('6', '端头：筒端中心接出一节闸舱，三条带通行管的桁架臂斜回到筒沿的检修口；顶上给反光镜留空，不挡采光'),
         ('7', '环侧检修口和环廊：臂落点各一只带门（90×200 cm）的检修箱，沿筒沿一段带扶手的环廊把它们连起来'),
         ('8', '温控：筒身后半段上下各一片散热翼，回路管绕筒身接到脊梁'),
         ('9', '蓄水：五只原有水罐顶上加一圈环形总管，每罐一根下水管和阀；塔身上一间泵房，立管从这里起'),
         ('10', '上游供水：环管上伸出一根朝来船方向的加注臂，臂端是接头、平台和信标'),
         ('11', '背面：后端也有收口的检修舱、两条臂和环廊，不是空端')]


def main(only=None):
    Sc = Scene(); hb = lambda w, h: (w, h)
    if only in (None, 'player'):
        rows = []
        for nm, crop, sc in (('range1250', (560, 330, 1200, 810), 2), ('range960', (470, 250, 1270, 850), 1.6), ('range540', (0, 0, 1380, 1035), 1)):
            eye = np.array(CAMS[nm]); cam = camera(eye, eye + np.array([0, -1., 0]), F_PLAYER, 1920, 1080)
            W_, H_ = int((crop[2] - crop[0]) * sc), int((crop[3] - crop[1]) * sc); k = 620. / W_; size = (620, int(H_ * k))
            ph = Image.open(os.path.join(SHOTS, nm + '.png')).convert('RGB').crop(crop).resize(size, Image.LANCZOS)
            be = to_img(Sc.shot(cam, False)).crop(crop).resize(size, Image.LANCZOS); af = to_img(Sc.shot(cam, True)).crop(crop).resize(size, Image.LANCZOS)
            s_ = 620. / (crop[2] - crop[0])
            mk = [('1', B.cyl(A, 45, 47, 160), hb(26, 26)), ('3', (178, 15, 40), hb(12, 70)), ('4', (197, 15, 134), hb(34, 26)), ('5', (214, 15, 40), hb(10, 60)),
                  ('6', B.cyl(A, 125, 20, 270), hb(40, 36)), ('9', (165, 30, -78), hb(46, 16)), ('10', (160, 68, -75), hb(16, 14))]
            if nm != 'range1250':
                mk += [('8', B.cyl(A, -59, 60, 112), hb(22, 22)), ('7', B.cyl(Bd, 69, 34, 210), hb(22, 22))]
            marks(af, cam, [(t, p, (w * s_ * 1.6, h * s_ * 1.6)) for t, p, (w, h) in mk], crop, s_)
            rows.append([label(ph, '实拍 ' + nm + '（wheat75，现状）'), label(be, '现状灰模 · 同机位'), label(af, '加上本件 · 同机位')])
        sheet('aquifer_player.png', '麦穗站栽培中枢 · 进近机位三档（左：实拍；中：现状灰模；右：加上本件，黄框编号见下）', rows, NOTES[:10])
    if only in (None, 'around'):
        ctr = np.array([215., 15., 25.]); f = 900.
        views = [('正后方（-y 看回来）· 暴露背面', ctr + (0, -520, 40), (0, 0, 1)), ('塔身一侧（-x）', ctr + (-520, 60, 30), (0, 0, 1)), ('外侧（+x）', ctr + (520, -40, 20), (0, 0, 1)),
                 ('正上方', ctr + (0, .01, 560), (0, 1, 0)), ('前下方 45°', ctr + (-260, 330, -300), (0, 0, 1)), ('后上方 45°', ctr + (-250, -330, 300), (0, 0, 1))]
        cells = []
        for i, (nm, eye, up) in enumerate(views):
            cam = camera(eye, ctr, f, 920, 760, up); im = to_img(Sc.shot(cam, True))
            mk = {0: [('11', B.cyl(A, -122, 10, 270), hb(60, 50)), ('11', B.cyl(Bd, -86, 8, 250), hb(46, 40)), ('8', B.cyl(A, -59, 60, 248), hb(34, 44))],
                  1: [('2', B.cyl(A, 0, 50, 155), hb(170, 20)), ('1', B.cyl(A, -45, 30, 180), hb(26, 60)), ('8', B.cyl(Bd, -35, 42, 112), hb(40, 30))],
                  2: [('8', B.cyl(A, -59, 60, 112), hb(50, 30)), ('6', B.cyl(A, 125, 5, 0), hb(40, 50))],
                  3: [('2', B.cyl(A, 0, 50, 155), hb(20, 170)), ('4', (197, 15, 140), hb(34, 24)), ('10', (160, 60, -75), hb(22, 40))],
                  4: [('9', (165, 15, -78), hb(60, 30)), ('10', (160, 68, -75), hb(26, 26)), ('7', B.cyl(A, 103, 46, 270), hb(60, 24))],
                  5: [('5', (214, 15, 40), hb(14, 80)), ('3', (178, 15, 40), hb(14, 80)), ('11', B.cyl(A, -122, 10, 270), hb(50, 40))]}[i]
            cells.append(label(marks(im, cam, mk), nm))
        sheet('aquifer_around.png', '麦穗站栽培中枢 · 后、侧、顶和斜向（找背面和遮挡问题）', [cells[:3], cells[3:]], NOTES)
    if only in (None, 'near'):
        f = F_PLAYER * .5; cells = []
        zb = float(B.strongback_c2('A')[2]); hlA = A['hl']
        shots = [('A 筒前端头 · 约 200 m', (150., 290., 60.), B.cyl(A, 118, 20, 250), [B.cyl(A, 104.3, 42, 200) + (0, 0, 0)],
                  [('6', B.cyl(A, 122, 0, 0), hb(70, 70)), ('7', B.cyl(A, 104, 44, 270), hb(120, 26))]),
                 ('上管桥、缓冲仓和阀室 · 约 200 m', (110., 190., 150.), (197., 15., zb + 6), [(186.5, 19.0, zb + 2.05), (198., 15., zb + 22.1)],
                  [('4', (197, 15, zb + 12), hb(90, 100)), ('3', (178, 15, zb - 12), hb(30, 70)), ('2', B.cyl(A, 20, 50, 155), hb(40, 60))]),
                 ('蓄水设施和加注臂 · 约 200 m', (95., 190., -50.), (170., 35., -78.), [(181., 19.5, -76.), tuple(S.HUB + np.array([math.cos(B_AZ()), math.sin(B_AZ()), 0]) * 51 + (0, 0, B.BOOM_Z + 1.56))],
                  [('9', (178, 15, -74), hb(70, 50)), ('10', (160, 70, -75), hb(60, 40))]),
                 ('B 筒、下管桥和回水罐 · 约 200 m', (95., 180., -20.), (215., 30., -48.), [(184., 19.0, float(B.strongback_c2('B')[2]) + 2.05)],
                  [('4', (194, 15, float(B.strongback_c2('B')[2]) - 5), hb(90, 40)), ('1', B.cyl(Bd, 45, 34, 180), hb(40, 80))])]
        for nm, eye, at, ppl, mk in shots:
            cam = camera(eye, at, f * 2, 1000, 700); im = to_img(Sc.shot(cam, True, ppl)); cells.append(label(marks(im, cam, mk), nm + '（黄色小人 1.8 m）'))
        sheet('aquifer_near.png', '麦穗站栽培中枢 · 200 m 上下的人尺度和装配（放大 2 倍）', [cells[:2], cells[2:]],
              [('', '门 90×200 cm、扶手 110 cm、爬梯梯级 30 cm。黄色小人是预览参照，不在 glasshouse.inl 里。')] + [NOTES[i] for i in (1, 2, 3, 5, 6, 8, 9)])


def B_AZ():
    return 1.25 + 1.25 / 3


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
