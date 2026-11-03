# ART-UI-09-ROUTE-HELM (Claude): builds the four player views per size on the real seat frames, from work/geometry.json.
#   window  emissive lights outside the glass, screen-blended inside the sky mask (struts, console hood and HUD tabs stay real):
#           lane beacons (teal) on two rails beside the lane, the zone boundary as a ring of amber lamps around the lane, both seen
#           through the recovered seat camera and streaked by the flight (each light drawn from where it was a few metres ago).
#   card    the 全程 label names the segment the ship is in; the progress box (still the whole trip) is cut into its segments, the
#           no-man's-land amber; m3 / m4 readouts are put together from real readout glyphs of the same flight.
# Writes work/player/<id>-<size>.png and work/scene.json (the constants every light was drawn from).
# Usage: python rh_compose.py <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT, W = sys.argv[1:3]
G = json.load(open(os.path.join(W, 'geometry.json'), encoding='utf-8'))
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); FONT = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts', 'NotoSansSC.ttf')
SCENE = {
    'rails': {'x': 30.0, 'y': 4.0, 'spacing': 30.0, 'streak': 10.0, 'size': 0.5, 'colour': [94, 211, 197], 'core': [214, 255, 246]},
    'gate': {'radius': 34.0, 'lamps': 24, 'phaseDeg': 7.5, 'streak': 8.0, 'size': 1.1, 'ring': 0.3, 'colour': [255, 181, 71], 'core': [255, 236, 200]},
    'labels': {'patrol': '巡逻航段', 'wild': '无人区'}, 'amber': [255, 181, 71], 'amberTrack': [112, 78, 30], 'gapPx1080': 2.0, 'supersample': 2}
SS = SCENE['supersample']
def screen(base, e):   # screen blend, both 0..255 floats
    return 255 - (255 - base) * (255 - np.clip(e, 0, 255)) / 255
def window(r, m, base):
    g = G['sizes'][r]; s = g['scale']; Wd, Ht = g['size']; vx, vy = g['window']['vp']; f = g['window']['focal']
    P = lambda X, Y, Z: ((vx + f * X / Z) * SS, (vy + f * Y / Z) * SS)
    layers = {}
    def streak(key, a, b, w, inten):
        im = layers.setdefault(key, Image.new('L', (Wd * SS, Ht * SS), 0)); dr = ImageDraw.Draw(im); v = int(round(255 * inten))
        dr.line([a, b], fill=v, width=max(1, int(round(w * SS)))); rr = w * SS / 2
        for p in (a, b): dr.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=v)
    R, Gt = SCENE['rails'], SCENE['gate']; drawn = {'beacons': 0, 'lamps': 0}
    if m['window']['teal']:
        z0, z1 = m['window']['teal']; z = z0
        while z <= z1:
            for side in (-1, 1):
                a = P(side * R['x'], R['y'], z + R['streak']); b = P(side * R['x'], R['y'], z)
                streak('teal', a, b, max(1.2 * s, f * R['size'] / z), min(1.0, max(.3, (150 / z) ** .3))); drawn['beacons'] += 1
            z += R['spacing']
    if m['window']['gate']:
        zr = m['window']['gate']; rpx = f * Gt['radius'] / zr
        im = layers.setdefault('amber', Image.new('L', (Wd * SS, Ht * SS), 0))
        ImageDraw.Draw(im).ellipse([(vx - rpx) * SS, (vy - rpx) * SS, (vx + rpx) * SS, (vy + rpx) * SS], outline=int(255 * Gt['ring']), width=max(1, int(round(1.5 * s * SS))))
        for k in range(Gt['lamps']):
            th = math.radians(Gt['phaseDeg'] + 360 * k / Gt['lamps']); X, Y = Gt['radius'] * math.cos(th), -Gt['radius'] * math.sin(th)
            streak('amber', P(X, Y, zr + Gt['streak']), P(X, Y, zr), max(1.6 * s, f * Gt['size'] / zr), 1.0); drawn['lamps'] += 1
    e = np.zeros((Ht, Wd, 3))
    for key, im in layers.items():
        col, core = (R['colour'], R['core']) if key == 'teal' else (Gt['colour'], Gt['core'])
        sharp = np.asarray(im, float) / 255
        g1 = np.asarray(im.filter(ImageFilter.GaussianBlur(3 * s * SS)), float) / 255
        g2 = np.asarray(im.filter(ImageFilter.GaussianBlur(11 * s * SS)), float) / 255
        acc = sharp[..., None] * np.array(core) * .85 + (sharp * .35 + g1 * 1.6 + g2 * 1.1)[..., None] * np.array(col)
        e += acc.reshape(Ht, SS, Wd, SS, 3).mean(axis=(1, 3))
    sky = Image.open(os.path.join(W, g['window']['skyMask'])).convert('L').filter(ImageFilter.GaussianBlur(.6 * max(1, s)))
    e *= (np.asarray(sky, float) / 255)[..., None]
    return screen(base, e), e, drawn
def erase(A, rect):   # card background: per row, the mean of the columns just outside the box
    x0, y0, x1, y1 = rect
    for y in range(y0, y1):
        A[y, x0:x1] = (A[y, x0 - 1] + A[y, x1]) / 2
def card(r, m, A, donors):
    g = G['sizes'][r]; s = g['scale']; bg = np.array(g['bg'], float)
    # label
    L = g['label']; erase(A, L['erase']); px = L['font']['px']; K = 4
    fz = ImageFont.truetype(FONT, int(round(px * K))); fz.set_variation_by_axes([L['font']['weight']])
    bb = fz.getbbox('全程'); ox, oy = L['ink'][0] * K - bb[0], L['ink'][1] * K - bb[1]   # the installed text origin, recovered from 全程's ink
    x0, y0, x1, y1 = L['erase']; text = SCENE['labels'][m['zone']]
    im = Image.new('L', ((x1 - x0) * K, (y1 - y0) * K), 0); ImageDraw.Draw(im).text((ox - x0 * K, oy - y0 * K), text, fill=255, font=fz)
    al = np.asarray(im.resize((x1 - x0, y1 - y0), Image.BOX), float)[..., None] / 255
    fg = np.array(SCENE['amber'] if m['zone'] == 'wild' else L['fg'], float)
    A[y0:y1, x0:x1] = A[y0:y1, x0:x1] * (1 - al) + fg * al
    tb = np.nonzero(al[..., 0].max(axis=0) > .3)[0]; label_ink = [int(x0 + tb.min()), int(x0 + tb.max())]
    # progress box, cut into its segments
    B = g['bar']; ya, yb = B['rows']; left, right = B['left'], B['right']; wdt = right - left
    xe, xx, xf = left + G['zone']['entryProgress'] * wdt, left + G['zone']['exitProgress'] * wdt, left + m['progress'] * wdt
    gap = SCENE['gapPx1080'] * s / 2
    segs = [(left, xe - gap, 'patrol'), (xe + gap, xx - gap, 'wild'), (xx + gap, right, 'patrol')]
    fillR, trackR = np.array(B['fillRows'], float), np.array(B['trackRows'], float)
    lum = lambda c: (c - bg) @ np.array([.3, .59, .11])
    afill = np.clip(lum(fillR) / lum(fillR[len(fillR) // 2]), 0, 1)[:, None]; atrack = np.clip(lum(trackR) / lum(trackR[len(trackR) // 2]), 0, 1)[:, None]
    amber_fill = bg + afill * (np.array(SCENE['amber']) - bg); amber_track = bg + atrack * (np.array(SCENE['amberTrack']) - bg)
    cov = lambda a, b, x: max(0., min(b, x + 1) - max(a, x))
    for x in range(int(math.floor(left)) - 1, int(math.ceil(right)) + 2):
        col = np.zeros((yb - ya, 3)); tot = 0.
        for a, b, kind in segs:
            for a2, b2, filled in ((a, min(b, xf), True), (max(a, xf), b, False)):
                c = cov(a2, b2, x) if b2 > a2 else 0.
                if c <= 0: continue
                rows = (fillR if filled else trackR) if kind == 'patrol' else (amber_fill if filled else amber_track)
                col += c * rows; tot += c
        A[ya:yb, x] = col + (1 - tot) * A[ya:yb, x] if tot < 1 else col
    # readout (m3 / m4): real glyphs of the same flight
    if m['readout'] != 'real':
        D = g['digits']; erase(A, D['erase'])
        for key in m['readout']:   # light text on the dark card: the lighter pixel wins, so a moved cell's tail never cuts its neighbour
            gl = D['glyphs'][key]; sx0, sy0, sx1, sy1 = gl['rect']; dx = -D['advance'] if (key.endswith('L') and gl['cell'] == 1) else 0
            A[sy0:sy1, sx0 + dx:sx1 + dx] = np.maximum(A[sy0:sy1, sx0 + dx:sx1 + dx], donors[gl['frame']][sy0:sy1, sx0:sx1])
    return {'labelInk': label_ink, 'zoneEntryX': xe, 'zoneExitX': xx, 'fillEndX': xf}
os.makedirs(os.path.join(W, 'player'), exist_ok=True)
OUT = {'scene': SCENE, 'images': {}}
for r, g in G['sizes'].items():
    ld = lambda n: np.asarray(Image.open(os.path.join(LAB, *g['run'].split('/'), n + '.png')).convert('RGB')).astype(float)
    donors = {n: ld(n) for n in ('flight-28-01-on', 'flight-29-01-on', 'flight-29-03-on', 'flight-29-06-on')}
    for m in G['moments']:
        base = ld(m['base']); A, e, drawn = window(r, m, base)
        info = card(r, m, A, donors)
        out = np.clip(np.round(A), 0, 255).astype(np.uint8); name = '%s-%s.png' % (m['id'], r)
        Image.fromarray(out).save(os.path.join(W, 'player', name))
        OUT['images'][name] = {'moment': m['id'], 'size': r, 'base': g['run'] + '/' + m['base'] + '.png', 'drawn': drawn, **info,
                               'emissionMax': float(e.max()), 'emissionPixels': int((e.max(axis=2) > 1).sum())}
        print(name, drawn, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in info.items()}, 'emission px', OUT['images'][name]['emissionPixels'])
json.dump(OUT, open(os.path.join(W, 'scene.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RH_COMPOSE', len(OUT['images']))
