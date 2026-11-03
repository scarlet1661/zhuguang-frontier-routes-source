# ART-COMBAT-08 MAIN333 (Claude): unannotated player frames of the conflict moments (cf_render.py), 720p and 1080p. Uses the helpers of
# rv_compose.py (staging-p0 source, copied unchanged next to this file; they are ART-COMBAT-06 dp_compose.py's): seat window rebuilt from the
# real seat capture with the same star field turned to branch D's heading, drill card, console figures; the enemy in the window gets
# ART-COMBAT-06's in-window threat bracket (dp_compose.py bracket(), copied below), astern it gets the arrow. Chase frames lay the render over
# the same stars and draw the installed GP007 corner marker (WayfarerInterceptor317.inl: 65 x 65 widget px of 19 x 4 bars, linear
# (1, .075, .028), 0.66 x width / 1920 per widget px, pivot .4 of the 96 px draw height).
# Usage: python cf_compose.py <游戏 root> <staging-p0 work dir> <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageFilter
ROOT, P0W, W = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__)); RVC = os.path.join(HERE, 'rv_compose.py')
_argv = sys.argv; sys.argv = [RVC, ROOT, P0W]; ns = {'__name__': 'rv_compose_helpers', '__file__': RVC}
exec(compile(open(RVC, encoding='utf-8').read().split('# ================================================================= compose')[0], RVC, 'exec'), ns)
sys.argv = _argv; globals().update({k: v for k, v in ns.items() if not k.startswith('__')}); ROOT, P0W, W = sys.argv[1:4]   # the helpers' W is staging-p0's
SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8')); CF = json.load(open(os.path.join(W, 'data', 'conflict.json'), encoding='utf-8'))
P0B = json.load(open(os.path.join(P0W, 'data', 'beacons.json'), encoding='utf-8')); CH = P0B['cameras']['chase']
run, info = {}, {}


def check(k, ok, val=None):
    run[k] = bool(ok); info[k] = val


def sampD(t):
    return min(SIM['samples']['D'], key=lambda s: abs(s['t'] - t))


def bracket(A, s, cx, cy, lines):
    """ART-COMBAT-06 dp_compose.py: the seat threat bracket around a contact in the window"""
    hb = 25 * s; L = 13 * s; t = 4 * s
    for sx in (-1, 1):
        for sy in (-1, 1):
            X, Y = cx + sx * hb, cy + sy * hb
            poly(A, [(X, Y), (X - sx * L, Y), (X - sx * L, Y - sy * t), (X - sx * t, Y - sy * t), (X - sx * t, Y - sy * L), (X, Y - sy * L)], BRK['rgb'])
    return [paste_text(A, ln, 'Regular', BRK['labelPx1080'] * s, BRK['label'], cx, cy + hb + 3 * s + i * 21 * s, 'mt') for i, ln in enumerate(lines)]


def contact_marker(A, width, cx, cy):
    """installed ContactMarker frame: corners of 19 x 4 widget px on a 65 x 65 box, top-centred in the 160 x 96 widget pivoted at (.5, .4)"""
    k = 0.66 * width / 1920.0; h = 32.5 * k; cy = cy - (38.4 - 32.5) * k; red = (255, 77, 46); boxes = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            X, Y = cx + sx * h, cy + sy * h
            for w_, h_ in ((19, 4), (4, 19)):
                x0, x1 = sorted((X, X - sx * w_ * k)); y0, y1 = sorted((Y, Y - sy * h_ * k)); poly(A, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], red)
    return (cx - h, cy - h, cx + h, cy + h)


os.makedirs(os.path.join(W, 'player'), exist_ok=True)
OUT = {'generator': 'cf_compose.py (helpers: rv_compose.py / dp_compose.py)', 'images': {}}
for r, g in SIZES.items():
    s = g['s']; path = os.path.join(LAB, *g['base'].split('/')); capture = np.asarray(Image.open(path).convert('RGB')).astype(float); base = capture.copy()
    if 'residue' in g:
        x0, y0, x1, y1 = g['residue']; wts = (np.arange(x0, x1) - (x0 - 1)) / (x1 - x0 + 1)
        base[y0:y1, x0:x1] = capture[y0:y1, x0 - 1][:, None] * (1 - wts[None, :, None]) + capture[y0:y1, x1][:, None] * wts[None, :, None]
    sky = sky_mask(g); bg = np.asarray(Image.fromarray(base.astype(np.uint8)).filter(ImageFilter.MedianFilter(9))).astype(float)
    looks, starmask = real_stars(base, bg, sky, g); clean = base.copy(); kill = starmask & sky; clean[kill] = bg[kill]
    if r == '1080':
        probe = np.random.default_rng(1).normal(size=(20000, 3)); probe /= np.linalg.norm(probe, axis=1)[:, None]
        fx = [(q[0] > 0.05) and abs(1228.74 * q[1] / q[0]) < 956 and abs(1228.74 * q[2] / q[0]) < 536 and sky[int(540 - 1228.74 * q[2] / q[0]), int(960 + 1228.74 * q[1] / q[0])] for q in probe]
        NSTAR = int(round(len(looks) / max(1e-3, np.mean(fx)))); LOOKS = looks
    rng = np.random.default_rng(318); dirs = rng.normal(size=(NSTAR, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]; lk = [LOOKS[i % len(LOOKS)] for i in range(NSTAR)]
    fit = fit_digits(capture, g)
    for key, label, t, variants in CF['moments']:
        sm = sampD(t); R = rotm(sm['yaw'], sm['pitch']); status, cmds = hud_state(sm); out = outputs(sm); lim = limit(sm)
        gp = R.T @ (np.array(sm['rp']) - np.array(sm['hp'])) * 100.0; rng_m = sm['range']; opening = float((np.array(sm['hv']) - np.array(sm['rv'])) @ ((np.array(sm['hp']) - np.array(sm['rp'])) / rng_m))
        lines = ['%.1f km' % (rng_m / 1000.0), '%s %.0f m/s' % ('拉开' if opening >= 0 else '逼近', abs(opening))]
        E, nstars = seat_stars(g, R, dirs, lk, sky); window = 255 - (255 - clean) * (255 - np.clip(E * sky[..., None], 0, 255)) / 255
        space = chase_space(g['size'], CH, R, dirs, lk)
        for var in variants:
            # ---------------- seat
            fr = CF['frames']['seat-%s-%s-%s.png' % (key, var, r)]; prem, al = layer(os.path.join(W, 'renders', 'seat-%s-%s-%s.png' % (key, var, r)))
            m = sky[..., None]; A = window * (1 - al * m) + prem * m
            cb = card(A, s, status, cmds); console(A, s, g, fit, sm['speed'], lim, out)
            xy, z = C.project(C.cam_seated(), gp, g['size']); gx, gy = xy[0]
            if z[0] > 0 and 0 <= gx < g['size'][0] and 0 <= gy < g['skyBottom'] and sky[int(gy), int(gx)]: mk = ('bracket', gx, gy); bracket(A, s, gx, gy, lines)
            else:
                brg = abs(math.degrees(math.atan2(gp[1], gp[0]))); mk = ('behind', max(1290.0, 1240 + 600 * math.sin(math.radians(brg))) * s, g['skyBottom'] - 40 * s); behind_arrow(A, s, mk[1], mk[2], lines)
            img = np.clip(np.round(A), 0, 255).astype(np.uint8); name = 'seat-%s-%s-%s.png' % (key, var, r); Image.fromarray(img).save(os.path.join(W, 'player', name))
            def vis_seat(L):
                x, y = L['lampPx'][:2]; inside = L['lampPx'][2] > 0 and 0 <= x < g['size'][0] and 0 <= y < g['size'][1]
                return {'side': L['side'], 'xy': [x, y], 'inSky': bool(inside and sky[int(y), int(x)]), 'underCard': bool(inside and cb[0] <= x <= cb[2] and cb[1] <= y <= cb[3]),
                        'lod': L['lod'], 'intensity': L['shownIntensity']}
            OUT['images'][name] = {'view': 'seat', 'moment': key, 'variant': var, 'size': r, 't': sm['t'], 'yaw': sm['yaw'], 'status': status, 'commands': cmds, 'speed': sm['speed'],
                                   'zoneM': fr['zoneDistanceM'], 'marker': [mk[0], float(mk[1]), float(mk[2])], 'labels': lines, 'card': list(cb),
                                   'zone': [vis_seat(L) for L in fr['lamps']], 'lanes': [vis_seat(L) for L in fr['lanes']], 'enemyM': fr['enemyDistM']}
            # ---------------- chase (k3 is a seat-only moment)
            if 'chase-%s-%s-%s.png' % (key, var, r) not in CF['frames']: continue
            fr = CF['frames']['chase-%s-%s-%s.png' % (key, var, r)]; prem, al = layer(os.path.join(W, 'renders', 'chase-%s-%s-%s.png' % (key, var, r)))
            A = prem + space * (1 - al); ex, ey, ez = fr['enemyPx']; mbox = None
            if ez > 0 and 0 <= ex < g['size'][0] and 0 <= ey < g['size'][1]: mbox = contact_marker(A, g['size'][0], ex, ey)
            img = np.clip(np.round(A), 0, 255).astype(np.uint8); name = 'chase-%s-%s-%s.png' % (key, var, r); Image.fromarray(img).save(os.path.join(W, 'player', name))
            inf = lambda L: L['lampPx'][2] > 0 and 0 <= L['lampPx'][0] < g['size'][0] and 0 <= L['lampPx'][1] < g['size'][1]
            OUT['images'][name] = {'view': 'chase', 'moment': key, 'variant': var, 'size': r, 't': sm['t'], 'zoneM': fr['zoneDistanceM'], 'enemyM': fr['enemyDistM'],
                                   'marker': list(mbox) if mbox else None,
                                   'zone': [{'side': L['side'], 'xy': L['lampPx'][:2], 'inFrame': inf(L), 'intensity': L['shownIntensity']} for L in fr['lamps']],
                                   'lanes': [{'side': L['side'], 'xy': L['lampPx'][:2], 'inFrame': inf(L), 'intensity': L['shownIntensity']} for L in fr['lanes']]}
        print(r, key, sm['t'], 'yaw %.1f' % sm['yaw'], status, cmds, 'speed %.1f' % sm['speed'], 'enemy', mk[0])
    # ---------------- MAIN334 independent diagnostic composition (diag.json): real branch-A instant + diagnostic lanes ahead and GP007 ahead-right
    DGJ = json.load(open(os.path.join(W, 'data', 'diag.json'), encoding='utf-8')); e = DGJ['diagnostic']['enemy']
    sm = samp(DGJ['diagnostic']['t']); R = rotm(sm['yaw'], sm['pitch']); status, cmds = hud_state(sm); out = outputs(sm); lim = limit(sm)
    fr = DGJ['frames']['seat-diag-C-%s.png' % r]; pe = np.array(fr['enemyLocalCm']) / 100.0; h = math.radians(e['headingDeg'])
    ve = e['speedMs'] * np.array([math.cos(h), math.sin(h), 0.0]); vh = R.T @ np.array(sm['hv']); rng_m = float(np.linalg.norm(pe)); opening = float((vh - ve) @ (-pe / rng_m))
    lines = ['%.1f km' % (rng_m / 1000.0), '%s %.0f m/s' % ('拉开' if opening >= 0 else '逼近', abs(opening))]
    E, nstars = seat_stars(g, R, dirs, lk, sky); window = 255 - (255 - clean) * (255 - np.clip(E * sky[..., None], 0, 255)) / 255
    prem, al = layer(os.path.join(W, 'renders', 'seat-diag-C-%s.png' % r)); m = sky[..., None]; A = window * (1 - al * m) + prem * m
    cb = card(A, s, status, cmds); console(A, s, g, fit, sm['speed'], lim, out)
    xy, z = C.project(C.cam_seated(), np.array(fr['enemyLocalCm']), g['size']); gx, gy = xy[0]; assert z[0] > 0 and sky[int(gy), int(gx)], 'diagnostic GP007 in the window'
    bracket(A, s, gx, gy, lines); mk = ('bracket', float(gx), float(gy))
    name = 'seat-diag-C-%s.png' % r; Image.fromarray(np.clip(np.round(A), 0, 255).astype(np.uint8)).save(os.path.join(W, 'player', name))
    vs = lambda L: (lambda x, y: {'side': L['side'], 'xy': [x, y], 'inSky': bool(L['lampPx'][2] > 0 and 0 <= x < g['size'][0] and 0 <= y < g['size'][1] and sky[int(y), int(x)]),
                                  'underCard': bool(cb[0] <= x <= cb[2] and cb[1] <= y <= cb[3]), 'lod': L['lod'], 'intensity': L['shownIntensity']})(*L['lampPx'][:2])
    OUT['images'][name] = {'view': 'seat', 'moment': 'diag', 'variant': 'C', 'size': r, 't': sm['t'], 'status': status, 'commands': cmds, 'speed': sm['speed'], 'zoneM': fr['zoneDistanceM'],
                           'marker': list(mk), 'labels': lines, 'card': list(cb), 'zone': [vs(L) for L in fr['lamps']], 'lanes': [vs(L) for L in fr['lanes']], 'enemyM': fr['enemyDistM'],
                           'diagnostic': True}
    fr = DGJ['frames']['chase-diag-C-%s.png' % r]; prem, al = layer(os.path.join(W, 'renders', 'chase-diag-C-%s.png' % r))
    A = prem + chase_space(g['size'], CH, R, dirs, lk) * (1 - al); ex, ey, ez = fr['enemyPx']; mbox = contact_marker(A, g['size'][0], ex, ey)
    name = 'chase-diag-C-%s.png' % r; Image.fromarray(np.clip(np.round(A), 0, 255).astype(np.uint8)).save(os.path.join(W, 'player', name))
    inf = lambda L: L['lampPx'][2] > 0 and 0 <= L['lampPx'][0] < g['size'][0] and 0 <= L['lampPx'][1] < g['size'][1]
    OUT['images'][name] = {'view': 'chase', 'moment': 'diag', 'variant': 'C', 'size': r, 't': sm['t'], 'zoneM': fr['zoneDistanceM'], 'enemyM': fr['enemyDistM'], 'marker': list(mbox),
                           'zone': [{'side': L['side'], 'xy': L['lampPx'][:2], 'inFrame': inf(L), 'intensity': L['shownIntensity']} for L in fr['lamps']],
                           'lanes': [{'side': L['side'], 'xy': L['lampPx'][:2], 'inFrame': inf(L), 'intensity': L['shownIntensity']} for L in fr['lanes']], 'diagnostic': True}
    print(r, 'diag', sm['t'], status, cmds, lines)
# ================================================================= checks
I = OUT['images']; im = lambda v, k, var, r='1080': I['%s-%s-%s-%s.png' % (v, k, var, r)]
for r in SIZES:
    check('K1 seat %s: no rendezvous lamp in the window, >= 2 lane lamps and the GP007 bracket in it' % r, not any(z['inSky'] for z in im('seat', 'k1', 'C', r)['zone'])
          and sum(l['inSky'] for l in im('seat', 'k1', 'C', r)['lanes']) >= 2 and im('seat', 'k1', 'C', r)['marker'][0] == 'bracket')
    check('K1 chase %s: no rendezvous lamp in frame, >= 2 lane lamps and the GP007 marker' % r, not any(z['inFrame'] for z in im('chase', 'k1', 'C', r)['zone'])
          and sum(l['inFrame'] for l in im('chase', 'k1', 'C', r)['lanes']) >= 2 and im('chase', 'k1', 'C', r)['marker'] is not None)
    for var in ('A', 'C', 'C2'):
        n = 2 if var == 'A' else 3
        check('K2 seat %s %s: all %d rendezvous lamps and >= 2 lane lamps in the window, clear of the card; GP007 astern' % (var, r, n),
              sum(z['inSky'] and not z['underCard'] for z in im('seat', 'k2', var, r)['zone']) == n and sum(l['inSky'] for l in im('seat', 'k2', var, r)['lanes']) >= 2
              and im('seat', 'k2', var, r)['marker'][0] == 'behind')
        check('K2 chase %s %s: all %d rendezvous lamps and >= 2 lane lamps in frame; GP007 out of frame' % (var, r, n),
              sum(z['inFrame'] for z in im('chase', 'k2', var, r)['zone']) == n and sum(l['inFrame'] for l in im('chase', 'k2', var, r)['lanes']) >= 2 and im('chase', 'k2', var, r)['marker'] is None)
    for var in ('A', 'C', 'C2'):
        n = 2 if var == 'A' else 3
        check('K3 seat %s %s: all %d rendezvous lamps clear of the pillars and the card, lane gate 14 in the window, GP007 astern' % (var, r, n),
              sum(z['inSky'] and not z['underCard'] for z in im('seat', 'k3', var, r)['zone']) == n and sum(l['inSky'] for l in im('seat', 'k3', var, r)['lanes']) >= 2
              and im('seat', 'k3', var, r)['marker'][0] == 'behind')
for v, k, var in [(v, k, var) for v in ('seat', 'chase') for k, var in (('k1', 'C'), ('k2', 'A'), ('k2', 'C'), ('k2', 'C2'))] + [('seat', 'k3', var) for var in ('A', 'C', 'C2')]:
    if True:
        key = 'inSky' if v == 'seat' else 'inFrame'
        a = np.array([z['xy'] for z in im(v, k, var, '720')['zone'] + im(v, k, var, '720')['lanes']]); b = np.array([z['xy'] for z in im(v, k, var, '1080')['zone'] + im(v, k, var, '1080')['lanes']]) * 2 / 3
        vis = np.array([z[key] for z in im(v, k, var, '1080')['zone'] + im(v, k, var, '1080')['lanes']])
        check('720p lamps at 2/3 of 1080p %s %s %s' % (v, k, var), np.abs(a[vis] - b[vis]).max() <= 1.0, float(np.abs(a[vis] - b[vis]).max()))
for r in SIZES:                                                              # the diagnostic composition: all three kinds in one view, nothing overlapping
    sd, cd_ = im('seat', 'diag', 'C', r), im('chase', 'diag', 'C', r)
    x0, y0 = sd['marker'][1] - 25 * (1 if r == '1080' else 2 / 3), sd['marker'][2] - 25 * (1 if r == '1080' else 2 / 3); x1, y1 = 2 * sd['marker'][1] - x0, 2 * sd['marker'][2] - y0
    check('diagnostic seat %s: 3 rendezvous lamps and >= 4 lane lamps in the window clear of the card, GP007 bracket in the window apart from every lamp' % r,
          sum(z['inSky'] and not z['underCard'] for z in sd['zone']) == 3 and sum(l['inSky'] and not l['underCard'] for l in sd['lanes']) >= 4
          and not any(x0 - 8 <= p['xy'][0] <= x1 + 8 and y0 - 8 <= p['xy'][1] <= y1 + 8 for p in sd['zone'] + sd['lanes']))
    bx0, by0, bx1, by1 = cd_['marker']
    check('diagnostic chase %s: 3 rendezvous lamps, >= 4 lane lamps and the GP007 marker in frame, marker apart from every lamp' % r,
          sum(z['inFrame'] for z in cd_['zone']) == 3 and sum(l['inFrame'] for l in cd_['lanes']) >= 4
          and not any(bx0 - 8 <= p['xy'][0] <= bx1 + 8 and by0 - 8 <= p['xy'][1] <= by1 + 8 for p in cd_['zone'] + cd_['lanes']))
L8 = lambda n: np.asarray(Image.open(os.path.join(W, 'player', n)).convert('RGB'), np.int16)
for r in SIZES:                                                              # A and C differ only around the rendezvous lamps
    d = np.abs(L8('seat-k2-A-%s.png' % r) - L8('seat-k2-C-%s.png' % r)).max(axis=2); yy, xx = np.mgrid[0:d.shape[0], 0:d.shape[1]]; near = np.zeros_like(d, bool)
    for z in im('seat', 'k2', 'C', r)['zone']: near |= np.hypot(xx - z['xy'][0], yy - z['xy'][1]) <= (60 if r == '1080' else 40)
    check('seat K2 %s: A and C differ only within reach of the rendezvous lamps (elsewhere <= 8 / 255 render noise)' % r, int(d[~near].max()) <= 8,
          {'maxBeyond': int(d[~near].max()), 'pxBeyondOver2': int((d[~near] > 2).sum())})
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'info': info}
json.dump(OUT, open(os.path.join(W, 'data', 'compose-conflict.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
json.dump(res, open(os.path.join(W, 'cf-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('CF_COMPOSE checks', len(run), 'passed', res['passed'], [(k, info[k]) for k, v in run.items() if not v])
