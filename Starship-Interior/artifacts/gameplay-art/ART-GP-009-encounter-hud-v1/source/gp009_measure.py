# ART-GP-009-P1: measure the existing HUD panels in real Shipping screenshots (read only) -> hud-measure.json.
# Each panel starts from a rough rectangle read off the screenshot; every edge is then snapped to the strongest
# luminance step within +-6 px, averaged along the edge (corners excluded). Slate = px / (height / 1080).
# Usage: python gp009_measure.py <ShippingAcceptance evidence root> <out json>
import sys, os, json
import numpy as np
from PIL import Image

SHOTS = {
    'crew-00': '20261028-162552-65e2dae7/crew-00.png',
    'crew-01': '20261028-162552-65e2dae7/crew-01.png',
    'player-00': '20261028-162552-65e2dae7/player-00.png',
    'player-03': '20261028-162552-65e2dae7/player-03.png',
    'stellar-11-00': '20261027-142454-49799b52/stellar-11-00.png',
    'stellar-10-00': '20261027-142454-49799b52/stellar-10-00.png',
}
# (panel, shot, rough rect in that shot's px, edges to refine)
ROUGH = [
    ('status_card.docked', 'crew-00', (27, 27, 327, 165), 'lrtb'),
    ('status_card.docked', 'player-00', (27, 27, 327, 165), 'lrtb'),
    ('status_card.cruise', 'stellar-11-00', (32, 32, 392, 312), 'lrtb'),
    ('status_card.approach', 'stellar-10-00', (21, 21, 261, 252), 'lrtb'),
    ('op_page.expanded', 'crew-00', (1257, 27, 1573, 817), 'lrtb'),
    ('key_bar.seated', 'crew-00', (416, 842, 1183, 873), 'lrtb'),
    ('key_bar.walking', 'player-03', (626, 842, 973, 873), 'lrtb'),
]


def lum(a):
    return a[..., 0] * 0.2126 + a[..., 1] * 0.7152 + a[..., 2] * 0.0722


def snap(L, rect, edges, r=6):
    x0, y0, x1, y1 = rect
    out = list(rect)
    pad = 12
    for e in edges:
        if e in 'lr':
            xc = x0 if e == 'l' else x1
            ys = slice(y0 + pad, y1 - pad)
            sc = [(abs(L[ys, x] - L[ys, x - 1]).mean(), x) for x in range(xc - r, xc + r + 1)]
            out[0 if e == 'l' else 2] = max(sc)[1]
        else:
            yc = y0 if e == 't' else y1
            xs = slice(x0 + pad, x1 - 3 * pad)          # skip the bottom-right / top-left chamfers
            sc = [(abs(L[y, xs] - L[y - 1, xs]).mean(), y) for y in range(yc - r, yc + r + 1)]
            out[1 if e == 't' else 3] = max(sc)[1]
    return out


def main(root, out_path):
    imgs = {}
    for k, rel in SHOTS.items():
        a = np.asarray(Image.open(os.path.join(root, rel)).convert('RGB')).astype(float)
        imgs[k] = a
    res = {'note': 'Measured from real Shipping acceptance screenshots (read only). rectPx = [left, top, right, bottom) in the screenshot; rectSlate = rectPx / (screenshot height / 1080).',
           'shots': {k: {'path': 'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/' + v, 'size': [imgs[k].shape[1], imgs[k].shape[0]]} for k, v in SHOTS.items()},
           'panels': []}
    for name, shot, rough, edges in ROUGH:
        a = imgs[shot]
        s = a.shape[0] / 1080.0
        px = snap(lum(a), rough, edges)
        res['panels'].append({'panel': name, 'shot': shot, 'rectPx': px, 'rectSlate': [round(v / s, 1) for v in px], 'dpi': round(s, 4)})
    # toast: present in crew-01 only (same camera as crew-00); bounding box of the difference in the bottom-centre window
    # (columns / rows with more than 3 changed pixels, so isolated noise pixels do not widen the box)
    d = np.abs(imgs['crew-01'] - imgs['crew-00']).sum(2) > 30
    win = d[760:840, 520:1080]
    xs = np.nonzero(win.sum(0) > 3)[0]
    ys = np.nonzero(win.sum(1) > 3)[0]
    rough = (int(xs.min()) + 520, int(ys.min()) + 760, int(xs.max()) + 521, int(ys.max()) + 761)
    px = snap(lum(imgs['crew-01']), rough, 'lrtb', r=3)
    s = 900 / 1080.0
    res['panels'].append({'panel': 'toast', 'shot': 'crew-01', 'rectPx': px, 'rectSlate': [round(v / s, 1) for v in px], 'dpi': round(s, 4),
                          'method': 'difference crew-01 vs crew-00 (same view, toast only in crew-01)'})
    json.dump(res, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for p in res['panels']:
        print('%-22s %-14s px %-24s slate %s' % (p['panel'], p['shot'], p['rectPx'], p['rectSlate']))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
