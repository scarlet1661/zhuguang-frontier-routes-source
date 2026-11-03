# ART-UI-09-ROUTE-HELM (Claude): 选路后的驾驶投影 - from the seat, the player reads entering and leaving the no-man's-land on the
# crossing route (启明港 → 远望站, 穿越无人区, the 方案 of ART-UI-09-route-choice-v1/staging-p0) from the window and the helm card.
# This script reads and measures everything the frames are built from and records it in work/geometry.json:
#   real frames   MAIN314 Shipping client, seat view in quantum cruise (flight274 runs, 720p and 1080p, same flight per size):
#                 28-01-on (至进近点 46 秒, cruise start) and 28-02-on (44 秒, steady cruise); 28-02-off (FX hidden) for the window mask;
#                 29-01 / 29-03 / 29-06 (same flight) only as donors of real readout glyphs.
#   helm card     WayfarerInstrument225.h:133 draws 至进近点 约 / N 秒 / 全程 / the progress box; Progress = Elapsed / Duration.
#                 Measured here: the 全程 label (ink box, font fit), the progress box rows and ends, the digit cells.
#   window        the seat camera of ART-UI-07-window-motion-v1 (level, focal 1228.74 px at 1080p, centred), the struts and the console
#                 hood from the FX-hidden frame, the HUD tab boxes.
# Implemented: the frames, the readouts 46 / 44, the card layout, the quantum timing. Design candidates: the zone segment and its
# boundaries, the zone label, the segmented box, the beacons and the boundary lamps, the composed readouts 35 / 26.
# Usage: python rh_prep.py <游戏 root> <work dir>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
FONT = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts', 'NotoSansSC.ttf')
SOURCE = {}
def need(key, rel, s):
    t = open(lab(rel), encoding='utf-8').read(); assert s in t, (key, s); SOURCE[key] = [rel, t[:t.index(s)].count('\n') + 1]; return t
# ---------- rules ----------
C = 'Docs/ArtContracts/货运分级与航区-main317.md'
need('contractSegments', C, '每段记录进入与离开的实际距离边界、执法覆盖、可遇目标及安全脱离距离。')
need('contractNoQuantumSpawn', C, '禁在泊位、装卸区或量子巡航中直接生成敌船。')
need('contractRoute', C, '每条有向航路由巡逻覆盖区、无人区和进近段构成')
need('contractApproachMeet', C, '首版使用每条已勘定航线的进近边界作为相遇点。')
need('contractScheme', C, '两条备选航路实施前，只在设计比较图中标明“方案”，不能做成当前客户端中可选择的动作。')
need('instrumentCard', SRC + 'WayfarerInstrument225.h', 'Text(300,104,TEXT("全程"),28,Dim,188);Box(300,146,188,14,Rule);Box(300,146,188*S.Progress,14,Teal);')
need('instrumentEta', SRC + 'WayfarerInstrument225.h', 'Text(20,164,FString::Printf(TEXT("%.0f 秒"),S.Eta),96,Main,270);')
need('etaProgress', SRC + 'WayfarerInterface225.cpp', 'R.Eta=FMath::Max(0.,FMath::CeilToDouble(P.Duration()-S0.Elapsed));R.Progress=FMath::Clamp(S0.Elapsed/FMath::Max(.001,P.Duration()),0.,1.);')
need('copyWhole', SRC + 'WayfarerInterfaceCopy233.inl', '{TEXT("pfd.progress.whole"),TEXT("全程")},')
# ---------- the chosen route (route-choice 方案) and today's quantum segment ----------
RC = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-09-route-choice-v1', 'staging-p0')
rcd = json.load(open(os.path.join(RC, 'routes.json'), encoding='utf-8'))
wild = next(r for r in rcd['routes'] if r['id'] == 'wild')
assert wild['name'] == '穿越无人区' and wild['seconds'] == 34 and wild['status']['time'] == 'implemented' and rcd['previewData']['quantumLegs'] == 2
PV = rcd['previewData']
cams = json.load(open(os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-07-window-motion-v1', 'staging-p0', 'cameras.json'), encoding='utf-8'))
F1080 = cams['seat']['focal1080']; assert cams['seat']['pitchRad'] == 0
# ---------- the real frames ----------
EV = 'Automation/Evidence/ShippingAcceptance/'
RUN = {'1080': '20261102-190525-flight274-1080-33a9d6cc', '720': '20261102-175855-flight274-720-745a49b9'}
SIZE = {'1080': (1920, 1080), '720': (1280, 720)}
def meta(r, name):
    for ph in ('28', '29'):
        D = json.load(open(lab(EV + RUN[r] + '/phase-%s.json' % ph), encoding='utf-8'))
        for im in D['presentationMetrics']['images']:
            if im['file'] == name + '.png':
                assert D['presentationMetrics']['actualPackagedClient'] and not D['presentationMetrics']['personalSaveAccessed']
                return im
    raise KeyError(name)
load = lambda r, n: np.asarray(Image.open(lab(EV + RUN[r] + '/' + n + '.png')).convert('RGB')).astype(np.int16)
def runs(mask_cols):
    c = np.nonzero(mask_cols)[0]; out = []
    if not len(c): return out
    s0 = p = c[0]
    for v in c[1:]:
        if v > p + 1: out.append([int(s0), int(p)]); s0 = v
        p = v
    out.append([int(s0), int(p)]); return out
G = {'source': SOURCE, 'route': {'name': wild['name'], 'seconds': wild['seconds'], 'previewData': PV}, 'focal1080': F1080, 'sizes': {}}
FILES = {}
for r in ('1080', '720'):
    s = 1.0 if r == '1080' else 2 / 3; Wd, Ht = SIZE[r]
    frames = {}
    for n in ('flight-28-01-on', 'flight-28-02-on', 'flight-28-02-off', 'flight-29-01-on', 'flight-29-03-on', 'flight-29-06-on'):
        m = meta(r, n); A = load(r, n); assert A.shape == (Ht, Wd, 3), (r, n)
        assert m['view'] == 'cockpit' and m['lookYaw'] == 0, (r, n)
        frames[n] = A; FILES[EV + RUN[r] + '/' + n + '.png'] = sha(lab(EV + RUN[r] + '/' + n + '.png'))
        if n.startswith('flight-28'): assert m['phase'] == 'cruise' and m['hud']['alert'] == '' and m['hud']['next'] == '', (r, n)   # bases: no HUD alert
    for n in ('flight-29-01-on', 'flight-29-03-on', 'flight-29-06-on'):   # donors: the same card in the same place (至进近点 约 label equal)
        y0, y1, x0, x1 = round(898 * (1 if r == '1080' else 2 / 3)), round(933 * (1 if r == '1080' else 2 / 3)), round(425 * (1 if r == '1080' else 2 / 3)), round(595 * (1 if r == '1080' else 2 / 3))
        assert np.abs(frames[n][y0:y1, x0:x1] - frames['flight-28-02-on'][y0:y1, x0:x1]).max() <= 6, ('donor card moved', r, n)
    A = frames['flight-28-02-on']; bg = np.array([1, 13, 20])
    # --- the 全程 label: ink box and the font that reproduces it ---
    lx0, lx1, ly0, ly1 = round(724 * s), round(800 * s), round(895 * s), round(936 * s)
    crop = A[ly0:ly1, lx0:lx1].astype(float); g = (crop - bg).sum(axis=2)
    fg = np.percentile(crop.reshape(-1, 3)[g.reshape(-1) > g.max() * .5], 95, axis=0); alpha = np.clip(g / (fg - bg).sum(), 0, 1)
    ys, xs = np.nonzero(alpha > .35); ink = [int(xs.min() + lx0), int(ys.min() + ly0), int(xs.max() + lx0), int(ys.max() + ly0)]
    best = None; SS = 4
    for wt in (400, 500, 600):
        for size in np.arange(round(27 * s * 10), round(32 * s * 10) + 1) / 10:
            fz = ImageFont.truetype(FONT, int(round(size * SS))); fz.set_variation_by_axes([wt]); bb = fz.getbbox('全程')
            im = Image.new('L', ((lx1 - lx0) * SS, (ly1 - ly0) * SS), 0)
            ImageDraw.Draw(im).text(((ink[0] - lx0) * SS - bb[0], (ink[1] - ly0) * SS - bb[1]), '全程', fill=255, font=fz)
            e = np.abs(np.asarray(im.resize((lx1 - lx0, ly1 - ly0), Image.BOX)) / 255 - alpha).mean()
            if best is None or e < best[0]: best = (float(e), wt, float(size))
    assert best[0] < .13 and best[1] == 500, best
    # erase box: only the label's ink inside, card background on its border
    er = [ink[0] - round(5 * s), ink[1] - round(4 * s), ink[0] + round(150 * s), ink[3] + round(4 * s)]
    ring = np.concatenate([A[er[1], er[0]:er[2]], A[er[3], er[0]:er[2]], A[er[1]:er[3], er[0]], A[er[1]:er[3], er[2]]])
    assert np.abs(ring - bg).max() <= 6, ('label erase border', r)
    # --- the progress box: rows, ends, per-row colours of fill and track (28-02: fill left of ~811, track right of it) ---
    bx = round(900 * s); col = A[:, bx]; rows = [y for y in range(round(950 * s), round(995 * s)) if np.abs(col[y] - bg).max() > 3]
    by0, by1 = rows[0], rows[-1] + 1
    fx = round(760 * s); fill_rows = A[by0:by1, fx].tolist(); track_rows = A[by0:by1, bx].tolist()
    yc = (by0 + by1) // 2
    def ends(B):
        row = B[yc, :, 0].astype(float); left = None
        for x in range(round(700 * s), round(760 * s)):
            if row[x] > 100: left = x - (row[x - 1] - 1) / (row[x] - 1); break   # column x-1 is covered on its right part only
        fill_c = float(np.median(row[round(745 * s):round(770 * s)])); track_c = 31.5
        for x in range(round(760 * s), round(960 * s)):
            if row[x] < fill_c - 4:
                fe = x + (row[x] - track_c) / (fill_c - track_c); break
        for x in range(round(900 * s), round(960 * s)):
            if row[x] < 25: re = x + (row[x] - 1.5) / (track_c - 1.5); break
        return left, fe, re
    fills = {}
    for n, eta in (('flight-28-01-on', 46), ('flight-28-02-on', 44), ('flight-29-03-on', 20)):
        l, fe, re = ends(frames[n]); fills[n] = {'eta': eta, 'fillEnd': fe, 'left': l, 'right': re}
    x_l = float(np.mean([v['left'] for v in fills.values()])); x_r = float(np.mean([v['right'] for v in fills.values()]))
    for v in fills.values():
        assert abs(v['left'] - x_l) < .15 and abs(v['right'] - x_r) < .15
        v['progress'] = (v['fillEnd'] - x_l) / (x_r - x_l)
    # the plan duration D: every frame shows ceil(D - Elapsed) = eta, Elapsed = D * progress  ->  eta - 1 < D (1 - p) <= eta
    lo = max((v['eta'] - 1) / (1 - v['progress']) for v in fills.values()); hi = min(v['eta'] / (1 - v['progress']) for v in fills.values())
    assert lo < hi, ('no plan duration fits the readouts', lo, hi)
    # --- digit cells of the 96 px readout (two tabular digits, then 秒) ---
    ws = (A[round(925 * s):round(1045 * s)].min(axis=2) > 150)
    rr = runs(ws[:, round(400 * s):round(700 * s)].any(axis=0)); rr = [[a + round(400 * s), b + round(400 * s)] for a, b in rr]
    assert len(rr) == 3, rr
    # the anti-aliased ink reaches well past the white core (the 4's bar ends ~10 px right of it), so the boxes use a low threshold
    y0d = ink[3] + 2; soft = np.abs(A[y0d:round(1050 * s)] - bg).max(axis=2) > 20
    sr = [[a + round(400 * s), b + round(400 * s)] for a, b in runs(soft[:, round(400 * s):round(700 * s)].any(axis=0))]
    hz = [v for v in sr if v[0] <= rr[1][1] and v[1] >= rr[0][0]]; mi = next(v for v in sr if v[0] <= rr[2][0] <= v[1] + 1)
    dy = np.nonzero(soft[:, hz[0][0]:hz[-1][1] + 1].any(axis=1))[0] + y0d
    dig = [hz[0][0], int(dy.min()), hz[-1][1], int(dy.max())]
    der = [dig[0] - round(5 * s), max(ink[3] + 2, dig[1] - round(3 * s)), (dig[2] + mi[0]) // 2, dig[3] + round(5 * s)]
    ring = np.concatenate([A[der[1], der[0]:der[2]], A[der[3], der[0]:der[2]], A[der[1]:der[3], der[0]], A[der[1]:der[3], der[2]]])
    assert np.abs(ring - bg).max() <= 6, ('digit erase border', r, der, np.abs(ring - bg).max())
    shift = None   # the tabular advance between the two digit cells, measured on 44 (28-02)
    gl = A[der[1]:der[3]].mean(axis=2)
    a0, a1 = rr[0]; errs = {sh: float(np.abs(gl[:, a0 - 3:a1 + 4] - gl[:, a0 - 3 + sh:a1 + 4 + sh]).mean()) for sh in range(round(57 * s), round(64 * s))}
    shift = min(errs, key=errs.get)
    cut = (rr[0][1] + rr[1][0] + 1) // 2   # column between the two cells
    def glyph(n, cell):
        B = frames[n]; x0, x1 = (der[0], cut) if cell == 0 else (cut, der[2])
        assert np.abs(B[der[1]:der[3], cut] - bg).max() <= 6, ('cells touch', n)
        return {'frame': n, 'cell': cell, 'rect': [x0, der[1], x1, der[3]]}
    G['sizes'][r] = {
        'scale': s, 'size': [Wd, Ht], 'run': EV + RUN[r], 'bg': bg.tolist(),
        'label': {'ink': ink, 'erase': er, 'fg': [round(v, 1) for v in fg.tolist()], 'font': {'weight': best[1], 'px': best[2], 'fitError': round(best[0], 4)}},
        'bar': {'rows': [by0, by1], 'left': x_l, 'right': x_r, 'fillRows': fill_rows, 'trackRows': track_rows, 'fills': fills, 'durationRange': [lo, hi]},
        'digits': {'ink': dig, 'erase': der, 'cut': cut, 'advance': shift, 'advanceErrors': errs,
                   'glyphs': {'3L': glyph('flight-29-01-on', 1), '5R': glyph('flight-29-06-on', 1), '2L': glyph('flight-29-03-on', 0), '6R': glyph('flight-28-01-on', 1)}},
    }
    # --- window: struts (FX-hidden frame), console hood, HUD tab boxes ---
    off = frames['flight-28-02-off'].astype(float).mean(axis=2)
    bottom = round(704 * s)
    edges = {'L': [], 'R': []}
    for y in range(round(120 * s), bottom):
        for side, guess in (('L', (41 + .787 * (y / s - 300)) * s + 25 * s), ('R', (1823 - .73 * (y / s - 300)) * s)):
            x0 = int(max(0, guess - 70 * s)); x1 = int(min(Wd, guess + 70 * s))
            rs = [[a + x0, b + x0] for a, b in runs(off[y, x0:x1] > 55) if b - a >= 12 * s]
            if len(rs) == 1 and rs[0][0] > 0 and rs[0][1] < Wd - 1: edges[side].append((y, rs[0][0], rs[0][1]))
    struts = {}
    for side, e in edges.items():
        e = np.array(e, float); assert len(e) > 200 * s, (side, len(e))
        fit = lambda c: np.polyfit(e[:, 0], e[:, c], 1)
        a, b = fit(1), fit(2); res = max(np.abs(np.polyval(a, e[:, 0]) - e[:, 1]).max(), np.abs(np.polyval(b, e[:, 0]) - e[:, 2]).max())
        assert res < 3 * s + 1.5, (side, res)
        struts[side] = {'inner' if side == 'R' else 'outer': None, 'leftEdge': a.tolist(), 'rightEdge': b.tolist(), 'fitResidualPx': float(res)}
    hud = [[round(26 * s), round(18 * s), round(502 * s), round(78 * s)], [round(1418 * s), round(18 * s), round(1894 * s), round(78 * s)]]
    for x0, y0, x1, y1 in hud:   # the tabs are inside, sky around them
        assert off[y0 - 4 if y0 >= 4 else 0, (x0 + x1) // 2] < 120
    yy, xx = np.mgrid[0:Ht, 0:Wd]; sky = yy < bottom
    pad = 1.5 * s   # the fitted edges are within 0.7 px; compose feathers the mask by one more pixel
    for side, st in struts.items():
        xl = np.polyval(st['leftEdge'], yy) - pad; xr = np.polyval(st['rightEdge'], yy) + pad
        sky &= ~((xx >= xl) & (xx <= xr))
    for x0, y0, x1, y1 in hud: sky &= ~((xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1))
    # the strut feet near the hood are wider than the fitted bars: keep a margin above the hood corners
    for side, st in struts.items():
        xc = np.polyval(st['leftEdge'], bottom) if side == 'L' else np.polyval(st['rightEdge'], bottom)
        sky &= ~((np.abs(xx - xc) < 14 * s) & (yy > bottom - 14 * s))
    Image.fromarray((sky * 255).astype(np.uint8)).save(os.path.join(W, 'sky-%s.png' % r))
    G['sizes'][r]['window'] = {'vp': [960 * s, 540 * s], 'focal': F1080 * s, 'skyBottom': bottom, 'struts': struts, 'hud': hud, 'skyMask': 'sky-%s.png' % r}
    print(r, 'label', ink, 'font', best, '| bar', by0, by1, round(x_l, 2), round(x_r, 2), 'D in', round(lo, 2), round(hi, 2),
          {k: round(v['fillEnd'], 2) for k, v in fills.items()}, '| digits', dig, 'advance', shift, round(errs[shift], 2), '| struts', {k: round(v['fitResidualPx'], 2) for k, v in struts.items()})
# the plan duration common to both sizes, and the moments (display seconds; elapsed = D - remaining)
lo = max(G['sizes'][r]['bar']['durationRange'][0] for r in G['sizes']); hi = min(G['sizes'][r]['bar']['durationRange'][1] for r in G['sizes'])
assert lo < hi; D = round((lo + hi) / 2, 3)
# m1 and m2 are the real frames: their progress is what the frame shows (mean of the two sizes); m3 / m4 show 35 / 26 at remaining 34.5 / 25.5
pr = lambda n: float(np.mean([G['sizes'][r]['bar']['fills'][n]['progress'] for r in G['sizes']]))
entry = pr('flight-28-02-on'); exitp = 1 - 25.5 / D
MOMENTS = [
    {'id': 'm1', 'name': '巡逻航段', 'base': 'flight-28-01-on', 'shows': 46, 'progress': pr('flight-28-01-on'), 'zone': 'patrol', 'readout': 'real',
     'window': {'teal': [25, 700], 'gate': 700}},
    {'id': 'm2', 'name': '进入无人区', 'base': 'flight-28-02-on', 'shows': 44, 'progress': entry, 'zone': 'wild', 'readout': 'real',
     'window': {'teal': None, 'gate': 70}},
    {'id': 'm3', 'name': '无人区中', 'base': 'flight-28-02-on', 'shows': 35, 'progress': 1 - 34.5 / D, 'zone': 'wild', 'readout': ['3L', '5R'],
     'window': {'teal': None, 'gate': None}},
    {'id': 'm4', 'name': '离开无人区', 'base': 'flight-28-02-on', 'shows': 26, 'progress': exitp, 'zone': 'patrol', 'readout': ['2L', '6R'],
     'window': {'teal': [80, 2400], 'gate': 70}}]
for m in MOMENTS:   # every readout is what the installed formula would show at that progress
    assert math.ceil(D * (1 - m['progress']) - 1e-9) == m['shows'], (m['id'], D * (1 - m['progress']))
G.update({'planDuration': D, 'planDurationRange': [lo, hi], 'zone': {'entryProgress': entry, 'exitProgress': exitp, 'entryShows': 44, 'exitShows': 26},
          'moments': MOMENTS, 'files': FILES,
          'routeChoice': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-UI-09-route-choice-v1/staging-p0/routes.json', 'sha256': sha(os.path.join(RC, 'routes.json')),
                          'sumsSha256': sha(os.path.join(RC, 'SHA256SUMS.txt'))},
          'sourceSha256': {rel: sha(lab(rel)) for rel in sorted({v[0] for v in SOURCE.values()})}})
json.dump(G, open(os.path.join(W, 'geometry.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RH_PREP D', D, 'range', round(lo, 3), round(hi, 3), 'entry', round(entry, 4), 'exit', round(exitp, 4), 'sources', len(SOURCE))
