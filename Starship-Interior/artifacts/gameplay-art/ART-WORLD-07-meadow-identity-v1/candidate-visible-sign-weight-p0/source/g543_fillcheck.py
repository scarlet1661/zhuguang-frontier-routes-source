# ART-WORLD-07 candidate-visible-sign-weight-p0 (Claude, MAIN543): independent check that the Blender fill equals the font's NON-ZERO winding fill
# (TrueType rule; the variable font's strokes are separate overlapping contours). Reference: scanline non-zero raster of the instanced contours;
# test: raster of the Blender triangles. Both at 1/RES em per pixel, sampled at pixel centres. Reports per line the pixel mismatch both ways.
# Usage: python g543_fillcheck.py <var json> <fill json> <tag> <out json>
import sys, json
import numpy as np
from PIL import Image, ImageDraw
VJ, FJ, TAG, OUT = sys.argv[1:5]; V = json.load(open(VJ, encoding='utf-8')); Fl = json.load(open(FJ, encoding='utf-8'))['lines'][TAG]; UP = float(V['font']['upem']); RES = 400
LINES = {'Title': '三号温室', 'Shortage': '等待泵件', 'Restoring': '配件安装中', 'Recovered': '生产已恢复'}; res = {}
for key, text in LINES.items():
    width = sum(V['glyphs'][ch]['advance'] for ch in text); x0 = -width / 2.0; E = []
    for ch in text:
        for con in V['glyphs'][ch]['contours']:
            P = np.array(con, float); P[:, 0] += x0; P /= UP; Q = np.roll(P, -1, 0); E.append(np.c_[P, Q])
        x0 += V['glyphs'][ch]['advance']
    E = np.concatenate(E); lo = np.array([-width / 2 / UP - .05, -0.25]); hi = np.array([width / 2 / UP + .05, 1.0]); Wp, Hp = int((hi[0] - lo[0]) * RES), int((hi[1] - lo[1]) * RES)
    ref = np.zeros((Hp, Wp), bool); xs = lo[0] + (np.arange(Wp) + .5) / RES
    for r in range(Hp):
        y = hi[1] - (r + .5) / RES; y0, y1 = E[:, 1], E[:, 3]; m = ((y0 <= y) & (y1 > y)) | ((y1 <= y) & (y0 > y))
        if not m.any(): continue
        e = E[m]; xc = e[:, 0] + (y - e[:, 1]) / (e[:, 3] - e[:, 1]) * (e[:, 2] - e[:, 0]); w = np.where(e[:, 3] > e[:, 1], 1, -1)
        o = np.argsort(xc); xc, w = xc[o], w[o]; cw = np.cumsum(w); idx = np.searchsorted(xc, xs, side='right'); win = np.where(idx > 0, cw[np.maximum(idx - 1, 0)], 0); ref[r] = win != 0
    im = Image.new('L', (Wp, Hp), 0); d = ImageDraw.Draw(im); L = Fl[key]; Vt = np.array(L['verts'])[:, :2]
    for t in L['tris']: d.polygon([((Vt[i, 0] - lo[0]) * RES - .5, (hi[1] - Vt[i, 1]) * RES - .5) for i in t], fill=255)
    tst = np.asarray(im) > 127
    res[key] = {'refPx': int(ref.sum()), 'meshPx': int(tst.sum()), 'missingPx(ref not mesh)': int((ref & ~tst).sum()), 'extraPx(mesh not ref)': int((tst & ~ref).sum()),
                'mismatchFraction': round(float((ref ^ tst).sum()) / max(1, int(ref.sum())), 5)}
    Image.fromarray(np.dstack([(ref & ~tst) * 255, tst * 160, (tst & ~ref) * 255]).astype(np.uint8)).save(OUT.replace('.json', '_%s.png' % key))
json.dump({'tag': TAG, 'pxPerEm': RES, 'lines': res}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1); print(TAG, json.dumps(res))
