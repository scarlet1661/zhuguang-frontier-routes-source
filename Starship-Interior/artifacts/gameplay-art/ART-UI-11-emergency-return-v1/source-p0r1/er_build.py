# p0r1 (MAIN337 follow-up): the 去向 list gets the caption 可安全停靠 and the near tag 最近; the shipyard branch gets its hand-back
# frame k4-manual-yard. Every other frame must come out byte-identical to staging-p0 (er_package checks and reuses them).
# ART-UI-11 · 带伤紧急返港驾驶交互 (Claude, MAIN336): the key frames of the clickable short sample, 720p and 1080p, built on real
# Shipping captures of the installed client. Only what changes the player's judgement is drawn; everything else stays as captured.
#   bases    ART-UI-04 first-interception staging-p0r2 frames (MAIN317 r5, already cleaned: e1 contact = stopped seat, e2b = manual
#            120 m/s, read only) and the flight274 runs (720 175855-745a49b9, 1080 190525-33a9d6cc): 28-01 quantum cruise to 远望站,
#            29-00 manual with C 接管 and the top-right 导航接管 C, 29-05 docked at 远望站 with the bottom plate.
#   console  the in-world helm screen sits on the same pixels in every capture. Its fields are refitted per field and size: Noto Sans SC
#            (variable weight) fitted to the captured glyphs of the same field, then the new string is drawn with that fit; erased text
#            is filled per row from the columns beside it. Blank values are an underline (no source yet).
#   HUD      installed Slate controls (HarmonyOS Sans, Style(n): Bold >= 26, Medium >= 18): the encounter pane (notched 0c1920 pane,
#            teal Cmd with chamfer), F2 list rows (selected = 252622 + 4 px amber bar), the docked plate (Stat: caption 16 / value 26,
#            amber 启航 C). Positions are calibrated on the captured glyphs. Text-on-dark marks (限速) are moved as a matte.
# Writes work/player/<id>-<r>.png, work/data/frames.json (sources, edits, hot areas), work/er-build-check.json.
# Usage: python er_build.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT, W = sys.argv[1:3]
GA = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art')
P0R2 = os.path.join(GA, 'ART-UI-04-first-interception-v1', 'staging-p0r2', 'frames')
EV = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'ShippingAcceptance')
RUN = {'720': '20261102-175855-flight274-720-745a49b9', '1080': '20261102-190525-flight274-1080-33a9d6cc'}
HOS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
NOTO = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts', 'NotoSansSC.ttf')
HEX = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
C = {'Text': HEX('e9efed'), 'Secondary': HEX('a7b6b8'), 'Muted': HEX('6f8387'), 'Amber': HEX('ffb547'), 'OnAmber': HEX('231705'),
     'Good': HEX('5fd3c3'), 'Chosen': HEX('252622')}
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rel = lambda p: os.path.relpath(p, ROOT).replace('\\', '/')


def src(r, name):
    if name.startswith('e'): return os.path.join(P0R2, r, name + '.png')
    return os.path.join(EV, RUN[r], 'flight-%s-on.png' % name)


def load(p): return np.asarray(Image.open(p).convert('RGB')).astype(float)


def bbox(m, x0=0, y0=0):
    yy, xx = np.nonzero(m)
    return None if len(yy) == 0 else (x0 + int(xx.min()), y0 + int(yy.min()), x0 + int(xx.max()), y0 + int(yy.max()))


_hf = {}
def hfont(face, slate, s):
    k = (face, slate, s)
    if k not in _hf: _hf[k] = ImageFont.truetype(HOS % face, max(6, int(round(slate * 96.0 / 72.0 * s))))
    return _hf[k]


def style(n): return 'Bold' if n >= 26 else 'Medium' if n >= 18 else 'Regular'


_nf = {}
def nfont(weight, px, K=4):
    """console face: HarmonyOS Sans (fits the captured console glyphs better than Noto Sans SC: mean alpha error 0.12-0.17 vs 0.15-0.18)"""
    k = (weight, round(px, 2), K)
    if k not in _nf: _nf[k] = ImageFont.truetype(HOS % weight, max(6, int(round(px * K))))
    return _nf[k]


BLUR = 0.6     # px: the console is a filtered render target; a sharp glyph reads too crisp beside the captured ones


class Frame:
    def __init__(self, r, base):
        self.r = r; self.s = int(r) / 1080.0; self.A = load(base).copy(); self.base = load(base); self.edits = []; self.ink = {}

    def mark(self, kind, box, note=''):
        x0, y0, x1, y1 = [int(v) for v in box]; self.edits.append({'kind': kind, 'box': [x0, y0, x1, y1], 'note': note})

    def erase_v(self, box, note=''):
        x0, y0, x1, y1 = [int(v) for v in box]; top, bot = self.A[y0 - 1, x0:x1].copy(), self.A[y1, x0:x1].copy()
        t = ((np.arange(y0, y1) - (y0 - 1)) / (y1 - y0 + 1))[:, None, None]; self.A[y0:y1, x0:x1] = top[None] * (1 - t) + bot[None] * t
        self.mark('erase', box, note)

    def erase_h(self, box, note=''):
        x0, y0, x1, y1 = [int(v) for v in box]; lft, rgt = self.A[y0:y1, x0 - 1].copy(), self.A[y0:y1, x1].copy()
        t = ((np.arange(x0, x1) - (x0 - 1)) / (x1 - x0 + 1))[None, :, None]; self.A[y0:y1, x0:x1] = lft[:, None] * (1 - t) + rgt[:, None] * t
        self.mark('erase', box, note)

    def paste(self, other, box, note=''):
        x0, y0, x1, y1 = [int(v) for v in box]; self.A[y0:y1, x0:x1] = other[y0:y1, x0:x1]; self.mark('transplant', box, note)

    def matte(self, other, box, colour, note=''):
        """move light-on-dark marks: alpha from the source's luminance above its local floor, composited in the given colour"""
        x0, y0, x1, y1 = [int(v) for v in box]; S = other[y0:y1, x0:x1]; lum = S.mean(axis=2); bg = np.percentile(lum, 10); fg = np.percentile(lum, 99.5)
        a = np.clip((lum - bg) / max(1.0, fg - bg), 0, 1)[..., None]
        self.A[y0:y1, x0:x1] = self.A[y0:y1, x0:x1] * (1 - a) + np.array(colour, float) * a; self.mark('matte', box, note)

    def fill(self, box, colour, note=''):
        x0, y0, x1, y1 = [int(round(v)) for v in box]; self.A[y0:y1, x0:x1] = np.array(colour, float); self.mark('fill', (x0, y0, x1, y1), note)

    def alpha_text(self, al, X0, Y0, colour):
        h_, w_ = al.shape; self.A[Y0:Y0 + h_, X0:X0 + w_] = self.A[Y0:Y0 + h_, X0:X0 + w_] * (1 - al[..., None]) + np.array(colour, float) * al[..., None]

    def htext(self, txt, face, slate, colour, x, cy, align='left', tag=None, note='hud text'):
        """installed Slate text: line box vertically centred on cy (px), x = left or right edge (px); returns the advance (px)"""
        f = hfont(face, slate, self.s); a, d = f.getmetrics(); w = f.getlength(txt)
        X = x - (w if align == 'right' else 0); Y = cy - (a + d) / 2.0; X0, Y0 = int(math.floor(X)) - 2, int(math.floor(Y)) - 2
        im = Image.new('L', (int(w) + 10, a + d + 10), 0); ImageDraw.Draw(im).text((X - X0, Y - Y0), txt, font=f, fill=255)
        al = np.asarray(im, float) / 255.0; self.alpha_text(al, X0, Y0, colour)
        bb = bbox(al > 0.5, X0, Y0)
        if bb: self.mark('text', bb, note + ': ' + txt)
        if tag and bb: self.ink[tag] = bb
        return w

    def ctext(self, txt, fit, ox, colour, tag=None):
        """console text with a field fit: origin (ox, fit oy) in px"""
        K = 4; f = nfont(fit['weight'], fit['px'], K); bb = f.getbbox(txt); sy = fit.get('sy', 1.0)
        X0, Y0 = int(math.floor(ox)) - 4, int(math.floor(fit['oy'])) - 4
        wpx = int(math.ceil(ox - X0 + bb[2] / K)) + 8; hpx = int(math.ceil(fit['oy'] - Y0 + bb[3] * sy / K)) + 8
        im = draw_k(txt, f, ox, fit['oy'], X0, Y0, wpx, hpx, K, sy, fit.get('blur', 0.0))
        al = np.asarray(im.resize((wpx, hpx), Image.BOX), float) / 255.0; self.alpha_text(al, X0, Y0, colour)
        b2 = bbox(al > 0.5, X0, Y0); self.mark('text', b2, 'console: ' + txt)
        if tag: self.ink[tag] = b2
        return f.getlength(txt) / K

    def save(self, p): Image.fromarray(np.clip(np.round(self.A), 0, 255).astype(np.uint8)).save(p)


# ---------------------------------------------------------------- console field fitting
def cap_alpha(A, box, pad=3):
    x0, y0, x1, y1 = box; X0, Y0, X1, Y1 = x0 - pad, y0 - pad, x1 + pad + 1, y1 + pad + 1
    lum = A[Y0:Y1, X0:X1].mean(axis=2); ring = np.concatenate([lum[0], lum[-1], lum[:, 0], lum[:, -1]]); bg = float(np.median(ring))
    inner = A[y0:y1 + 1, x0:x1 + 1].mean(axis=2); fg = float(np.percentile(inner, 97))
    return np.clip((lum - bg) / max(1.0, fg - bg), 0, 1), (X0, Y0), bg, fg


def draw_k(txt, f, ox, oy, X0, Y0, w, h, K, sy=1.0, blur=0.0):
    """glyphs at K x, the em-box top (oy) kept fixed under a vertical stretch sy (the console screen is seen slightly foreshortened)"""
    im = Image.new('L', (w * K, h * K), 0); ImageDraw.Draw(im).text(((ox - X0) * K, (oy - Y0) * K), txt, font=f, fill=255)
    if abs(sy - 1.0) > 1e-6:
        y0k = (oy - Y0) * K; im = im.transform(im.size, Image.AFFINE, (1, 0, 0, 0, 1.0 / sy, y0k - y0k / sy), resample=Image.BILINEAR)
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur * K))
    return im


def render_alpha(txt, weight, px, ox, oy, X0, Y0, w, h, K=4, blur=BLUR, sy=1.0):
    im = draw_k(txt, nfont(weight, px, K), ox, oy, X0, Y0, w, h, K, sy, blur)
    return np.asarray(im.resize((w, h), Image.BOX), float) / 255.0


def fit_field(A, box, txt, align='left', weights=('Regular', 'Medium', 'Bold'), blur=BLUR):
    """find weight / px / vertical stretch / origin so the rendered txt matches the captured glyphs inside box (ink box)"""
    cap, (X0, Y0), bg, fg = cap_alpha(A, box); h, w = cap.shape; best = None; K = 4
    hgt = box[3] - box[1] + 1; wdt = box[2] - box[0] + 1
    for wt in weights:
        for px in np.arange(hgt * 0.9, hgt * 1.9, 0.25):
            f = nfont(wt, px, K); bb = f.getbbox(txt)
            if abs((bb[2] - bb[0]) / K - wdt) > 2.5: continue                       # the width decides px; the height then decides sy
            sy = min(1.12, max(0.9, hgt / max(1.0, (bb[3] - bb[1]) / K)))
            oy = box[1] - bb[1] * sy / K
            ox = box[0] - bb[0] / K if align == 'left' else box[2] + 1 - bb[2] / K
            r_ = render_alpha(txt, wt, px, ox, oy, X0, Y0, w, h, K, blur, sy); err = float(np.abs(r_ - cap).mean())
            if best is None or err < best['err']: best = {'weight': wt, 'px': float(px), 'sy': float(sy), 'ox': float(ox), 'oy': float(oy), 'err': err, 'blur': blur}
    assert best is not None, ('no px matches the captured ink width', txt, box)
    f = nfont(best['weight'], best['px'], K); best['advance'] = f.getlength(txt) / K; best['bg'] = bg
    m = cap > 0.9; best['fg'] = [float(v) for v in A[Y0:Y0 + h, X0:X0 + w][m].mean(axis=0)]
    return best


def runs(cols):
    out = []; st = None
    for i, v in enumerate(cols):
        if v and st is None: st = i
        if not v and st is not None: out.append((st, i - 1)); st = None
    if st is not None: out.append((st, len(cols) - 1))
    return out


# ---------------------------------------------------------------- measured anchors (1080 px; 720 = 2/3 for the console, measured for HUD)
CON = {  # console ink boxes, identical in every capture of the seat view
    'dest': (992, 825, 1164, 881), 'type': (1398, 841, 1480, 867), 'chip': (988, 900, 1232, 953), 'bar': (611, 880, 964, 959)}
DATA = {'contract': '青禾至石脊食品直运', 'units': 8, 'origin': '青禾地表港', 'destination': '石脊矿港', 'near': '远望站', 'yard': '启明港',
        'starboard': 0.6665993367039551, 'port': 1.0}
DATA['limit'] = 180.0 * (2.0 / 3.0 + (1.0 / 3.0) * 0.5 * (DATA['port'] + DATA['starboard']))   # WayfarerGameplay.cpp RefreshFlight
DATA['patched'] = 0.8332996683519776                                                                   # MAIN337 FieldPatch337: half the loss back
DATA['limitPatched'] = 180.0 * (2.0 / 3.0 + (1.0 / 3.0) * 0.5 * (DATA['port'] + DATA['patched']))
# MAIN337: the player must tell 最近安全港 from 有船坞的港 at a glance, with real place names, and keep the delivery destination.
# One vocabulary for the yard column (有 / 无船坞); the delivery destination is 交付地 on the rows and on the helm screen.
# p0r1: 「最近安全港」 on one row read as if the other two were not safe. Every listed port is a safe, dockable one (E335-01), so the
# list gets one caption 「可安全停靠」 and the row tag is just 「最近」.
CAPTION = '可安全停靠'
ROWS = [('near', '远望站', '最近', '无船坞', 'Muted'), ('yard', '启明港', '', '有船坞', 'Good'), ('contract', '石脊矿港', '交付地', '无船坞', 'Muted')]
PRIMARY = {'near': '导航前往远望站   C', 'yard': '导航前往启明港   C', 'contract': '继续前往石脊矿港   C'}
os.makedirs(os.path.join(W, 'player'), exist_ok=True); os.makedirs(os.path.join(W, 'data'), exist_ok=True)
OUT = {'generator': 'er_build.py', 'data': DATA, 'sources': {}, 'fits': {}, 'frames': {}, 'hot': {}}
run = {}
for r in ('720', '1080'):
    s = int(r) / 1080.0; k = 1.5 if r == '1080' else 1.0     # console boxes are given at 1080; 720 = 2/3
    cb = lambda key: tuple(int(round(v * s)) for v in CON[key])
    B = {n: load(src(r, n)) for n in ('e1-contact', 'e2b-reopened', 'e5-resumed', '28-01', '29-00', '29-05')}
    for n in B: OUT['sources'].setdefault(r, {})[n] = {'path': rel(src(r, n)), 'sha256': sha(src(r, n))}
    e1, e2, e5, f01, f00, f05 = (B[n] for n in ('e1-contact', 'e2b-reopened', 'e5-resumed', '28-01', '29-00', '29-05'))
    # ---- console fits on captured glyphs
    bright = lambda A: A.mean(axis=2) > 175
    def ink_in(A, box): x0, y0, x1, y1 = box; return bbox(bright(A)[y0:y1, x0:x1], x0, y0)
    FIT = {}
    FIT['dest'] = fit_field(e1, ink_in(e1, (cb('dest')[0] - 6, cb('dest')[1] - 6, cb('dest')[2] + 6, cb('dest')[3] + 6)), '远望站')
    FIT['type'] = fit_field(e1, ink_in(e1, (cb('type')[0] - 6, cb('type')[1] - 6, cb('type')[2] + 6, cb('type')[3] + 6)), '空间站', align='right')
    dist_box = lambda A: ink_in(A, (int(980 * s), int(955 * s), int(1420 * s), int(1030 * s)))
    FIT['dist'] = fit_field(e1, dist_box(e1), '直线 49.9 km')
    eta = ink_in(f01, (int(380 * s), int(900 * s), int(760 * s), int(1060 * s)))
    OUT['fits'][r] = {k_: {kk: (round(v, 3) if isinstance(v, float) else v) for kk, v in f_.items()} for k_, f_ in FIT.items()}
    for k_, f_ in FIT.items(): run['console fit %s %s: mean alpha error <= 0.18' % (k_, r)] = f_['err'] <= 0.18
    # self test: erase a field and redraw the captured string with its fit; the ink box must land within 1 px of the capture
    for key, A_, txt, align in (('dest', e1, '远望站', 'left'), ('type', e1, '空间站', 'right')):
        T = Frame(r, src(r, 'e1-contact')); bx = {'dest': cb('dest'), 'type': cb('type')}[key]
        ib = ink_in(A_, (bx[0] - 6, bx[1] - 6, bx[2] + 6, bx[3] + 6)); T.erase_h((ib[0] - 3, ib[1] - 3, ib[2] + 4, ib[3] + 4)); fit = FIT[key]
        T.ctext(txt, fit, fit['ox'], fit['fg'], tag='x'); dev = max(abs(a - b) for a, b in zip(T.ink['x'], ib))
        OUT.setdefault('selfTest', {})['%s %s' % (key, r)] = {'capturedInk': ib, 'redrawnInk': T.ink['x'], 'maxDeviationPx': dev}
        run['console redraw of the captured %s lands within 2 px (%s)' % (key, r)] = dev <= 2      # ink boxes by threshold; the capture is softer
    print(r, 'fits', {k_: (f_['weight'], round(f_['px'], 2), round(f_['err'], 4)) for k_, f_ in FIT.items()})
    fgMain = FIT['dest']['fg']; fgSub = FIT['type']['fg']; AMBER = (255, 181, 71)
    # the chip row centre (for the contract line) and the speed-bar left edge (for 上限)
    chip_cy = (cb('chip')[1] + cb('chip')[3]) / 2.0
    con_s = 0.70 * (1.5 if r == '1080' else 1.0)     # console canvas -> px, from the chip (92 -> 603 at 720) and the distance line (172 -> 660)

    def con_y(canvas_y): return (603 + (canvas_y - 92) * 0.70) * (1.5 if r == '1080' else 1.0)

    def con_x(canvas_x): return (487 + (canvas_x - 300) * 0.725) * (1.5 if r == '1080' else 1.0)

    def set_field(F, A_src, key, new, align='left', tag=None):
        """erase the captured glyphs of a field and draw new text with the field's fit"""
        box = {'dest': cb('dest'), 'type': cb('type')}[key]; inkb = ink_in(A_src, (box[0] - 6, box[1] - 6, box[2] + 6, box[3] + 6))
        F.erase_h((inkb[0] - 3, inkb[1] - 3, inkb[2] + 4, inkb[3] + 4), 'console %s' % key); fit = FIT[key]
        ox = fit['ox'] if align == 'left' else fit['ox'] + fit['advance'] - nfont(fit['weight'], fit['px']).getlength(new) / 4
        return F.ctext(new, fit, ox, fit['fg'], tag=tag)

    def blank_after(F, A_src, box, keep_runs, fit, tag, colour):
        """keep the first keep_runs glyph columns (e.g. 直线), erase the rest and draw an underline the width of four digits"""
        rr = runs(bright(A_src)[box[1]:box[3] + 1, box[0]:box[2] + 1].any(axis=0)); cut = box[0] + rr[keep_runs - 1][1] + 1
        F.erase_h((cut + 2, box[1] - 3, box[2] + 4, box[3] + 4), 'console blank')
        f = nfont(fit['weight'], fit['px']); a, _ = f.getmetrics(); base = fit['oy'] + a * fit.get('sy', 1.0) / 4.0
        gap = f.getlength(' ') / 4; wdt = f.getlength('0000') / 4; th = max(1.0, fit['px'] * 0.06)
        x0 = cut + gap + 2; F.fill((x0, base - th, x0 + wdt, base), colour, 'blank underline'); F.ink[tag] = (int(x0), int(base - th), int(x0 + wdt), int(base))

    def contract_line(F):
        fit = FIT['type']; f = nfont(fit['weight'], fit['px']); txt = '交付地 ' + DATA['destination']; bb = f.getbbox(txt)
        right = fit['ox'] + fit['advance']; ox = right - f.getlength(txt) / 4; oy = chip_cy - (bb[1] + bb[3]) / 8.0
        F.ctext(txt, dict(fit, oy=oy), ox, fgSub, tag='console:交付地')

    def limit_line(F):
        fit = FIT['type']; f = nfont(fit['weight'], fit['px']); txt = '上限 %.0f' % DATA['limit']; bb = f.getbbox(txt)
        oy = con_y(136) - (bb[1] + bb[3]) / 8.0; ox = con_x(300) - bb[0] / 4.0
        F.ctext(txt, dict(fit, oy=oy), ox, AMBER, tag='console:上限')

    # ---- HUD calibration on the captured encounter pane (e1): title Line 21 and the Cmd caption
    t_ink = bbox(bright(e1)[int(585 * s):int(630 * s), int(800 * s):int(1110 * s)], int(800 * s), int(585 * s))
    pane = (int(round(795 * s)), int(round(570 * s)), int(round(1124 * s)), int(round(707 * s)))
    pad0 = int(round(22 * s)); hT0 = sum(hfont('Medium', 21, s).getmetrics())
    probe = Frame(r, src(r, 'e1-contact')); probe.htext('敌对目标　截击艇', 'Medium', 21, C['Text'], pane[0] + pad0, pane[1] + pad0 + hT0 / 2.0, tag='t')
    dy_title = t_ink[1] - probe.ink['t'][1]; dx_title = t_ink[0] - probe.ink['t'][0]
    teal_m = (np.abs(e1[..., 0] - 86) < 20) & (np.abs(e1[..., 1] - 196) < 20) & (np.abs(e1[..., 2] - 183) < 20)
    btn = bbox(teal_m[int(560 * s):int(720 * s), int(780 * s):int(1140 * s)], int(780 * s), int(560 * s))
    BTN = (btn[0], btn[1], btn[2] + 1, btn[3] + 1); teal = e1[(BTN[1] + BTN[3]) // 2, BTN[2] - int(40 * s)]
    m4, m6 = int(round(4 * s)), int(round(6 * s))                                   # stay clear of the antialiased button edge
    bi = bbox((e1[BTN[1] + m4:BTN[3] - m4, BTN[0] + m6:BTN[2] - int(20 * s)].mean(axis=2) < 80), BTN[0] + m6, BTN[1] + m4)
    probe2 = Frame(r, src(r, 'e1-contact')); probe2.htext('脱离', 'Medium', 19, (0, 0, 0), BTN[0], (BTN[1] + BTN[3]) / 2.0, tag='b')
    cmd_dx = bi[0] - probe2.ink['b'][0]; cmd_dy = bi[1] - probe2.ink['b'][1]
    ink_btn = e1[BTN[1] + 2:BTN[3] - 2, BTN[0] + 2:BTN[2] - 20].reshape(-1, 3); ink_btn = ink_btn[ink_btn.mean(axis=1) < 60].mean(axis=0)
    run['captured pane / Cmd found where the installed layout puts them (%s)' % r] = abs(BTN[0] - (pane[0] + pad0)) <= 1 and pane[1] < t_ink[1] < BTN[1] < BTN[3] < pane[3]
    run['Cmd caption sits inside its button with a left inset (%s)' % r] = BTN[0] + 8 * s < bi[0] and BTN[1] + 4 * s < bi[1] and bi[3] < BTN[3] - 4 * s
    OUT.setdefault('hud', {})[r] = {'titleInk': t_ink, 'titleDx': dx_title, 'titleDy': dy_title, 'cmdButton': BTN, 'cmdCaptionDx': cmd_dx, 'cmdCaptionDy': cmd_dy,
                                     'teal': [float(v) for v in teal], 'cmdInk': [float(v) for v in ink_btn], 'pane': pane}
    run['title font matches the captured pane title within 1 px (%s)' % r] = abs((probe.ink['t'][2] - probe.ink['t'][0]) - (t_ink[2] - t_ink[0])) <= 1

    def pane_box(F, x0, y0, x1, y1):
        """the installed notched pane, rebuilt from the captured one: corners copied, edges stretched, interior flat"""
        P = e1; px0, py0, px1, py1 = pane; c = int(round(14 * s))
        fillc = P[BTN[3] + int(round(10 * s)), px0 + int(round(40 * s))]          # between the Cmd and the pane bottom: plain pane fill
        F.fill((x0, y0, x1, y1), fillc, 'pane')
        for (sx, sy, dx, dy) in ((px0 - 2, py0 - 2, x0 - 2, y0 - 2), (px1 - c, py0 - 2, x1 - c, y0 - 2), (px0 - 2, py1 - c, x0 - 2, y1 - c), (px1 - c, py1 - c, x1 - c, y1 - c)):
            F.A[dy:dy + c + 2, dx:dx + c + 2] = P[sy:sy + c + 2, sx:sx + c + 2]
        top = P[py0 - 2:py0 + 2, px0 + c + 4]; bot = P[py1 - 2:py1 + 2, px0 + c + 4]; lef = P[py0 + c + 4, px0 - 2:px0 + 2]; rig = P[py0 + c + 4, px1 - 2:px1 + 2]
        F.A[y0 - 2:y0 + 2, x0 + c:x1 - c] = top[:, None]; F.A[y1 - 2:y1 + 2, x0 + c:x1 - c] = bot[:, None]
        F.A[y0 + c:y1 - c, x0 - 2:x0 + 2] = lef[None]; F.A[y0 + c:y1 - c, x1 - 2:x1 + 2] = rig[None]
        F.mark('pane', (x0 - 2, y0 - 2, x1 + 2, y1 + 2), 'notched pane')

    def cmd_button(F, x0, y0, x1, y1, caption, tag):
        """the installed teal Cmd: body flat teal, right end (chamfer) copied from the captured button"""
        P = e1; bx0, by0, bx1, by1 = BTN; c = int(round(10 * s)); h = by1 - by0
        F.fill((x0, y0, x1 - c, y0 + h), teal, 'cmd body'); F.A[y0:y0 + h, x1 - c:x1] = P[by0:by1, bx1 - c:bx1]; F.mark('cmd', (x0, y0, x1, y0 + h), 'teal cmd')
        F.htext(caption, 'Medium', 19, ink_btn, x0 + cmd_dx, (2 * y0 + h) / 2.0 + cmd_dy, tag=tag, note='cmd')
        return (x0, y0, x1, y0 + h)

    # ---- the 去向 pane (one primary action: the teal Cmd)
    def decision(F, sel):
        Wd = int(round(520 * s)); x0 = int(round(960 * s)) - Wd // 2; x1 = x0 + Wd; pad = int(round(22 * s)); bottom = pane[3]
        fT = hfont('Medium', 21, s); hT = sum(fT.getmetrics()); fD = hfont('Regular', 17, s); hD = sum(fD.getmetrics())
        rowH = int(round(47 * s)) if r == '1080' else 32; gap = int(round(6 * s)); bh = BTN[3] - BTN[1]
        total = pad + hT + int(8 * s) + hD + int(14 * s) + hD + int(6 * s) + 3 * rowH + 2 * gap + int(14 * s) + bh + (pane[3] - BTN[3])
        y0 = bottom - total; pane_box(F, x0, y0, x1, bottom)
        y = y0 + pad; F.htext('已脱离截击艇', 'Medium', 21, C['Text'], x0 + pad + dx_title, y + hT / 2.0 + dy_title, tag='title', note='pane title')
        y += hT + int(8 * s)
        F.htext('右推进受损，出力 %d%%' % int(round(DATA['starboard'] * 100)), 'Regular', 17, C['Amber'], x0 + pad + dx_title, y + hD / 2.0 + dy_title, tag='damage', note='pane line')
        y += hD + int(14 * s)
        F.htext(CAPTION, 'Regular', 17, C['Secondary'], x0 + pad + dx_title, y + hD / 2.0 + dy_title, tag='caption', note='list caption')
        y += hD + int(6 * s); hots = {}
        for key, name, tagtxt, cap, capc in ROWS:
            rx0, rx1 = x0 + pad, x1 - pad
            if key == sel:
                F.fill((rx0, y, rx1, y + rowH), C['Chosen'], 'row chosen'); F.fill((rx0, y, rx0 + max(2, int(round(4 * s))), y + rowH), C['Amber'], 'row bar'); ink = C['Text']
            else: ink = C['Secondary']
            cy = y + rowH / 2.0; xx = rx0 + int(round(13 * s))
            adv = F.htext(name, 'Medium', 19, ink, xx, cy, tag='row:' + key, note='row')
            if tagtxt: F.htext(tagtxt, 'Regular', 17, C['Secondary'], xx + adv + int(round(12 * s)), cy, tag='rowtag:' + key, note='row tag')
            # right: 直线 + blank, then the shipyard capability left of it
            fR = hfont('Regular', 17, s); wblank = fR.getlength('0000'); xr = rx1 - int(round(13 * s))
            a_, _ = fR.getmetrics(); base = cy - sum(fR.getmetrics()) / 2.0 + a_
            F.fill((xr - wblank, base - max(1, round(1.4 * s)), xr, base + max(1, round(0.4 * s))), C['Muted'], 'row blank'); F.ink['rowblank:' + key] = (int(xr - wblank), int(base - 2), int(xr), int(base))
            adv2 = F.htext('直线', 'Regular', 17, C['Secondary'], xr - wblank - int(round(6 * s)), cy, align='right', tag='rowdist:' + key, note='row distance')
            F.htext(cap, 'Medium', 18, C[capc], xr - wblank - int(round(6 * s)) - adv2 - int(round(22 * s)), cy, align='right', tag='rowcap:' + key, note='row capability')
            hots[key] = [rx0, y, rx1, y + rowH]; y += rowH + gap
        y += int(14 * s) - gap
        hots['confirm'] = list(cmd_button(F, x0 + pad, y, x1 - pad, y + bh, PRIMARY[sel], 'cmd'))
        return hots

    # ---- HUD marks moved from the captures
    lim_src = bbox((np.abs(f00[..., 0] - 255) < 30) & (np.abs(f00[..., 1] - 181) < 40) & (np.abs(f00[..., 2] - 71) < 50) & (np.arange(f00.shape[1])[None, :] > int(450 * s)) & (np.arange(f00.shape[0])[:, None] < int(90 * s)))
    LIMBOX = (lim_src[0] - 3, lim_src[1] - 3, lim_src[2] + 4, lim_src[3] + 4)
    def limit_badge(F): F.matte(f00, LIMBOX, C['Amber'], '限速 badge (29-00)')
    TR_ROW = (int(1400 * s), int(14 * s), int(1920 * s), int(80 * s)); TR_BTN = (int(1680 * s), int(80 * s), int(1920 * s), int(142 * s))
    # top-right hot areas: 制动 · X on the e5 / 28-01 row, 导航接管 C under it on 29-00 (button borders found by their edge colour)
    def edges(A, box):
        x0, y0, x1, y1 = box; m = (np.abs(A[y0:y1, x0:x1, 0] - 78) < 22) & (np.abs(A[y0:y1, x0:x1, 1] - 108) < 22) & (np.abs(A[y0:y1, x0:x1, 2] - 114) < 22)
        return bbox(m, x0, y0)
    brake = edges(f01, (int(1740 * s), int(14 * s), int(1910 * s), int(80 * s))); takeover = edges(f00, TR_BTN)
    hot_brake = list(brake); hot_take = list(takeover)
    # ---- frames
    frames = {}
    def finish(F, fid, info):
        name = '%s-%s.png' % (fid, r); F.save(os.path.join(W, 'player', name)); img = load(os.path.join(W, 'player', name))
        changed = np.abs(img - F.base).max(axis=2) > 0.5; allowed = np.zeros(changed.shape, bool)
        for e in F.edits: x0, y0, x1, y1 = e['box']; allowed[max(0, y0 - 3):y1 + 4, max(0, x0 - 3):x1 + 4] = True
        frames[fid] = dict(info, file=name, edits=F.edits, ink={k_: list(map(int, v)) for k_, v in F.ink.items()}, changedOutsideEdits=int((changed & ~allowed).sum()))
        run['%s %s: pixels change only inside the listed edits' % (fid, r)] = int((changed & ~allowed).sum()) == 0
    for sel in ('near', 'yard', 'contract'):
        F = Frame(r, src(r, 'e1-contact'))
        F.erase_v((int(1424 * s), int(324 * s), int(1498 * s), int(404 * s)), 'interceptor target frame (gone after escape)')
        set_field(F, e1, 'dest', DATA['destination'], tag='console:dest'); set_field(F, e1, 'type', '地表港', align='right', tag='console:type')
        blank_after(F, e1, dist_box(e1), 2, FIT['dist'], 'console:dist', fgMain); limit_line(F); limit_badge(F)
        hots = decision(F, sel); finish(F, 'k2-' + sel, {'base': 'e1-contact', 'hot': hots})
    def eta_blank(F):
        """至进近点 约 N 秒: the digits go (no ETA source for the new route), 秒 stays as captured"""
        rr = runs(bright(f01)[eta[1]:eta[3] + 1, eta[0]:eta[2] + 1].any(axis=0)); dig1 = eta[0] + rr[1][1] + 1
        digits = bbox(bright(f01)[eta[1]:eta[3] + 1, eta[0]:dig1], eta[0], eta[1])                 # 4 6: no descenders, so the ink bottom is the baseline
        fg = f01[digits[1]:digits[3] + 1, digits[0]:digits[2] + 1][bright(f01)[digits[1]:digits[3] + 1, digits[0]:digits[2] + 1]].mean(axis=0)
        F.erase_h((eta[0] - 3, eta[1] - 3, dig1 + 4, eta[3] + 4), 'console ETA digits')
        base = digits[3] + 1; th = max(1.5, (digits[3] - digits[1]) * 0.08)
        F.fill((digits[0], base - th, digits[2] + 1, base), fg, 'ETA blank'); F.ink['console:eta'] = (digits[0], int(base - th), digits[2] + 1, int(base))
    for key, dest in (('near', DATA['near']), ('yard', DATA['yard'])):
        F = Frame(r, src(r, '28-01'))
        if dest != '远望站': set_field(F, f01, 'dest', dest, tag='console:dest')
        eta_blank(F); blank_after(F, f01, dist_box(f01), 2, FIT['dist'], 'console:dist', fgMain); contract_line(F); limit_badge(F)
        finish(F, 'k3-' + key, {'base': '28-01', 'hot': {'brake': hot_brake}})
    F = Frame(r, src(r, 'e2b-reopened'))
    box = bbox((np.abs(e2[..., 0] - 12) < 4) & (np.abs(e2[..., 1] - 25) < 4) & (np.abs(e2[..., 2] - 32) < 4) & (np.arange(e2.shape[0])[:, None] > int(540 * s)) & (np.arange(e2.shape[0])[:, None] < int(700 * s)) & (np.arange(e2.shape[1])[None, :] > int(760 * s)) & (np.arange(e2.shape[1])[None, :] < int(1160 * s)))
    F.erase_v((box[0] - int(6 * s), box[1] - int(6 * s), box[2] + int(7 * s), box[3] + int(4 * s)), 'escape pane (escape is over)')
    F.paste(f00, (cb('chip')[0], cb('chip')[1], cb('chip')[2], cb('chip')[3]), 'console chip C 接管 (29-00, same pixels)')
    blank_after(F, e2, dist_box(e2), 2, FIT['dist'], 'console:dist', fgMain); contract_line(F); limit_line(F); limit_badge(F)
    F.paste(e5, TR_ROW, 'top-right row (e5)'); F.paste(f00, TR_BTN, 'top-right 导航接管 C (29-00)')
    finish(F, 'k4-manual', {'base': 'e2b-reopened', 'hot': {'takeover': hot_take}})
    # p0r1: the shipyard branch was missing its hand-back frame; same capture, navigation destination 启明港
    F = Frame(r, src(r, 'e2b-reopened'))
    F.erase_v((box[0] - int(6 * s), box[1] - int(6 * s), box[2] + int(7 * s), box[3] + int(4 * s)), 'escape pane (escape is over)')
    F.paste(f00, (cb('chip')[0], cb('chip')[1], cb('chip')[2], cb('chip')[3]), 'console chip C 接管 (29-00, same pixels)')
    set_field(F, e2, 'dest', DATA['yard'], tag='console:dest')
    blank_after(F, e2, dist_box(e2), 2, FIT['dist'], 'console:dist', fgMain); contract_line(F); limit_line(F); limit_badge(F)
    F.paste(e5, TR_ROW, 'top-right row (e5)'); F.paste(f00, TR_BTN, 'top-right 导航接管 C (29-00)')
    finish(F, 'k4-manual-yard', {'base': 'e2b-reopened', 'hot': {'takeover': hot_take}})
    F = Frame(r, src(r, '28-01'))
    set_field(F, f01, 'dest', DATA['destination'], tag='console:dest'); set_field(F, f01, 'type', '地表港', align='right', tag='console:type')
    eta_blank(F); blank_after(F, f01, dist_box(f01), 2, FIT['dist'], 'console:dist', fgMain); limit_badge(F)
    finish(F, 'k7-contract', {'base': '28-01', 'hot': {}})
    # ---- docked at 远望站 (29-05): the plate names the contract destination and the cargo still aboard; one primary action 启航 C
    F = Frame(r, src(r, '29-05'))
    # notice: 已停靠 · 可卸货结算 -> 已停靠 · 委托未交付 (five glyph cells for five)
    nb = (int(round(918 * s)), int(round(38 * s)), int(round(1046 * s)), int(round(70 * s)))
    nink = bbox(bright(f05)[nb[1]:nb[3], nb[0]:nb[2]], nb[0], nb[1])
    fitN = fit_field(f05, nink, '可卸货结算', weights=('Regular', 'Medium'), blur=0.0); OUT['fits'][r]['notice'] = {k_: (round(v, 3) if isinstance(v, float) else v) for k_, v in fitN.items()}
    run['notice glyph fit %s: mean alpha error <= 0.14' % r] = fitN['err'] <= 0.14
    F.erase_h((nink[0] - 2, nink[1] - 2, nink[2] + 3, nink[3] + 3), 'notice text'); F.ctext('委托未交付', fitN, fitN['ox'], fitN['fg'], tag='notice')
    # plate: measure the captured one
    amb = (np.abs(f05[..., 0] - 255) < 30) & (np.abs(f05[..., 1] - 181) < 40) & (np.abs(f05[..., 2] - 71) < 50)
    AB = bbox(amb[int(850 * s):, int(900 * s):int(1400 * s)], int(900 * s), int(850 * s)); AB = (AB[0], AB[1], AB[2] + 1, AB[3] + 1)
    pf = f05[AB[1] + int(4 * s), AB[2] + int(5 * s)]                                   # pane fill right of the button
    near = lambda v: np.abs(v - pf).max() <= 6
    row = AB[1] - int(round(6 * s))
    # scan along a row above the content: left edge = first non-fill pixel
    xs = [x_ for x_ in range(AB[0] - 1, int(500 * s), -1) if not near(f05[row, x_])]; PL = xs[0] + 1
    xs = [x_ for x_ in range(AB[2], int(1500 * s)) if not near(f05[row, x_])]; PR = xs[0]
    col = AB[2] + int(5 * s); ys = [y_ for y_ in range(AB[1], int(800 * s), -1) if not near(f05[y_, col])]; PT = ys[0] + 1
    ys = [y_ for y_ in range(AB[3], f05.shape[0]) if not near(f05[y_, col])]; PB = ys[0] if ys else f05.shape[0]
    PANE = (PL, PT, PR, PB)
    txtm = f05[PT:PB, PL:AB[0]].mean(axis=2) > 120
    cr = runs(txtm.any(axis=0)); cols = []
    for a_, b_ in cr:
        if cols and a_ - cols[-1][1] < int(20 * s): cols[-1][1] = b_                  # word gaps (0 / 24 U) are ~13 px at 1080, column gaps ~31
        else: cols.append([a_, b_])
    cols = [(PL + a_, PL + b_) for a_, b_ in cols]
    rows_ = runs(txtm.any(axis=1)); bands = []
    for a_, b_ in rows_:
        if bands and a_ - bands[-1][1] < int(4 * s): bands[-1][1] = b_
        else: bands.append([a_, b_])
    bands = [(PT + a_, PT + b_) for a_, b_ in bands]
    run['captured plate: three stat columns, caption and value bands (%s)' % r] = len(cols) == 3 and len(bands) == 2
    capb = lambda i: bbox(txtm[bands[0][0] - PT:bands[0][1] - PT + 1, cols[i][0] - PL:cols[i][1] - PL + 1], cols[i][0], bands[0][0])
    valb = lambda i: bbox(txtm[bands[1][0] - PT:bands[1][1] - PT + 1, cols[i][0] - PL:cols[i][1] - PL + 1], cols[i][0], bands[1][0])
    print(r, 'plate', PANE, AB, cols, bands, [capb(i) for i in range(len(cols))], [valb(i) for i in range(len(cols))])
    fitV2 = fit_field(f05, valb(1), '启明港', weights=('Bold',), blur=0.0); fitV3 = fit_field(f05, valb(2), '0 / 24 U', weights=('Bold',), blur=0.0)
    OUT['fits'][r]['plateValue'] = {k_: (round(v, 3) if isinstance(v, float) else v) for k_, v in fitV2.items()}
    run['plate value fit %s: mean alpha error <= 0.12' % r] = max(fitV2['err'], fitV3['err']) <= 0.12
    fv = nfont('Bold', fitV2['px']); bbn = fv.getbbox(DATA['destination']); w2new = (bbn[2] - bbn[0]) / 4.0
    w2old = valb(1)[2] - valb(1)[0] + 1; w2cap = capb(1)[2] - capb(1)[0] + 1
    D = int(round(max(w2new, w2cap) - max(w2old, w2cap))); dl = D // 2; dr = D - dl
    NP = (PANE[0] - dl, PANE[1], PANE[2] + dr, PANE[3])
    # new pane: corners and edges from the captured pane, interior flat
    c = int(round(14 * s))
    F.fill((NP[0], NP[1], NP[2], NP[3]), pf, 'plate pane')
    for (sx, sy_, dx, dy) in ((PANE[0] - 2, PANE[1] - 2, NP[0] - 2, NP[1] - 2), (PANE[2] - c, PANE[1] - 2, NP[2] - c, NP[1] - 2),
                              (PANE[0] - 2, PANE[3] - c, NP[0] - 2, NP[3] - c), (PANE[2] - c, PANE[3] - c, NP[2] - c, NP[3] - c)):
        hh = min(c + 2, f05.shape[0] - sy_, f05.shape[0] - dy); F.A[dy:dy + hh, dx:dx + c + 2] = f05[sy_:sy_ + hh, sx:sx + c + 2]
    F.A[NP[1] - 2:NP[1] + 1, NP[0] + c:NP[2] - c] = f05[PANE[1] - 2:PANE[1] + 1, PANE[0] + c + 4][:, None]
    F.mark('pane', (NP[0] - 2, NP[1] - 2, NP[2] + 2, NP[3]), 'plate pane (wider by %d px for the longer port name)' % D)
    def shift(box, dx, note):
        x0, y0, x1, y1 = box[0] - 3, box[1] - 3, box[2] + 4, box[3] + 4
        F.A[y0:y1, x0 + dx:x1 + dx] = f05[y0:y1, x0:x1]; F.mark('transplant', (x0 + dx, y0, x1 + dx, y1), note)
    shift(capb(0), -dl, 'plate 停靠'); shift(valb(0), -dl, 'plate 远望站'); shift(capb(1), -dl, 'plate 目的地'); shift(capb(2), dr, 'plate 货舱')
    F.ctext(DATA['destination'], fitV2, fitV2['ox'] - dl, fitV2['fg'], tag='plate:目的地')
    F.ctext('%d / 24 U' % DATA['units'], fitV3, fitV3['ox'] + dr, fitV3['fg'], tag='plate:货舱')
    F.A[AB[1]:AB[3], AB[0] + dr:AB[2] + dr] = f05[AB[1]:AB[3], AB[0]:AB[2]]; F.mark('transplant', (AB[0] + dr, AB[1], AB[2] + dr, AB[3]), 'plate 启航 C')
    hot_depart = [AB[0] + dr, AB[1], AB[2] + dr, AB[3]]
    set_field(F, f05, 'dest', DATA['destination'], tag='console:dest'); set_field(F, f05, 'type', '地表港', align='right', tag='console:type')
    limit_badge(F)
    OUT.setdefault('plate', {})[r] = {'capturedPane': PANE, 'newPane': NP, 'widerBy': D, 'button': AB, 'columns': cols, 'bands': bands}
    finish(F, 'k6-docked', {'base': '29-05', 'hot': {'depart': hot_depart}})
    OUT['frames'][r] = frames
    OUT['hot'][r] = {fid: v['hot'] for fid, v in frames.items()}
json.dump(OUT, open(os.path.join(W, 'data', 'frames.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=int)
json.dump({'checks': len(run), 'passed': all(run.values()), 'run': run}, open(os.path.join(W, 'er-build-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ER_BUILD checks', len(run), 'passed', all(run.values()), [k_ for k_, v in run.items() if not v])
