# ART-UI-09-ROUTE-HELM (Claude): checks the player views against their real frames and the plan, writes work/helm-check.json.
#   - only the window lights, the label, the progress box and (m3 / m4) the readout differ from the real frame; struts, console hood,
#     HUD tabs and the rest of the card are pixel-equal;
#   - the window reads the segment: m1 teal lane up to a small amber gate ahead, m2 the gate passing with nothing lit inside it, m3
#     nothing, m4 the gate passing with the teal lane inside it again;
#   - the card: label colour per segment, the box fill ends where the plan puts the ship and is amber inside the zone, the readout
#     shows what the installed formula gives (m1 / m2 untouched real digits, m3 / m4 real glyphs copied unchanged);
#   - no HUD notification is added; 720p text stays readable (label >= 12 px).
# Usage: python rh_check.py <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image
ROOT, W = sys.argv[1:3]
G = json.load(open(os.path.join(W, 'geometry.json'), encoding='utf-8')); S = json.load(open(os.path.join(W, 'scene.json'), encoding='utf-8'))
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
run = {}; errors = []
def check(k, ok, info=None):
    run[k] = bool(ok)
    if not ok: errors.append(k + (' ' + json.dumps(info, ensure_ascii=False, default=str)[:600] if info is not None else ''))
hue = lambda d: (d[..., 0] > d[..., 2] + 25) & (d[..., 0] > 30), lambda d: (d[..., 1] > d[..., 0] + 25) & (d[..., 2] > d[..., 0] + 15)
amber_of, teal_of = hue
for r, g in G['sizes'].items():
    s = g['scale']; Wd, Ht = g['size']; vx, vy = g['window']['vp']
    sky = np.asarray(Image.open(os.path.join(W, g['window']['skyMask'])).convert('L')) > 0
    yy, xx = np.mgrid[0:Ht, 0:Wd]; rad = np.hypot(xx - vx, yy - vy)
    L, B, Dg = g['label'], g['bar'], g['digits']
    box = lambda rc: (xx >= rc[0]) & (xx < rc[2]) & (yy >= rc[1]) & (yy < rc[3])
    barbox = (xx >= math.floor(B['left']) - 1) & (xx < math.ceil(B['right']) + 2) & (yy >= B['rows'][0]) & (yy < B['rows'][1])
    near_sky = np.zeros_like(sky)   # the feathered edge of the sky mask (one pixel) may carry light too
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2): near_sky |= np.roll(np.roll(sky, dy, 0), dx, 1)
    for m in G['moments']:
        name = '%s-%s.png' % (m['id'], r); P = np.asarray(Image.open(os.path.join(W, 'player', name)).convert('RGB')).astype(int)
        base = np.asarray(Image.open(os.path.join(LAB, *g['run'].split('/'), m['base'] + '.png')).convert('RGB')).astype(int)
        d = P - base; changed = np.abs(d).max(axis=2) > 0
        allowed = near_sky | box(L['erase']) | barbox | (box(Dg['erase']) if m['readout'] != 'real' else False)
        check('onlyPlannedRegionsChange:' + name, not (changed & ~allowed).any(), int((changed & ~allowed).sum()))
        # nothing drawn on the struts, the hood or the HUD tabs (outside the mask and its 2-px feather)
        check('framePartsUntouched:' + name, not (changed & ~near_sky & (yy < g['window']['skyBottom'])).any())
        # window reading
        lit = (np.abs(d).max(axis=2) > 2) & near_sky; amb = lit & amber_of(np.clip(d, 0, None)); tea = lit & teal_of(np.clip(d, 0, None))
        f = g['window']['focal']; gate = m['window']['gate']; teal = m['window']['teal']
        if m['id'] == 'm3':
            check('m3WindowIsTheRealFrame:' + r, not lit.any(), int(lit.sum()))
        else:
            rg = f * S['scene']['gate']['radius'] / gate
            check('gateAtItsRadius:' + name, amb.sum() > 40 * s and np.percentile(rad[amb], 50) == np.percentile(rad[amb], 50) and abs(np.median(rad[amb]) - rg) < max(8 * s, .12 * rg),
                  {'median': float(np.median(rad[amb])) if amb.any() else None, 'planned': rg})
        if m['id'] == 'm1':   # the lane runs up to the gate and stops there
            rg = f * S['scene']['gate']['radius'] / gate
            check('m1LaneEndsAtGate', tea.sum() > 300 * s and rad[tea].min() > f * S['scene']['rails']['x'] / gate - 6 * s, float(rad[tea].min()) if tea.any() else None)
        if m['id'] == 'm2':   # inside the passing gate nothing is lit (the lamps' streaks and glow reach about 100 px inward)
            rg = f * S['scene']['gate']['radius'] / gate
            check('m2DarkInsideGate', not tea.any() and not (lit & (rad < .75 * rg)).any(), int((lit & (rad < .75 * rg)).sum()))
        if m['id'] == 'm4':   # the teal lane is back inside the gate
            rg = f * S['scene']['gate']['radius'] / gate
            check('m4LaneInsideGate', tea.sum() > 300 * s and rad[tea].max() < rg - 20 * s and rad[tea].min() < 40 * s, [float(rad[tea].max()), float(rad[tea].min())] if tea.any() else None)
        # card: label colour per segment
        lr = P[L['erase'][1]:L['erase'][3], L['erase'][0]:L['erase'][2]].reshape(-1, 3); ink = lr[(lr - np.array(g['bg'])).max(axis=1) > 60]
        want_amber = m['zone'] == 'wild'; is_amber = len(ink) > 0 and np.median(ink[:, 0] - ink[:, 2]) > 80
        check('labelColour:' + name, len(ink) > 80 * s * s and is_amber == want_amber, {'amber': bool(is_amber), 'n': len(ink)})
        info = S['images'][name]; li = info['labelInk']; n_chars = len(S['scene']['labels'][m['zone']])
        check('labelWidth:' + name, abs((li[1] - li[0] + 1) - n_chars * L['font']['px'] * .98) < 4 * s, li)
        # card: the box
        yc = (B['rows'][0] + B['rows'][1]) // 2; row = P[yc].astype(float)
        filled = [x for x in range(int(B['left']), int(B['right']) + 1) if row[x].sum() > 380]   # fills: teal ~626, amber ~507; tracks, gaps <= 220
        fe = filled[-1] + 1 if filled else None   # the fill covers [left, fe)
        planned = B['left'] + m['progress'] * (B['right'] - B['left'])
        gaps = [x for x in range(filled[0], filled[-1] + 1) if x not in filled] if filled else []
        check('fillEndsAtShip:' + name, fe is not None and abs(fe - planned) <= 1.5, {'measured': fe, 'planned': planned, 'gapsInFill': gaps})
        xe, xx_ = info['zoneEntryX'], info['zoneExitX']
        zone_cols = row[int(math.ceil(xe + 2)):int(math.floor(xx_ - 2))]
        check('zoneSegmentAmber:' + name, len(zone_cols) > 20 * s and ((zone_cols[:, 0] - zone_cols[:, 2]) > 40).all())
        pat_cols = np.concatenate([row[int(B['left']) + 2:int(math.floor(xe - 2))], row[int(math.ceil(xx_ + 2)):int(B['right']) - 1]])
        check('patrolSegmentsTeal:' + name, ((pat_cols[:, 2] > pat_cols[:, 0])).all())
        # card: the readout
        if m['readout'] == 'real':
            check('realReadoutUntouched:' + name, not (changed & box(Dg['erase'])).any())
        else:   # each glyph's ink is the donor's pixels unchanged (where the two glyphs' anti-aliasing meets, the lighter one)
            lay = []
            for key in m['readout']:
                gl = Dg['glyphs'][key]; x0, y0, x1, y1 = gl['rect']; dx = -Dg['advance'] if key.endswith('L') and gl['cell'] == 1 else 0
                src = np.asarray(Image.open(os.path.join(LAB, *g['run'].split('/'), gl['frame'] + '.png')).convert('RGB')).astype(int)
                full = np.zeros((Ht, Wd, 3), int); full[y0:y1, x0 + dx:x1 + dx] = src[y0:y1, x0:x1]
                lay.append((full, np.abs(full - np.array(g['bg'])).max(axis=2) > 20))
            ok = True
            for i, (full, ink) in enumerate(lay):
                own = ink & ~lay[1 - i][1]
                ok &= bool(own.sum() > 400 * s * s) and bool(np.array_equal(P[own], full[own]))
            both = lay[0][1] & lay[1][1]
            ok &= bool(np.array_equal(P[both], np.maximum(lay[0][0], lay[1][0])[both]))
            check('readoutFromRealGlyphs:' + name, ok, {'overlapPx': int(both.sum())})
        check('formulaShowsReadout:' + name, math.ceil(G['planDuration'] * (1 - m['progress']) - 1e-9) == m['shows'])
    if r == '720':
        check('labelFloor720', g['label']['font']['px'] >= 12, g['label']['font']['px'])
# both sizes show the same moments the same way: the box positions agree after scaling
for m in G['moments']:
    a, b = S['images']['%s-1080.png' % m['id']], S['images']['%s-720.png' % m['id']]
    pa = (a['fillEndX'] - G['sizes']['1080']['bar']['left']) / (G['sizes']['1080']['bar']['right'] - G['sizes']['1080']['bar']['left'])
    pb = (b['fillEndX'] - G['sizes']['720']['bar']['left']) / (G['sizes']['720']['bar']['right'] - G['sizes']['720']['bar']['left'])
    check('sizesAgree:' + m['id'], abs(pa - pb) < 1e-6)
res = {'checks': len(run), 'passed': all(run.values()) and not errors, 'errors': errors, 'run': run}
json.dump(res, open(os.path.join(W, 'helm-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RH_CHECK checks', res['checks'], 'passed', res['passed']); [print(' ', e) for e in errors]
