# ART-WORLD-07 candidate-visible-sign-p0, backup (Claude, MAIN541): read-only per-glyph width and critical stroke pixel budget for the four lines at
# the three fixed 720p first-person views (FOV 76, eye feet + 168). Each line mesh (the built FBX) is rasterised in the sign plane at 0.1 cm / px; the
# line is cut into its characters at the emptiest column near each 1/n boundary (full-width CJK). Per character: ink width; horizontal-stroke
# thickness = median of the short VERTICAL ink runs, vertical-stroke thickness = median of the short HORIZONTAL ink runs (runs shorter than 30% of
# the cap height, i.e. across a stroke, not along it); critical stroke = the thinner of the two. Projection to 720p px per view: vertical sizes x
# foc / distance x cos(vertical angle), horizontal sizes x foc / distance x cos(horizontal angle off the sign normal). Threshold 1.5 px.
# Usage: python g541_strokes.py <build dir> <gate.json> <out json>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
BUILD, GATE, OUT = sys.argv[1:4]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
jl = lambda p: json.load(open(p, encoding='utf-8-sig')); CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-visible-greenhouse-sign-main541.json')); MT = CT['main']['mount']
C = np.array(MT['centreWorldCm'], float); R = np.array(MT['textRightWorld'], float); U = np.array([0, 0, 1.0]); N = np.array(MT['frontWorld'], float); AX = np.diag([100.0, -100.0, 100.0])
B = jl(os.path.join(BUILD, 'build-report.json')); G = jl(GATE); TH = CT['backup']['thresholdPx']; RES = 10.0                      # px per cm in the sign plane
FOC = 640 / math.tan(math.radians(76 / 2)); CAPC = MT['letterCapCm']
def line_raster(key):
    doc = K.read(os.path.join(BUILD, B['meshes'][key]['fbx'])); g = [o for o in [n for n in doc['top'] if n.name == 'Objects'][0].kids if o.name == 'Geometry'][0]
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); P = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(P < 0, -P - 1, P); Wd = C + V @ AX.T
    uv = np.c_[(Wd - C) @ R, (Wd - C) @ U]; lo = uv.min(0) - 1; hi = uv.max(0) + 1; w, h = int((hi[0] - lo[0]) * RES) + 1, int((hi[1] - lo[1]) * RES) + 1
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
    for t in cor.reshape(-1, 3): d.polygon([((uv[i, 0] - lo[0]) * RES, (hi[1] - uv[i, 1]) * RES) for i in t], fill=255)
    return np.asarray(im) > 127, lo, hi
def runs(a):
    out = []
    for row in a:
        d = np.diff(np.r_[0, row.astype(int), 0]); s = np.nonzero(d == 1)[0]; e = np.nonzero(d == -1)[0]; out += list(e - s)
    return np.array(out, float)
rows, perline = [], {}
for key, m in B['meshes'].items():
    ink, lo, hi = line_raster(key); text = m['text']; n = len(text); cols = ink.any(0); x0, x1 = np.nonzero(cols)[0][[0, -1]]; occ = ink.sum(0); cuts = [x0]
    for k in range(1, n):
        e = x0 + (x1 - x0) * k / n; a, b = int(e - (x1 - x0) / n * .25), int(e + (x1 - x0) / n * .25); cuts.append(a + int(np.argmin(occ[a:b + 1])))
    cuts.append(x1 + 1); chars = []
    for i, ch in enumerate(text):
        sub = ink[:, cuts[i]:cuts[i + 1]]; cs = np.nonzero(sub.any(0))[0]; rs = np.nonzero(sub.any(1))[0]
        vr = runs(sub.T); hr = runs(sub); lim = .3 * CAPC * RES
        hs = float(np.median(vr[vr < lim])) / RES if (vr < lim).any() else None; vs = float(np.median(hr[hr < lim])) / RES if (hr < lim).any() else None
        gaps = []                                                                                     # white runs bounded by ink on both sides (counters / stroke spacing)
        for arr in (sub, sub.T):
            for row in arr:
                ii = np.nonzero(row)[0]
                if len(ii) < 2: continue
                d = np.diff(ii); gaps += list(d[d > 1] - 1)
        gp = np.array(gaps, float) / RES
        chars.append({'char': ch, 'inkWidthCm': round((cs[-1] - cs[0] + 1) / RES, 2), 'inkHeightCm': round((rs[-1] - rs[0] + 1) / RES, 2), 'horizontalStrokeCm': round(hs, 2) if hs else None, 'verticalStrokeCm': round(vs, 2) if vs else None,
                      'innerGapP5Cm': round(float(np.percentile(gp, 5)), 2) if len(gp) else None})
    perline[key] = {'text': text, 'chars': chars}
for v in G['views']:
    eye = np.array(v['eyeWorldCm'], float); d = C - eye; dist = float(np.linalg.norm(d)); dh = np.array([d[0], d[1], 0]); off_h = math.degrees(math.acos(abs(dh @ N) / np.linalg.norm(dh))); el = math.degrees(math.atan2(abs(d[2]), np.linalg.norm(dh)))
    kx = FOC / dist * math.cos(math.radians(off_h)); ky = FOC / dist * math.cos(math.radians(el))
    for key, L in perline.items():
        for c in L['chars']:
            hpx = c['horizontalStrokeCm'] * ky if c['horizontalStrokeCm'] else None; vpx = c['verticalStrokeCm'] * kx if c['verticalStrokeCm'] else None; crit = min(x for x in (hpx, vpx) if x is not None)
            rows.append({'stand': v['stand'], 'distanceM': round(dist / 100, 2), 'offNormalDeg': round(off_h, 1), 'line': key, 'char': c['char'], 'glyphWidthPx': round(c['inkWidthCm'] * kx, 1), 'glyphHeightPx': round(c['inkHeightCm'] * ky, 1),
                         'horizontalStrokePx': round(hpx, 2) if hpx else None, 'verticalStrokePx': round(vpx, 2) if vpx else None, 'criticalStrokePx': round(crit, 2), 'belowThreshold': crit < TH})
below = [r for r in rows if r['belowThreshold']]
strokes = [c[k] for L in perline.values() for c in L['chars'] for k in ('horizontalStrokeCm', 'verticalStrokeCm') if c[k]]
worst = min(rows, key=lambda r: r['criticalStrokePx']); need = {}
for v in G['views']:
    rv = [r for r in rows if r['stand'] == v['stand']]; w = min(rv, key=lambda r: r['criticalStrokePx']); need[v['stand']] = round(TH / w['criticalStrokePx'], 3)
fac = max(need.values()); thin = min(strokes); pad = (thin * fac - thin) / 2
res = {'schema': 'g541-strokes/1', 'thresholdPx': TH, 'method': 'sign-plane raster 0.1 cm/px; stroke = median of ink runs shorter than 30% of the cap (across strokes); 720p FOV 76 first-person', 'font': B['glyphs']['font'],
       'strokeCmRange': [round(min(strokes), 2), round(max(strokes), 2)], 'perLine': perline, 'rows': rows, 'belowThreshold': {'count': len(below), 'of': len(rows),
       'byStand': {s: sorted({r['char'] for r in below if r['stand'] == s}) for s in {r['stand'] for r in rows}}},
       'worst': worst, 'proposal': {'one minimum weight change': 'thicken the SAME font outlines (no new font, same 36 cm cap, same plaque) by an even outward offset of %.2f cm per side, so the thinnest stroke grows from %.2f cm to %.2f cm (x %.2f) and the worst case %s at %s reaches %.1f px' % (pad, thin, thin * fac, fac, worst['char'], worst['stand'], TH),
       'requiredFactorByStand': need, 'note': 'equivalently a heavier instance of Noto Sans SC if engineering already ships one; the plaque, cap height and copy stay as built. Not applied in this package.'}}
closing = sorted(((c['char'], c['innerGapP5Cm']) for L in perline.values() for c in L['chars'] if c['innerGapP5Cm'] is not None and c['innerGapP5Cm'] - 2 * pad < 1.0), key=lambda t: t[1])
res['proposal']['counterCheck'] = {'offsetPerSideCm': round(pad, 2), 'charsWhose5thPercentileGapWouldDropBelow1cm': closing, 'minGapCm': min(c['innerGapP5Cm'] for L in perline.values() for c in L['chars'] if c['innerGapP5Cm'] is not None),
                                   'reading': 'a gap below ~1 cm after the offset means touching strokes in that glyph; if this list is long, the full x %.2f is not usable and only the nearer stands can be met' % fac}
json.dump(res, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('COUNTERS', res['proposal']['counterCheck'])
print('STROKE cm', res['strokeCmRange'], 'below', len(below), '/', len(rows)); print('WORST', worst); print('NEED', need, 'PROPOSAL', res['proposal']['one minimum weight change'])
for s in G['views']:
    rv = [r for r in rows if r['stand'] == s['stand']]; print(s['stand'][:24], 'glyph w px min', min(r['glyphWidthPx'] for r in rv), 'crit px min/max', min(r['criticalStrokePx'] for r in rv), max(r['criticalStrokePx'] for r in rv))
