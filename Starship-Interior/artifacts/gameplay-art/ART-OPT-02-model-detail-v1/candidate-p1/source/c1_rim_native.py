# ART-OPT-02 candidate-p1 (Claude): read-only check of WHERE the bright edge sits beside each strut in Codex's native Review379 frames
# (Automation/Evidence/Review379/visibility/shipping/<720|1080>/baseline.png vs hide-02460.png / hide-01838.png; nothing is written there).
# Pixels that change by > 30 (any channel) when one part is hidden are binned by their signed distance s (px) from the projected strut
# centre line, over 30-60 % of the strut length. Perpendicular = (-uy, ux) of the top -> bottom screen direction, so for both struts
# s < 0 / s > 0 tell the two sides apart (left strut: s < 0 is its upper-right side; right strut: s > 0 is its upper-left side).
# Usage: python c1_rim_native.py <游戏 root> <candidate dir>
import sys, os, json, math
import numpy as np
from PIL import Image
ROOT, C = sys.argv[1:3]
EV = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Review379', 'visibility', 'shipping')
G = json.load(open(os.path.join(C, 'data', 'candidate-geometry.json'), encoding='utf-8')); EYE = np.array([725.0, 0.0, 187.0])
for res, (w, h) in (('1080', (1920, 1080)), ('720', (1280, 720))):
    base = np.asarray(Image.open(os.path.join(EV, res, 'baseline.png')).convert('RGB')).astype(int); f = (w / 2) / math.tan(math.radians(38))
    pr = lambda p: np.array([w / 2 + (p[1] - EYE[1]) / (p[0] - EYE[0]) * f, h / 2 - (p[2] - EYE[2]) / (p[0] - EYE[0]) * f])
    for hide in ('hide-02460', 'hide-01838'):
        diff = np.abs(np.asarray(Image.open(os.path.join(EV, res, hide + '.png')).convert('RGB')).astype(int) - base).max(2) > 30
        ys, xs = np.nonzero(diff); P = np.stack([xs, ys], 1).astype(float)
        for side in ('left', 'right'):
            fr = G['struts'][side]; a, b = pr(np.array(fr['top_ue'])), pr(np.array(fr['bottom_ue'])); L = np.linalg.norm(b - a); u = (b - a) / L; n = np.array([-u[1], u[0]])
            t = (P - a) @ u; s = (P - a) @ n; sel = (t > 0.3 * L) & (t < 0.6 * L) & (np.abs(s) < 60)
            print('C1_RIM %s %s %s changedPx %d s %s..%s' % (res, hide, side, int(sel.sum()), int(np.floor(s[sel].min())) if sel.any() else None, int(np.ceil(s[sel].max())) if sel.any() else None))
