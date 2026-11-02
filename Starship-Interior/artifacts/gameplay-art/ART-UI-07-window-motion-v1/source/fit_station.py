# ART-UI-07-WINDOW-MOTION (Claude, MAIN306): the depth of 远望站 for the layered window. The station sprite cut from the 0 s seat frame
# (prep_window.py) is a billboard on the centreline at Z = Zs; for each candidate Zs it is projected with the fitted seat camera
# (cameras.json) to the 1.2 s and 3.2 s poses - moved to where its anchor lands and scaled by the depth ratio - and compared with the
# real frames there (normalised cross-correlation of luminance over the window). The best Zs and the per-instant scores go to the json.
# Usage: python fit_station.py <游戏 root> <cameras.json> <layers dir> <out json>
import sys, os, json, math
import numpy as np
from PIL import Image
ROOT, CAMS, LAYERS, OUT = sys.argv[1:5]
cams = json.load(open(CAMS, encoding='utf-8')); seat = cams['seat']
F = {(f['event'], f['view']): f for f in json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Helm306', 'r2', 'approach-frames.json'), encoding='utf-8'))['captures']['yaw1080']['frames']}


def pose(f):
    X, Y, Z = f['berthOffsetM']; return np.array([X, Y, Z]), math.atan2(X, Z) + math.radians(f['rightDeg'])


def screen(P, yaw, B):
    Fw = np.array([-math.sin(yaw), 0., -math.cos(yaw)]); Rt = np.array([math.cos(yaw), 0., -math.sin(yaw)]); Up = np.array([0., 1., 0.])
    C = P + Fw * seat['ahead'] + Up * seat['height']; r = B - C; z = r @ Fw
    return 960 + seat['focal1080'] * (r @ Rt) / z, 540 - seat['focal1080'] * (r @ Up) / z, z


sprite = Image.open(os.path.join(LAYERS, 'seat-station-1080.png')); P0, y0 = pose(F[('auto', 'seat')])
lum = lambda im: np.asarray(im.convert('L'), np.float64)
real = {e: lum(Image.open(os.path.join(LAYERS, 'real-%s-seat-1080.jpg' % e))) for e in ('off_axis', 'corrected')}
win = np.zeros((1080, 1920), bool); win[130:700, 380:1540] = True                         # inside the panes, above the glare shield


def score(Zs, e):
    B = np.array([0., P0[1] + seat['height'], Zs]); u0, v0, z0 = screen(P0, y0, B); P, yaw = pose(F[(e, 'seat')]); u, v, z = screen(P, yaw, B)
    if z <= 1:
        return -1, None
    s = z0 / z; w, h = sprite.size; im = sprite.resize((max(1, round(w * s)), max(1, round(h * s))), Image.BILINEAR)
    canvas = Image.new('RGBA', (1920, 1080), (0, 0, 0, 255)); canvas.alpha_composite(im, (round(u - u0 * s), round(v - v0 * s)))
    a = lum(canvas)[win]; b = real[e][win]; a = a - a.mean(); b = b - b.mean()
    return float(a @ b / math.sqrt((a @ a) * (b @ b))), (round(u, 1), round(v, 1), round(s, 4))


grid = []
for Zs in np.arange(-120, 41, 5):
    sc = [score(Zs, e) for e in ('off_axis', 'corrected')]; grid.append((float(Zs), sc[0][0] + sc[1][0], sc))
Zb = max(grid, key=lambda g: g[1])[0]
fine = [(float(Zs), sum(score(Zs, e)[0] for e in ('off_axis', 'corrected'))) for Zs in np.arange(Zb - 5, Zb + 5.01, 1)]
Zs = max(fine, key=lambda g: g[1])[0]; best = {e: score(Zs, e) for e in ('off_axis', 'corrected')}
out = {'stationZ': Zs, 'scores': {e: {'ncc': round(v[0], 4), 'anchor': v[1]} for e, v in best.items()}, 'coarse': [(g[0], round(g[1], 4)) for g in grid]}
json.dump(out, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print(json.dumps({k: out[k] for k in ('stationZ', 'scores')}))
