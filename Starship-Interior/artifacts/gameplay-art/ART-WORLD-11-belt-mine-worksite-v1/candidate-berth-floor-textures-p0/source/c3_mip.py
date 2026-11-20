# MAIN711 berth floor textures (Claude): near-ground mip check. Effective albedo (luminance(linear BC) x AO) of the new whole-pad texture and of
# the installed W10 tile, 2 x 2 box mip chains; at each level a bilinear cross-profile (1 cm steps, +-1.5 m) across one x-line (x 31.582 at
# y 20), one y-line (y 0 at x 45) and the 1.23 m splice strap (x 0 at y 20); for W10 a column seam (x 26) and a row seam (y 12) at the same
# world footprint (level with the nearest texel size). Per profile: minimum relative to the plate, half-depth width, integrated darkness
# (m), bevel maximum, centre offset from the line, number of separate dark minima for the strap.
# Usage: python c3_mip.py <new BC> <new ORM> <W10 BC> <W10 ORM> <build.json> <out json>
import sys, json
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
NB, NO, WB_, WO, BJ, OUT = sys.argv[1:7]
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); Lw = np.array([0.2126, 0.7152, 0.0722])
def eff(b, o): return (lin(np.asarray(Image.open(b).convert('RGB')).astype(float) / 255) @ Lw) * (np.asarray(Image.open(o).convert('RGB')).astype(float)[..., 0] / 255)
AN, AW = eff(NB, NO), eff(WB_, WO)
def chain(a):
    out = [a]
    while out[-1].shape[0] > 4: m = out[-1]; out.append(0.25 * (m[0::2, 0::2] + m[1::2, 0::2] + m[0::2, 1::2] + m[1::2, 1::2]))
    return out
CN, CW = chain(AN), chain(AW)
def bil(img, fx, fy, wrap):
    Hh, Ww = img.shape; x0 = np.floor(fx - .5).astype(int); y0 = np.floor(fy - .5).astype(int); ax = fx - .5 - x0; ay = fy - .5 - y0
    if wrap: X0, X1, Y0, Y1 = x0 % Ww, (x0 + 1) % Ww, y0 % Hh, (y0 + 1) % Hh
    else: X0, X1, Y0, Y1 = [np.clip(v, 0, n - 1) for v, n in ((x0, Ww), (x0 + 1, Ww), (y0, Hh), (y0 + 1, Hh))]
    return img[Y0, X0] * (1 - ax) * (1 - ay) + img[Y0, X1] * ax * (1 - ay) + img[Y1, X0] * (1 - ax) * ay + img[Y1, X1] * ax * ay
t = np.arange(-1.5, 1.5001, 0.01)
def prof_new(lvl, axis, c0, other):
    im = CN[lvl]; n = im.shape[0]
    if axis == 'x': x = c0 + t; y = np.full_like(t, other)
    else: y = c0 + t; x = np.full_like(t, other)
    return bil(im, (x / 140 + .5) * n, (y / 120 + .5) * n, False)
def prof_w10(lvl, axis, c0, other):
    im = CW[lvl]; n = im.shape[0]
    if axis == 'x': x = c0 + t; y = np.full_like(t, other)
    else: y = c0 + t; x = np.full_like(t, other)
    return bil(im, (x + 70) / 24 * n, (y + 60) / 24 * n, True)
def stats(p, mins=False):
    plate = np.median(np.r_[p[:40], p[-40:]]); r = p / plate; i = int(np.argmin(r)); half = (1 + r[i]) / 2; below = np.flatnonzero(r < half)
    s = {'minRel': round(float(r[i]), 3), 'centreOffsetM': round(float(t[i]), 3), 'halfDepthWidthM': round(float((below.max() - below.min() + 1) * 0.01), 3) if len(below) else 0.0,
         'integratedDarknessM': round(float(np.clip(1 - r, 0, None).sum() * 0.01), 4), 'bevelMaxRel': round(float(r.max()), 3)}
    if mins:
        dark = r < (1 + r.min()) / 2; s['separateDarkBands'] = int(np.sum(np.diff(dark.astype(int)) == 1) + (1 if dark[0] else 0))
    return s
SJ = json.load(open(BJ))['snappedJoints']; xl = SJ['bearingX'][3]; yl = SJ['bearingY'][0]
rep = {'texelM': {'new': [140 / 2048, 120 / 2048], 'w10': 24 / 1024}, 'levels': []}
for lv in range(0, 7):
    txn = 140 / 2048 * 2 ** lv; lw_ = int(np.clip(np.round(np.log2(txn / (24 / 1024))), 0, len(CW) - 1))
    rep['levels'].append({'level': lv, 'newTexelXM': round(txn, 4), 'w10LevelSameFootprint': lw_, 'w10TexelM': round(24 / 1024 * 2 ** lw_, 4),
                          'newXLine': stats(prof_new(lv, 'x', xl, 20.0)), 'newYLine': stats(prof_new(lv, 'y', yl, 45.0)), 'newStrap': stats(prof_new(lv, 'x', 0.0, 20.0), True),
                          'w10ColumnSeam': stats(prof_w10(lw_, 'x', 26.0, 15.0)), 'w10RowSeam': stats(prof_w10(lw_, 'y', 12.0, 45.0))})
# first problem: new seam much weaker than W10 at the same footprint, centre shifted > half a new texel, or the strap's two lines merged
first = None
for L_ in rep['levels']:
    for nm, nw, ww in (('xLine', L_['newXLine'], L_['w10ColumnSeam']), ('yLine', L_['newYLine'], L_['w10RowSeam'])):
        if (1 - nw['minRel']) < 0.5 * (1 - ww['minRel']) or abs(nw['centreOffsetM']) > 0.5 * L_['newTexelXM'] + 0.01:
            first = first or {'level': L_['level'], 'what': nm, 'new': nw, 'w10': ww}
    if L_['newStrap']['separateDarkBands'] < 2: first = first or {'level': L_['level'], 'what': 'strap merges into one band', 'strap': L_['newStrap']}
rep['firstProblem'] = first
json.dump(rep, open(OUT, 'w'), indent=1)
for L_ in rep['levels']: print(L_['level'], L_['newTexelXM'], 'new x', L_['newXLine'], '| w10', L_['w10ColumnSeam'], '| strap bands', L_['newStrap']['separateDarkBands'])
print('FIRST', json.dumps(first))
