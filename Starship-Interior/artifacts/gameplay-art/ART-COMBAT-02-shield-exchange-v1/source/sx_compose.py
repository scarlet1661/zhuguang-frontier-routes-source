# ART-COMBAT-02 (Claude): player images (1080p as rendered, 720p downscaled), review sheets and the checks of the shield exchange, from
# sx_render.py's beauty and ID frames and sx_build.py's scene.json. The captions sit above the images on the sheets, never on a player image.
# Checks (sx-check.json): same camera and ship in the three frames; which cue appears in which frame; shield and armour hits told apart by
# colour (hue) in both motion modes and by place (the shield patch floats off the hull, the armour mark sits on it); reduced motion has no
# flash (lower peak brightness); the interceptor's bearing and range change frame to frame; the turret's arc as built.
# Usage: python sx_compose.py <work dir>
import sys, os, json, colorsys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W = sys.argv[1]; RD = os.path.join(W, 'renders'); S = json.load(open(os.path.join(W, 'data', 'scene.json'), encoding='utf-8'))
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc' if n < 0 else r'C:\Windows\Fonts\msyh.ttc', abs(n))
BG, T1, AM = (6, 8, 10), (233, 239, 237), (255, 181, 71)
FR = {'X1': '1-尾盾挡住第一轮点射', 'X2': '2-敌艇绕到右侧擦过舷甲', 'X3': '3-侧滑让出背炮射界敌艇转开'}
MODE = {'std': '', 'red': '减少动态-'}
ID = {'ship': (255, 0, 0), 'turret': (0, 255, 0), 'gp007': (0, 0, 255), 'shield': (0, 255, 255), 'armor': (255, 128, 0), 'scorch': (128, 0, 0),
      'enemyfire': (255, 0, 255), 'ownfire': (255, 255, 0), 'thrust': (255, 255, 255)}
img = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(np.int32)
masks = {}
for b in FR:
    for m in MODE:
        A = img(os.path.join(RD, '%s-%s_id.png' % (b, m))); masks[b, m] = {k: (np.abs(A - np.array(c)).sum(2) < 40) for k, c in ID.items()}
run = {}; info = {}


def check(k, ok, val=None):
    run[k] = bool(ok); info[k] = val


# same camera, same ship: the hull mask barely moves between frames (only the cues and the interceptor cover it)
iou = lambda a, b: float((a & b).sum() / max(1, (a | b).sum()))
for b in ('X2', 'X3'):
    check('sameCameraShip:X1-%s' % b, iou(masks['X1', 'std']['ship'], masks[b, 'std']['ship']) > 0.97, iou(masks['X1', 'std']['ship'], masks[b, 'std']['ship']))
# which cue in which frame (both modes)
for m in MODE:
    c = {b: {k: int(v.sum()) for k, v in masks[b, m].items()} for b in FR}; info['counts:' + m] = c
    check('X1 shield only:' + m, c['X1']['shield'] > 150 and c['X1']['armor'] == 0 and c['X1']['ownfire'] == 0)
    check('X2 armour only:' + m, c['X2']['armor'] > 60 and c['X2']['shield'] == 0 and c['X2']['ownfire'] == 0 and c['X2']['scorch'] > 0)
    check('X3 own fire, enemy fire interrupted:' + m, c['X3']['ownfire'] > 60 and c['X3']['enemyfire'] == 0 and c['X3']['shield'] == 0 and c['X3']['armor'] == 0)
    check('gp007 visible every frame:' + m, all(c[b]['gp007'] > 300 for b in FR))
# shield and armour told apart: hue of the rendered cue pixels (normal and reduced), and place (on / off the hull)
for m in MODE:
    hues = {}
    for b, k in (('X1', 'shield'), ('X2', 'armor')):
        P = img(os.path.join(RD, '%s-%s.png' % (b, m)))[masks[b, m][k]] / 255.0; rgb = P.mean(0)
        h, s, v = colorsys.rgb_to_hsv(*rgb); hues[k] = {'hueDeg': h * 360, 'sat': s, 'val': v, 'p99Luma': float(np.percentile(P @ [0.2126, 0.7152, 0.0722], 99))}
    info['hue:' + m] = hues
    d = abs(hues['shield']['hueDeg'] - hues['armor']['hueDeg']); d = min(d, 360 - d)
    check('shield vs armour hue:' + m, 170 <= hues['shield']['hueDeg'] <= 220 and 10 <= hues['armor']['hueDeg'] <= 50 and d > 120, d)
for m in MODE:
    ship = Image.fromarray((masks['X2', m]['ship'] * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7)); near = np.asarray(ship) > 0
    a = masks['X2', m]['armor']; check('armour mark on the hull:' + m, (a & near).sum() / max(1, a.sum()) > 0.8, float((a & near).sum() / max(1, a.sum())))
check('shield patch off the hull (3D)', all((s['standoffFromHullCm'] or 0) > 100 for s in S['beats']['X1']['shots']), [s['standoffFromHullCm'] for s in S['beats']['X1']['shots']])
check('reduced has no flash', info['hue:red']['shield']['p99Luma'] < info['hue:std']['shield']['p99Luma'] and info['hue:red']['armor']['p99Luma'] <= info['hue:std']['armor']['p99Luma'] + 0.02,
      [info['hue:std']['shield']['p99Luma'], info['hue:red']['shield']['p99Luma']])
# the interceptor moves: bearing on screen and range change; the turret cannot bear in X2 and can in X3
cen = {}
for b in FR:
    ys, xs = np.nonzero(masks[b, 'std']['gp007']); cen[b] = [float(xs.mean()), float(ys.mean())]
info['gp007ScreenCentre'] = cen; G = {b: S['beats'][b]['gp007'] for b in FR}
check('bearing changes X1->X2->X3', abs(G['X1']['azDeg'] - G['X2']['azDeg']) > 30 and abs(cen['X1'][0] - cen['X2'][0]) + abs(cen['X1'][1] - cen['X2'][1]) > 150 and
      abs(cen['X2'][0] - cen['X3'][0]) + abs(cen['X2'][1] - cen['X3'][1]) > 60, {b: [G[b]['azDeg'], G[b]['rangeM']] for b in FR})
check('range opens in X3', G['X3']['rangeM'] > G['X2']['rangeM'] + 8, [G['X2']['rangeM'], G['X3']['rangeM']])
check('turret arc: X2 cannot bear, X3 can', S['beats']['X2']['turret']['canBear'] is False and S['beats']['X3']['turret']['canBear'] is True,
      [S['beats']['X2']['turret']['aimNeededDeg'], S['beats']['X3']['turret']['aimDeg']])
check('X1 hits inside the shield cone, X2 grazes from outside it', all(s['offAxisDeg'] <= S['shield']['halfAngleDeg'] for s in S['beats']['X1']['shots']) and
      all(8 <= s['grazeDeg'] <= 25 and (s['shieldOffAxisDeg'] is None or s['shieldOffAxisDeg'] > S['shield']['halfAngleDeg']) for s in S['beats']['X2']['shots']),
      [[s['offAxisDeg'] for s in S['beats']['X1']['shots']], [[s['grazeDeg'], s['shieldOffAxisDeg']] for s in S['beats']['X2']['shots']]])
check('hits visible from the camera', all(s['visibleFromCamera'] for b in ('X1', 'X2') for s in S['beats'][b]['shots']))
# ---------- player images ----------
os.makedirs(os.path.join(W, 'player'), exist_ok=True)
for b, name in FR.items():
    for m, pre in MODE.items():
        im = Image.open(os.path.join(RD, '%s-%s.png' % (b, m))).convert('RGB'); assert im.size == (1920, 1080)
        im.save(os.path.join(W, 'player', '%s%s-1080.png' % (pre, name))); im.resize((1280, 720), Image.LANCZOS).save(os.path.join(W, 'player', '%s%s-720.png' % (pre, name)))
# ---------- sheets ----------
def sheet(path, title, rows):
    sc = .5; tw, th = int(1920 * sc), int(1080 * sc); im = Image.new('RGB', (24 + 3 * (tw + 20), 80 + len(rows) * (th + 56)), BG); dr = ImageDraw.Draw(im)
    dr.text((24, 18), title, fill=T1, font=F(-30))
    for r, (label, m) in enumerate(rows):
        for c, b in enumerate(FR):
            x, y = 24 + c * (tw + 20), 80 + r * (th + 56)
            im.paste(Image.open(os.path.join(RD, '%s-%s.png' % (b, m))).convert('RGB').resize((tw, th), Image.LANCZOS), (x, y + 30))
            dr.text((x, y + 2), '%s%s' % (label, FR[b][2:]), fill=AM, font=F(20))
    im.save(path)


sheet(os.path.join(W, 'sx-01-三帧.png'), '尾盾挡弹 → 敌艇绕右擦过舷甲 → 侧滑开背炮射界（同一红隼、同一 GP007、同一机位，灰盒）', [('', 'std'), ('减少动态 · ', 'red')])
# close-ups: the shield hit (X1) next to the armour graze (X2), normal and reduced - the eye test of "shield or armour"
def crop_box(mask, pad=70):
    ys, xs = np.nonzero(mask); x0, x1, y0, y1 = xs.min() - pad, xs.max() + pad, ys.min() - pad, ys.max() + pad; s = max(x1 - x0, y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; return (int(cx - s / 2), int(cy - s / 2), int(cx + s / 2), int(cy + s / 2))
tile = 420; im = Image.new('RGB', (24 + 4 * (tile + 20), 90 + tile + 20), BG); dr = ImageDraw.Draw(im)
dr.text((24, 16), '命中盾与命中装甲（同尺寸局部放大，左两格普通、右两格减少动态）', fill=T1, font=F(-26))
for c, (b, k, m, cap) in enumerate((('X1', 'shield', 'std', '盾：青色六边形，悬在船外'), ('X2', 'armor', 'std', '装甲：火花与焦痕，贴在舷甲'),
                                    ('X1', 'shield', 'red', '减少动态 · 盾：静态六边形'), ('X2', 'armor', 'red', '减少动态 · 装甲：静态环标与焦痕'))):
    box = crop_box(masks[b, m][k]); x = 24 + c * (tile + 20)
    im.paste(Image.open(os.path.join(RD, '%s-%s.png' % (b, m))).convert('RGB').crop(box).resize((tile, tile), Image.LANCZOS), (x, 90)); dr.text((x, 58), cap, fill=AM, font=F(20))
im.save(os.path.join(W, 'sx-02-盾与甲.png'))
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'info': info}
json.dump(res, open(os.path.join(W, 'sx-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('SX_COMPOSE checks', len(run), 'passed', res['passed'], [k for k, v in run.items() if not v])
