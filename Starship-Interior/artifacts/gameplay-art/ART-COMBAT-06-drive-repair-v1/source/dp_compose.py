# ART-COMBAT-06 (Claude): seat and drive-pod player frames of 推进舱抢修, 720p and 1080p, from sim.json (dp_sim.py) and pod.json / renders
# (dp_render.py). Player images carry no annotation; numbers, sources and checks live in dp-events.md / dp-check.json.
#   seat   the real seat captures of ART-COMBAT-03..05 (MAIN317 r5 1080 / MAIN318 r3 720), window rebuilt the same way; the fixed star field
#          turns with the drill heading. MAIN321: nothing is lit in the window for the hit - the drive state lives on the main instrument:
#          the installed 1024x512 layout (WayfarerInstrument225.h) - speed digits (actual |v|), the speed bar (|v| / 180) and the installed
#          「上限 N」 line (Hauler(1, Available()).SpeedLimit) - plus a candidate twin-drive block in the free part of the left half:
#          「左推」/「右推」 rows (the drill HUD's own words), bar = actual output, the damaged side's unavailable part tinted, value right.
#          The card carries the drill's status line and only the commands the installed HUD offers in that state.
#   pod    dp_render.py frames (transparent) over near-black space with the same stars; tabs keyed from the real chase capture; same card.
# Usage: python dp_compose.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT, W = sys.argv[1:3]
SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8')); POD = json.load(open(os.path.join(W, 'data', 'pod.json'), encoding='utf-8'))
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC')
sys.path.insert(0, os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-COMBAT-01-visual-integration-v1', 'source-p1')); sys.dont_write_bytecode = True
import c01_common as C
EV = 'Automation/Evidence/ShippingAcceptance/'
SIZES = {
    '1080': {'size': (1920, 1080), 's': 1.0, 'base': EV + '20261102-201920-playable273-encounter1080-2978f7fc/intercept-escaping.png', 'run': 'MAIN317 r5',
             'chaseTabs': EV + '20261102-201920-playable273-encounter1080-2978f7fc/intercept-clear.png',
             'f': 1228.74441, 'vp': (960.0, 540.0), 'skyBottom': 704, 'L': ((0.7895863916694212, -196.49562488158034), (0.7448949043779399, -125.66709153961227)),
             'R': ((-0.7244665147055425, 2012.0148357680014), (-0.7684669359603447, 2082.229845239859)), 'tabs': (22, 14, 508, 82), 'oldCard': (795, 571, 1125, 646),
             'residue': (1425, 377, 1497, 405), 'digits': (435, 922, 610, 1011), 'bar': (731, 909, 931, 922)},
    '720': {'size': (1280, 720), 's': 2 / 3, 'base': EV + '20261102-212726-playable273-encounter720-a9dd0822/intercept-escaping.png', 'run': 'MAIN318 r3',
            'chaseTabs': EV + '20261102-212726-playable273-encounter720-a9dd0822/intercept-clear.png',
            'f': 819.1629399999999, 'vp': (640.0, 360.0), 'skyBottom': 469, 'L': ((0.7891645251299896, -130.6921870598976), (0.7452451786288832, -83.99945017493543)),
            'R': ((-0.7243656710783338, 1341.1027835015218), (-0.7686451450826188, 1387.626371696682)), 'tabs': (14, 10, 344, 56), 'oldCard': (530, 380, 750, 431),
            'digits': (290, 614, 406, 674), 'bar': (487, 606, 621, 614)}}
INK = {'Bg': (0x08, 0x14, 0x1A), 'Rule': (0x24, 0x40, 0x4A), 'Dim': (0x5E, 0x77, 0x7C), 'Main': (0xE8, 0xEF, 0xEC), 'Sub': (0xA9, 0xBC, 0xBA), 'Teal': (0x5E, 0xD3, 0xC5),
       'Warn': (0xFF, 0x9A, 0x4D), 'Error': (0xFF, 0x62, 0x5A)}
CARD = {'bottom': 708, 'height': 138, 'bg': (12, 25, 31), 'edge': (44, 64, 70), 'title': (236, 240, 240), 'teal': (86, 198, 185), 'ink': (11, 26, 31), 'dark': (17, 40, 46),
        'chamfer': 12, 'btnChamfer': 6, 'pad': 22, 'gap': 12, 'btnPad': 22}
BRK = {'rgb': (240, 78, 44), 'label': (214, 216, 218), 'labelPx1080': 21}
# frame, branch, time: the three MAIN323 checks (P2/S2 isolated, P3/S3 limited, breach in every pod frame) plus the hit and both outcomes
FRAMES = [('F1', 'N', 6.40), ('F2', 'A', 34.00), ('F3', 'A', 40.00), ('F4', 'A', 47.52), ('F5', 'D', 48.48)]
POD_OF = {'F1': 'P1', 'F2': 'P2', 'F3': 'P3'}
STAGE_TEXT = {'EnRoute': '轮机员前往检修台', 'Permission': '轮机员到岗 · 等待授权', 'Isolating': '隔离左推进', 'Isolated': '左推进已隔离', 'Bypassing': '接通应急旁路', 'Limited': '左推进限功运行'}
RESULT_TEXT = {'Patrol': '已进入巡逻区', 'MissedGate': '错过接应区', 'Intercepted': '已被截住'}
font = lambda w, px: ImageFont.truetype(os.path.join(FONTS, 'HarmonyOS_Sans_SC_%s.ttf' % w), max(6, int(round(px))))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
run, info, BUTTONS = {}, {}, {}


def check(k, ok, val=None):
    run[k] = bool(ok); info[k] = val


def samp(b, t):
    return min(SIM['samples'][b], key=lambda s: abs(s['t'] - t))


def hud_state(s, b):
    """the installed drill HUD for this sample (WayfarerClientHUD.cpp 640-729): status line and the offered commands"""
    if s['result'] != 'Pursuing': return RESULT_TEXT[s['result']], []
    status = STAGE_TEXT.get(s['stage']) or ('左推进受损 · 已配平' if s['balanced'] else '左推进受损')
    cmds = ['恢复双机全推' if s['balanced'] else '配平推力']
    if s['stage'] == 'Standby': cmds.append('派轮机员抢修')
    if s['stage'] == 'Permission': cmds.append('授权使用抢修件')
    if s['stage'] == 'Isolated': cmds.append('接通旁路')
    if s['stage'] != 'Limited': cmds.append('接手检修台')                      # OperatorAtConsole is false on every seat frame
    return status, cmds


def outputs(s):
    av = min(s['port'], s['stbd']) if s['balanced'] else None
    return {'portCap': s['port'], 'stbdCap': s['stbd'], 'port': av if av is not None else s['port'], 'stbd': av if av is not None else s['stbd']}


def limit(s):
    a = outputs(s)['port'] if s['balanced'] else (s['port'] + s['stbd']) / 2
    return 120.0 * (2 / 3 + a / 3)


# ---------------------------------------------------------------- window
def sky_mask(g):
    Wd, Ht = g['size']; yy, xx = np.mgrid[0:Ht, 0:Wd].astype(float); m = yy < g['skyBottom']
    for side in ('L', 'R'):
        (a1, b1), (a2, b2) = g[side]; xa, xb = a1 * yy + b1, a2 * yy + b2; lo, hi = np.minimum(xa, xb), np.maximum(xa, xb)
        m &= ~((xx >= lo - 1.5) & (xx <= hi + 1.5))
    x0, y0, x1, y1 = g['tabs']; m[y0:y1, x0:x1] = False
    return m


def real_stars(A, bg, sky, g):
    res = (A - bg).max(axis=2); pk = (res > 7) & sky
    lab = np.asarray(Image.fromarray((pk * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
    far = sky.copy(); x0, y0, x1, y1 = g['oldCard']; far[y0 - 6:y1 + 6, x0 - 6:x1 + 6] = False
    peak = far & (res > 25) & (res >= np.asarray(Image.fromarray(np.clip(res, 0, 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))))
    ys, xs = np.nonzero(peak); P = np.stack([xs, ys], 1); keep = [i for i in range(len(P)) if (np.abs(P - P[i]).max(axis=1) <= 12).sum() <= 2]
    return [(A - bg)[ys[i], xs[i]].clip(0, 255) for i in keep], lab


def splat(E, x, y, c, sig):
    x0, y0 = int(x) - 3, int(y) - 3; yy, xx = np.mgrid[y0:y0 + 7, x0:x0 + 7]
    E[y0:y0 + 7, x0:x0 + 7] += np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sig * sig))[..., None] * np.asarray(c)[None, None, :]


def rotm(yaw, pitch=0.0):
    cy, sy, cp, sp = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    return np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1.0]]) @ np.array([[cp, 0, -sp], [0, 1.0, 0], [sp, 0, cp]])


def seat_stars(g, R, dirs, looks, sky):
    Wd, Ht = g['size']; E = np.zeros((Ht, Wd, 3)); n = 0
    for d, c in zip(dirs, looks):
        q = R.T @ d
        if q[0] <= 0.05: continue
        x, y = g['vp'][0] + g['f'] * q[1] / q[0], g['vp'][1] - g['f'] * q[2] / q[0]
        if not (4 <= x < Wd - 4 and 4 <= y < Ht - 4) or not sky[int(y), int(x)]: continue
        splat(E, x, y, c, 0.6 * max(0.8, g['s'])); n += 1
    return E, n


def chase_space(size, cam, R, dirs, looks):
    Wd, Ht = size; E = np.full((Ht, Wd, 3), [5.0, 6.0, 8.0]); f, r_, u = C.basis(cam); fx = (Wd / 2) / math.tan(math.radians(cam['fovHDeg']) / 2)
    for d, c in zip(dirs, looks):
        q = R.T @ d; z = q @ f
        if z <= 0.05: continue
        x, y = Wd / 2 + (q @ r_) / z * fx, Ht / 2 - (q @ u) / z * fx
        if 4 <= x < Wd - 4 and 4 <= y < Ht - 4: splat(E, x, y, c, 0.6 * max(0.8, Wd / 1920))
    return np.clip(E, 0, 255)


# ---------------------------------------------------------------- drawing
def text_img(txt, w, px, SS_=4):
    f = font(w, px * SS_); bb = f.getbbox(txt); im = Image.new('L', (bb[2] - bb[0] + 4 * SS_, bb[3] - bb[1] + 4 * SS_), 0)
    ImageDraw.Draw(im).text((2 * SS_ - bb[0], 2 * SS_ - bb[1]), txt, fill=255, font=f); return im, SS_


def paste_alpha(A, al, col, X0, Y0):
    h, wdt = al.shape[:2]; Y1, X1 = min(A.shape[0], Y0 + h), min(A.shape[1], X0 + wdt); ys, xs = max(0, -Y0), max(0, -X0)
    A[Y0 + ys:Y1, X0 + xs:X1] = A[Y0 + ys:Y1, X0 + xs:X1] * (1 - al[ys:Y1 - Y0, xs:X1 - X0]) + np.array(col, float) * al[ys:Y1 - Y0, xs:X1 - X0]
    return (X0, Y0, X1, Y1)


def paste_text(A, txt, w, px, col, x, y, anchor='lt', shear=0.0):
    im, SS_ = text_img(txt, w, px)
    if shear:
        pad = int(abs(shear) * im.size[1]) + 2; big = Image.new('L', (im.size[0] + pad, im.size[1]), 0); big.paste(im, (pad if shear > 0 else 0, 0))
        im = big.transform(big.size, Image.AFFINE, (1, shear, -shear * im.size[1], 0, 1, 0), resample=Image.BICUBIC)
    wd, ht = im.size[0] / SS_, im.size[1] / SS_
    ox = x - (wd / 2 if anchor[0] == 'm' else (wd if anchor[0] == 'r' else 0)) - 2; oy = y - (ht / 2 if anchor[1] == 'm' else 0) - 2
    X0, Y0 = int(math.floor(ox)), int(math.floor(oy)); fx, fy = ox - X0, oy - Y0
    big = Image.new('L', (int(math.ceil(wd + 2)) * SS_, int(math.ceil(ht + 2)) * SS_), 0); big.paste(im, (int(round(fx * SS_)), int(round(fy * SS_))))
    al = np.asarray(big.resize((big.size[0] // SS_, big.size[1] // SS_), Image.BOX), float)[..., None] / 255
    return paste_alpha(A, al, col, X0, Y0)


def poly(A, pts, col, SS_=4, outline=None, width=1.0):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]; x0, y0 = int(min(xs)) - 4, int(min(ys)) - 4; x1, y1 = int(max(xs)) + 5, int(max(ys)) + 5
    im = Image.new('L', ((x1 - x0) * SS_, (y1 - y0) * SS_), 0); dr = ImageDraw.Draw(im); P = [((x - x0) * SS_, (y - y0) * SS_) for x, y in pts]
    if outline is None: dr.polygon(P, fill=255)
    else: dr.line(P + [P[0]], fill=255, width=max(1, int(round(width * SS_))), joint='curve')
    al = np.asarray(im.resize((x1 - x0, y1 - y0), Image.BOX), float)[..., None] / 255
    paste_alpha(A, al, col if outline is None else outline, x0, y0)


def chamfer(x0, y0, x1, y1, c):
    return [(x0 + c, y0), (x1, y0), (x1, y1 - c), (x1 - c, y1), (x0, y1), (x0, y0 + c)]


def card(A, s, status, cmds):
    Cd = CARD; f = font('Regular', 22 * s); widths = [f.getbbox(t)[2] - f.getbbox(t)[0] + 2 * Cd['btnPad'] * s for t in cmds]
    inner = max(sum(widths) + Cd['gap'] * s * max(0, len(cmds) - 1), font('Medium', 28 * s).getbbox(status)[2] + 0.0, 300 * s)
    x0 = 960 * s - inner / 2 - Cd['pad'] * s; x1 = 960 * s + inner / 2 + Cd['pad'] * s; y1 = Cd['bottom'] * s; y0 = y1 - Cd['height'] * s
    poly(A, chamfer(x0, y0, x1, y1, Cd['chamfer'] * s), Cd['bg']); poly(A, chamfer(x0, y0, x1, y1, Cd['chamfer'] * s), None, outline=Cd['edge'], width=1.0 * s)
    if not cmds:
        paste_text(A, status, 'Medium', 30 * s, Cd['title'], 960 * s, (y0 + y1) / 2, 'mm'); return (x0, y0, x1, y1)
    paste_text(A, status, 'Medium', 28 * s, Cd['title'], x0 + Cd['pad'] * s, y0 + 27 * s)
    by0, by1 = y0 + 66 * s, y0 + 111 * s; bx = x0 + Cd['pad'] * s; BUTTONS.clear()
    for t, w in zip(cmds, widths):
        BUTTONS[t] = [bx / s, by0 / s, (bx + w) / s, by1 / s]                    # 1080 coordinates for the clickable sample
        b = chamfer(bx, by0, bx + w, by1, Cd['btnChamfer'] * s); primary = t in ('派轮机员抢修', '授权使用抢修件', '接通旁路')
        if primary: poly(A, b, Cd['teal']); col = Cd['ink']
        else: poly(A, b, Cd['dark']); poly(A, b, None, outline=Cd['teal'], width=2 * s); col = Cd['teal']
        paste_text(A, t, 'Regular', 22 * s, col, bx + w / 2, (by0 + by1) / 2, 'mm'); bx += w + Cd['gap'] * s
    return (x0, y0, x1, y1)


def behind_arrow(A, s, x, y, lines):
    w, h, t = 15 * s, 13 * s, 4 * s
    poly(A, [(x - w, y - h), (x, y), (x + w, y - h), (x + w, y - h + t), (x, y + t), (x - w, y - h + t)], BRK['rgb'])
    return [paste_text(A, ln, 'Regular', BRK['labelPx1080'] * s, BRK['label'], x + 34 * s, y - 34 * s + i * 21 * s) for i, ln in enumerate(lines)]


def bracket(A, s, cx, cy, lines):
    hb = 25 * s; L = 13 * s; t = 4 * s
    for sx in (-1, 1):
        for sy in (-1, 1):
            X, Y = cx + sx * hb, cy + sy * hb
            poly(A, [(X, Y), (X - sx * L, Y), (X - sx * L, Y - sy * t), (X - sx * t, Y - sy * t), (X - sx * t, Y - sy * L), (X, Y - sy * L)], BRK['rgb'])
    return [paste_text(A, ln, 'Regular', BRK['labelPx1080'] * s, BRK['label'], cx, cy + hb + 3 * s + i * 21 * s, 'mt') for i, ln in enumerate(lines)]


# ---------------------------------------------------------------- console (WayfarerInstrument225.h, Index 0, left half)
def fit_digits(capture, g):
    """speed digits: find (px, shear, origin) whose rendering of the captured 「120」 best matches the capture (IoU of the bright mask)"""
    x0, y0, x1, y1 = g['digits']; L = capture.mean(axis=2); tgt = L[y0 - 6:y1 + 7, x0 - 6:x1 + 7] > 150; best = None
    for px in np.arange(0.95, 1.30, 0.025) * (y1 - y0):
        for sh in (0.10, 0.13, 0.16, 0.19, 0.22):
            A = np.zeros(tgt.shape + (3,)); paste_text(A, '120', 'Regular', px, (255, 255, 255), 0, 0, shear=sh)
            m = A[..., 0] > 150; ys, xs = np.nonzero(m)
            if not len(ys): continue
            dx, dy = 6 - xs.min(), 6 - ys.min(); B_ = np.zeros_like(m); yy, xx = ys + dy, xs + dx; ok = (yy < m.shape[0]) & (xx < m.shape[1]); B_[yy[ok], xx[ok]] = True
            iou = (B_ & tgt).sum() / max(1, (B_ | tgt).sum())
            if best is None or iou > best[0]: best = (iou, px, sh)
    return {'iou': best[0], 'px': best[1], 'shear': best[2], 'ox': x0, 'oy': y0}                  # new digits keep the ink box's top-left (left-aligned Text)


def erase(A, box):
    x0, y0, x1, y1 = box; l, r = A[y0:y1, x0 - 1], A[y0:y1, x1]; w = (np.arange(x0, x1) - (x0 - 1)) / (x1 - x0 + 1)
    A[y0:y1, x0:x1] = l[:, None] * (1 - w[None, :, None]) + r[:, None] * w[None, :, None]


def console(A, s, g, fit, speed, lim, out):
    """repaint the speed digits / bar / 上限 and add the candidate twin-drive rows; returns the touched box"""
    x0, y0, x1, y1 = g['digits']; erase(A, (x0 - 4, y0 - 4, x1 + 6, y1 + 5))
    tmp = np.zeros((int(fit['px'] * 2), int(fit['px'] * 4), 3)); paste_text(tmp, '%.0f' % speed, 'Regular', fit['px'], (255, 255, 255), 0, 0, shear=fit['shear'])
    m = tmp[..., 0]; ys, xs = np.nonzero(m > 1); al = (m[ys.min():ys.max() + 1, xs.min():xs.max() + 1] / 255.0)[..., None]
    paste_alpha(A, al, INK['Main'], fit['ox'], fit['oy'])
    bx0, by0, bx1, by1 = g['bar']; A[by0:by1 + 1, bx0:bx1 + 1] = INK['Rule']; A[by0:by1 + 1, bx0:int(round(bx0 + (bx1 - bx0) * min(1.0, speed / 180.0)))] = INK['Main']
    k = (bx1 - bx0) / 188.0; cx = lambda X: bx0 + (X - 300) * k; cy = lambda Y: by0 + (Y - 98) * k * 1.04; sh = fit['shear']; touched = [(x0 - 4, y0 - 4, x1 + 6, y1 + 5), (bx0, by0, bx1 + 1, by1 + 1)]
    if lim < 180: touched.append(paste_text(A, '上限 %.0f' % lim, 'Regular', 26 * 0.75 * k * 1.33, INK['Warn'], cx(300), cy(136), 'lm', shear=sh))
    for i, (lab, side) in enumerate((('左推', 'port'), ('右推', 'stbd'))):
        Y = cy(178 + 34 * i); cap = out[side + 'Cap']; val = out[side]; dmg = cap < 1.0 - 1e-9
        touched.append(paste_text(A, lab, 'Regular', 23 * 0.75 * k * 1.33, INK['Warn'] if dmg else INK['Sub'], cx(300), Y, 'lm', shear=sh))
        X0, X1 = int(round(cx(356))), int(round(cx(428))); hh = max(2, int(round(5 * k))); Y0, Y1 = int(round(Y - hh)), int(round(Y + hh))
        A[Y0:Y1, X0:X1] = INK['Rule']
        if dmg: A[Y0:Y1, int(round(X0 + (X1 - X0) * cap)):X1] = np.array(INK['Error']) * 0.45 + np.array(INK['Bg']) * 0.55
        if val > 0: A[Y0:Y1, X0:int(round(X0 + (X1 - X0) * val))] = INK['Warn'] if dmg else INK['Main']
        touched.append((X0, Y0, X1, Y1))
        touched.append(paste_text(A, '%.0f%%' % (100 * val), 'Regular', 23 * 0.75 * k * 1.33, INK['Warn'] if dmg else INK['Main'], cx(488), Y, 'rm', shear=sh))
    return touched


# ================================================================= compose
os.makedirs(os.path.join(W, 'player'), exist_ok=True)
OUT = {'generator': 'dp_compose.py', 'frames': FRAMES, 'images': {}, 'sizes': {}}
for r, g in SIZES.items():
    s = g['s']; path = os.path.join(LAB, *g['base'].split('/')); capture = np.asarray(Image.open(path).convert('RGB')).astype(float); base = capture.copy()
    if 'residue' in g:
        x0, y0, x1, y1 = g['residue']; wts = (np.arange(x0, x1) - (x0 - 1)) / (x1 - x0 + 1)
        base[y0:y1, x0:x1] = capture[y0:y1, x0 - 1][:, None] * (1 - wts[None, :, None]) + capture[y0:y1, x1][:, None] * wts[None, :, None]
    sky = sky_mask(g); bg = np.asarray(Image.fromarray(base.astype(np.uint8)).filter(ImageFilter.MedianFilter(9))).astype(float)
    looks, starmask = real_stars(base, bg, sky, g); clean = base.copy(); kill = starmask & sky; clean[kill] = bg[kill]
    if r == '1080':
        probe = np.random.default_rng(1).normal(size=(20000, 3)); probe /= np.linalg.norm(probe, axis=1)[:, None]
        fx = [(q[0] > 0.05) and abs(1228.74 * q[1] / q[0]) < 956 and abs(1228.74 * q[2] / q[0]) < 536 and sky[int(540 - 1228.74 * q[2] / q[0]), int(960 + 1228.74 * q[1] / q[0])] for q in probe]
        NSTAR = int(round(len(looks) / max(1e-3, np.mean(fx)))); LOOKS = looks
    rng = np.random.default_rng(318); dirs = rng.normal(size=(NSTAR, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]; lk = [LOOKS[i % len(LOOKS)] for i in range(NSTAR)]
    fit = fit_digits(capture, g); tabsrc = np.asarray(Image.open(os.path.join(LAB, *g['chaseTabs'].split('/'))).convert('RGB')).astype(float)
    OUT['sizes'][r] = {'seatBase': g['base'], 'seatBaseSha256': sha(path), 'chaseTabs': g['chaseTabs'], 'chaseTabsSha256': sha(os.path.join(LAB, *g['chaseTabs'].split('/'))), 'run': g['run'], 'digitFit': fit}
    for key, b, t in FRAMES:
        sm = samp(b, t); R = rotm(sm['yaw'], sm['pitch']); status, cmds = hud_state(sm, b); out = outputs(sm); lim = limit(sm)
        gp = R.T @ (np.array(sm['rp']) - np.array(sm['hp'])) * 100.0; rng_m = sm['range']; opening = float((np.array(sm['hv']) - np.array(sm['rv'])) @ ((np.array(sm['hp']) - np.array(sm['rp'])) / rng_m))
        lines = ['%.1f km' % (rng_m / 1000.0), '%s %.0f m/s' % ('拉开' if opening >= 0 else '逼近', abs(opening))]
        # ---------------- seat
        E, nstars = seat_stars(g, R, dirs, lk, sky); A = 255 - (255 - clean) * (255 - np.clip(E * sky[..., None], 0, 255)) / 255
        x0, y0, x1, y1 = g['oldCard']; cb = card(A, s, status, cmds)
        assert cb[0] <= x0 and cb[1] <= y0 and cb[2] >= x1 and cb[3] >= y1, 'the card covers the captured card'
        touched = console(A, s, g, fit, sm['speed'], lim, out)
        xy, z = C.project(C.cam_seated(), gp, g['size']); gx, gy = xy[0]
        if z[0] > 0 and 0 <= gx < g['size'][0] and 0 <= gy < g['skyBottom'] and sky[int(gy), int(gx)]: mk = ('bracket', gx, gy); boxes = bracket(A, s, gx, gy, lines)
        else:
            brg = abs(math.degrees(math.atan2(gp[1], gp[0]))); mk = ('behind', max(1290.0, 1240 + 600 * math.sin(math.radians(brg))) * s, g['skyBottom'] - 40 * s); boxes = behind_arrow(A, s, mk[1], mk[2], lines)
        outimg = np.clip(np.round(A), 0, 255).astype(np.uint8); name = 'seat-%s-%s.png' % (key, r); Image.fromarray(outimg).save(os.path.join(W, 'player', name))
        changed = np.abs(outimg.astype(int) - capture.astype(int)).max(axis=2) > 0; allowed = sky.copy()
        for bx in [cb] + boxes + touched: X0, Y0, X1, Y1 = [int(v) for v in bx]; allowed[max(0, Y0 - 2):Y1 + 3, max(0, X0 - 2):X1 + 3] = True
        rr = int(40 * s); allowed[int(mk[2]) - rr:int(mk[2]) + rr, int(mk[1]) - rr:int(mk[1]) + rr] = True
        OUT['images'][name] = {'view': 'seat', 'key': key, 'size': r, 'branch': b, 't': sm['t'], 'yaw': sm['yaw'], 'status': status, 'commands': cmds, 'speed': sm['speed'], 'limit': lim,
                               'outputs': out, 'stage': sm['stage'], 'balanced': sm['balanced'], 'marker': [mk[0], float(mk[1]), float(mk[2])], 'labels': lines, 'card': list(cb),
                               'buttons': dict(BUTTONS) if cmds else {},
                               'stars': nstars, 'changedOutsideAllowed': int((changed & ~allowed).sum())}
        # ---------------- drive pod
        if key in POD_OF and os.path.exists(os.path.join(W, 'renders', POD_OF[key] + '-pod.png')):
            P = POD_OF[key]; R1 = np.asarray(Image.open(os.path.join(W, 'renders', P + '-pod.png')).convert('RGBA')).astype(float); al = R1[..., 3:] / 255
            prem = np.where(al > 0, R1[..., :3] * al, R1[..., :3])
            if r != '1080':
                prem = np.asarray(Image.fromarray(np.clip(prem, 0, 255).astype(np.uint8)).resize(g['size'], Image.LANCZOS)).astype(float)
                al = np.asarray(Image.fromarray((al[..., 0] * 255).astype(np.uint8)).resize(g['size'], Image.LANCZOS)).astype(float)[..., None] / 255
            A = prem + chase_space(g['size'], POD['camera'], R, dirs, lk) * (1 - al)
            X0, Y0, X1, Y1 = g['tabs']; tb = tabsrc[Y0:Y1, X0:X1]; ta = np.clip((tb.mean(axis=2, keepdims=True) - 8) / 14, 0, 1); A[Y0:Y1, X0:X1] = tb * ta + A[Y0:Y1, X0:X1] * (1 - ta)
            cbp = card(A, s, status, cmds)
            outimg = np.clip(np.round(A), 0, 255).astype(np.uint8); name = 'pod-%s-%s.png' % (key, r); Image.fromarray(outimg).save(os.path.join(W, 'player', name))
            OUT['images'][name] = {'view': 'pod', 'key': key, 'render': P, 'size': r, 'branch': b, 't': sm['t'], 'status': status, 'commands': cmds, 'card': list(cbp), 'drawn': POD['renders'][P]['drawn'],
                                   'outputs': POD['renders'][P]['output'], 'breachXY': [v * s for v in POD['screens']['breach']]}
        print(r, key, b, sm['t'], status, cmds, 'speed %.1f limit %.1f' % (sm['speed'], lim), {k: round(v, 3) for k, v in out.items()}, mk[0])
# ================================================================= checks (MAIN323 three + structure)
I = OUT['images']; im = lambda v, k, r='1080': I['%s-%s-%s.png' % (v, k, r)]
for r in SIZES:
    check('seat %s: only the window, the card, the threat mark and the console figures differ from the capture' % r, all(im('seat', k, r)['changedOutsideAllowed'] == 0 for k, _, _ in FRAMES),
          {k: im('seat', k, r)['changedOutsideAllowed'] for k, _, _ in FRAMES})
    check('digit fit %s (IoU of the repainted 「120」 against the capture)' % r, OUT['sizes'][r]['digitFit']['iou'] > 0.6, OUT['sizes'][r]['digitFit'])
F2, F3 = im('seat', 'F2'), im('seat', 'F3')
check('MAIN323-1 isolated: the port drive reads 0 (seat rows and pod fan), the stage is past isolation', F2['outputs']['portCap'] == 0.0 and F2['outputs']['port'] == 0.0
      and F2['stage'] in ('Bypassing', 'Isolated') and not any(d.startswith('fan port') for d in POD['renders']['P2']['drawn']), [F2['outputs'], F2['stage'], POD['renders']['P2']['drawn']])
check('MAIN323-2 limited: the port drive reads 69 % (Lerp(38.84 %, 100 %, .5)), seat and pod', abs(F3['outputs']['portCap'] - 0.6941955814313971) < 1e-9 and round(100 * F3['outputs']['port']) == 69
      and 'fan port 69%' in POD['renders']['P3']['drawn'], [F3['outputs'], POD['renders']['P3']['drawn']])
check('MAIN323-3 the breach stays: drawn in every pod frame at the actual hit, hot only at the hit', all(any(d.startswith('breach') for d in POD['renders'][p]['drawn']) for p in ('P1', 'P2', 'P3'))
      and 'breach hot' in POD['renders']['P1']['drawn'] and 'breach hot' not in POD['renders']['P3']['drawn'], {p: POD['renders'][p]['drawn'] for p in ('P1', 'P2', 'P3')})
check('installed numbers reproduced (Shipping patch1080 / patch720)', abs(SIM['summary']['A']['end'] - SIM['shipping']['arrival']) < 1e-6 and
      abs(SIM['shippingCheck']['limitedSpeed'] - SIM['shipping']['speeds'][2]) < 1e-6, [SIM['summary']['A']['end'], SIM['shippingCheck']])
check('commands are the installed ones only', all(c in ('配平推力', '恢复双机全推', '派轮机员抢修', '授权使用抢修件', '接通旁路', '接手检修台') for v in I.values() for c in v['commands']))
check('outcomes: trimmed reaches the rendezvous, untrimmed misses it', im('seat', 'F4')['status'] == '已进入巡逻区' and im('seat', 'F5')['status'] == '错过接应区')
for k, _, _ in FRAMES:
    a = np.array(im('seat', k, '720')['marker'][1:]); bb = np.array(im('seat', k, '1080')['marker'][1:]) * 2 / 3
    check('720 threat mark at 2/3 of 1080 %s' % k, np.abs(a - bb).max() <= 1.0, (a - bb).tolist())
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'info': info}
json.dump(OUT, open(os.path.join(W, 'data', 'compose.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
json.dump(res, open(os.path.join(W, 'dp-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('DP_COMPOSE checks', len(run), 'passed', res['passed'], [k for k, v in run.items() if not v])
