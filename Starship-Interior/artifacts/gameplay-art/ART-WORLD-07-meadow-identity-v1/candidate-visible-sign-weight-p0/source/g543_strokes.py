# ART-WORLD-07 candidate-visible-sign-weight-p0 (Claude, MAIN543; MAIN541 method unchanged): per-glyph width and critical stroke pixel budget for the four lines at
# the three fixed 720p first-person views (FOV 76, eye feet + 168). Each line mesh (the built FBX) is rasterised in the sign plane at 0.1 cm / px; the
# line is cut into its characters at the emptiest column near each 1/n boundary (full-width CJK). Per character: ink width; horizontal-stroke
# thickness = median of the short VERTICAL ink runs, vertical-stroke thickness = median of the short HORIZONTAL ink runs (runs shorter than 30% of
# the cap height, i.e. across a stroke, not along it); critical stroke = the thinner of the two. Projection to 720p px per view: vertical sizes x
# foc / distance x cos(vertical angle), horizontal sizes x foc / distance x cos(horizontal angle off the sign normal). Threshold 1.5 px.
# Usage: python g543_strokes.py <build dir> <gate.json> <out json> [<MAIN541 package dir, topology reference>]
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
BUILD, GATE, OUT = sys.argv[1:4]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
jl = lambda p: json.load(open(p, encoding='utf-8-sig')); CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-sign-weight-main543.json')); MT = CT['main']['mount']
C = np.array(MT['centreWorldCm'], float); R = np.array(MT['textRightWorld'], float); U = np.array([0, 0, 1.0]); N = np.array(MT['frontWorld'], float); AX = np.diag([100.0, -100.0, 100.0])
B = jl(os.path.join(BUILD, 'build-report.json')); G = jl(GATE); TH = 1.5; RES = 10.0                                        # MAIN543 acceptance: critical strokes about 1.5 px                      # px per cm in the sign plane
FOC = 640 / math.tan(math.radians(76 / 2)); CAPC = MT['letterCapCm']
REF = sys.argv[4] if len(sys.argv) > 4 else None                                                   # MAIN541 Thin package: topology reference
def line_raster(path):
    doc = K.read(path); g = [o for o in [n for n in doc['top'] if n.name == 'Objects'][0].kids if o.name == 'Geometry'][0]
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); P = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(P < 0, -P - 1, P); Wd = C + V @ AX.T
    uv = np.c_[(Wd - C) @ R, (Wd - C) @ U]; lo = uv.min(0) - 1; hi = uv.max(0) + 1; w, h = int((hi[0] - lo[0]) * RES) + 1, int((hi[1] - lo[1]) * RES) + 1
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
    for t in cor.reshape(-1, 3): d.polygon([((uv[i, 0] - lo[0]) * RES, (hi[1] - uv[i, 1]) * RES) for i in t], fill=255)
    return np.asarray(im) > 127
def runs(a):
    out = []
    for row in a:
        d = np.diff(np.r_[0, row.astype(int), 0]); s = np.nonzero(d == 1)[0]; e = np.nonzero(d == -1)[0]; out += list(e - s)
    return np.array(out, float)
def label(mask):
    """4-connected components (BFS); returns list of (pixel count, row range, col range, touches border)"""
    H, W = mask.shape; seen = np.zeros_like(mask, bool); comps = []
    for r0, c0 in zip(*np.nonzero(mask)):
        if seen[r0, c0]: continue
        st = [(r0, c0)]; seen[r0, c0] = True; n = 0; rmin = rmax = r0; cmin = cmax = c0; edge = False
        while st:
            r, c = st.pop(); n += 1; rmin, rmax, cmin, cmax = min(rmin, r), max(rmax, r), min(cmin, c), max(cmax, c)
            if r in (0, H - 1) or c in (0, W - 1): edge = True
            for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= rr < H and 0 <= cc < W and mask[rr, cc] and not seen[rr, cc]: seen[rr, cc] = True; st.append((rr, cc))
        comps.append((n, (rmin, rmax), (cmin, cmax), edge))
    return comps
def chars_of(ink, text):
    n = len(text); occ = ink.sum(0); x0, x1 = np.nonzero(ink.any(0))[0][[0, -1]]; cuts = [x0]
    for k in range(1, n):
        e = x0 + (x1 - x0) * k / n; a, b = int(e - (x1 - x0) / n * .25), int(e + (x1 - x0) / n * .25); cuts.append(a + int(np.argmin(occ[a:b + 1])))
    cuts.append(x1 + 1); out = []
    for i, ch in enumerate(text):
        sub = ink[:, cuts[i]:cuts[i + 1]]; rs = np.nonzero(sub.any(1))[0]; cs = np.nonzero(sub.any(0))[0]; sub = np.pad(sub[rs[0]:rs[-1] + 1, cs[0]:cs[-1] + 1], 2)
        inkc = [c for c in label(sub) if c[0] >= 4]; holes = [c for c in label(~sub) if not c[3] and c[0] >= 4]                     # ignore single-pixel raster specks
        out.append((ch, sub, len(inkc), [{'areaCm2': round(h[0] / RES ** 2, 2), 'minSideCm': round(min(h[1][1] - h[1][0] + 1, h[2][1] - h[2][0] + 1) / RES, 2)} for h in holes]))
    return out
rows, perline = [], {}
for key, m in B['meshes'].items():
    chars = []
    for ch, sub, ncomp, holes in chars_of(line_raster(os.path.join(BUILD, m['fbx'])), m['text']):
        vr = runs(sub.T); hr = runs(sub); lim = .3 * CAPC * RES
        hs = float(np.median(vr[vr < lim])) / RES if (vr < lim).any() else None; vs = float(np.median(hr[hr < lim])) / RES if (hr < lim).any() else None
        rs = np.nonzero(sub.any(1))[0]; cs = np.nonzero(sub.any(0))[0]
        chars.append({'char': ch, 'inkWidthCm': round((cs[-1] - cs[0] + 1) / RES, 2), 'inkHeightCm': round((rs[-1] - rs[0] + 1) / RES, 2), 'horizontalStrokeCm': round(hs, 2) if hs else None, 'verticalStrokeCm': round(vs, 2) if vs else None,
                      'inkComponents': ncomp, 'counters': holes})
    perline[key] = {'text': m['text'], 'chars': chars}
topo = None
if REF:
    RB = jl(os.path.join(REF, 'data', 'build-report.json')); topo = {'reference': 'MAIN541 candidate-visible-sign-p0 (installed default instance wght 100, Thin)', 'perChar': [], 'sameTopology': True}
    for key, m in RB['meshes'].items():
        refc = chars_of(line_raster(os.path.join(REF, m['fbx'])), m['text'])
        for (ch, _, nc, holes), cur in zip(refc, perline[key]['chars']):
            same = nc == cur['inkComponents'] and len(holes) == len(cur['counters']); topo['sameTopology'] &= same
            topo['perChar'].append({'line': key, 'char': ch, 'thin': {'inkComponents': nc, 'counters': len(holes)}, 'now': {'inkComponents': cur['inkComponents'], 'counters': len(cur['counters'])}, 'same': same})
for v in G['views']:
    eye = np.array(v['eyeWorldCm'], float); d = C - eye; dist = float(np.linalg.norm(d)); dh = np.array([d[0], d[1], 0]); off_h = math.degrees(math.acos(abs(dh @ N) / np.linalg.norm(dh))); el = math.degrees(math.atan2(abs(d[2]), np.linalg.norm(dh)))
    kx = FOC / dist * math.cos(math.radians(off_h)); ky = FOC / dist * math.cos(math.radians(el))
    for key, L in perline.items():
        for c in L['chars']:
            hpx = c['horizontalStrokeCm'] * ky if c['horizontalStrokeCm'] else None; vpx = c['verticalStrokeCm'] * kx if c['verticalStrokeCm'] else None; crit = min(x for x in (hpx, vpx) if x is not None)
            cmin = min((h['minSideCm'] for h in c['counters']), default=None)
            rows.append({'stand': v['stand'], 'distanceM': round(dist / 100, 2), 'offNormalDeg': round(off_h, 1), 'line': key, 'char': c['char'], 'glyphWidthPx': round(c['inkWidthCm'] * kx, 1), 'glyphHeightPx': round(c['inkHeightCm'] * ky, 1),
                         'horizontalStrokePx': round(hpx, 2) if hpx else None, 'verticalStrokePx': round(vpx, 2) if vpx else None, 'criticalStrokePx': round(crit, 2), 'belowThreshold': crit < TH,
                         'smallestCounterPx(lower bound: min side x min scale)': round(cmin * min(kx, ky), 2) if cmin is not None else None})
below = [r for r in rows if r['belowThreshold']]; strokes = [c[k] for L in perline.values() for c in L['chars'] for k in ('horizontalStrokeCm', 'verticalStrokeCm') if c[k]]; worst = min(rows, key=lambda r: r['criticalStrokePx'])
byStand = {v['stand']: {'distanceM': next(r['distanceM'] for r in rows if r['stand'] == v['stand']), 'offNormalDeg': next(r['offNormalDeg'] for r in rows if r['stand'] == v['stand']),
                        'criticalStrokePxMinMax': [min(r['criticalStrokePx'] for r in rows if r['stand'] == v['stand']), max(r['criticalStrokePx'] for r in rows if r['stand'] == v['stand'])],
                        'glyphWidthPxMin': min(r['glyphWidthPx'] for r in rows if r['stand'] == v['stand']), 'below': sorted({r['char'] for r in below if r['stand'] == v['stand']})} for v in G['views']}
res = {'schema': 'g543-strokes/1', 'thresholdPx': TH, 'method': 'sign-plane raster 0.1 cm/px; stroke = median of ink runs shorter than 30% of the cap (across strokes); counters = enclosed background components; 720p FOV 76 first-person (MAIN541 method)',
       'font': B['glyphs']['font'], 'strokeCmRange': [round(min(strokes), 2), round(max(strokes), 2)], 'perLine': perline, 'rows': rows, 'byStand': byStand,
       'belowThreshold': {'count': len(below), 'of': len(rows), 'items': [{k: r[k] for k in ('stand', 'line', 'char', 'criticalStrokePx', 'horizontalStrokePx', 'verticalStrokePx')} for r in below]}, 'worst': worst, 'topologyVsThin': topo}
json.dump(res, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('STROKE cm', res['strokeCmRange'], 'below', len(below), '/', len(rows)); print('WORST', worst)
for s, b in byStand.items(): print(s[:26], b)
if topo: print('TOPOLOGY same as Thin:', topo['sameTopology'], [t for t in topo['perChar'] if not t['same']])
print('COUNTERS min px', min((r['smallestCounterPx(lower bound: min side x min scale)'] for r in rows if r['smallestCounterPx(lower bound: min side x min scale)'] is not None), default=None))
