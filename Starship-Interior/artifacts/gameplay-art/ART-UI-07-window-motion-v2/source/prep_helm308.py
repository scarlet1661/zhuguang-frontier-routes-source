# ART-UI-07-WINDOW-DRIVE (Claude, MAIN308): the helm readings and the first chase switch for the continuous-drive sample.
#   1. Helm308/helm-fields.json (311 frames, WFUI225::Read / WFFlightGuidance::Readout on the MAIN307 r2 route): paired frame by frame
#      with run.json (speed and berth range must be equal), then the four moments MAIN308 names are checked - X (frame 57: 制动, still
#      moving), the stop (frame 79: 待命 0 m/s, never before), C (frame 105: 进港 / 导航接管中, not in port), docked (frame 310: 已停靠,
#      the approach readings put away). The fields go into run.json as each frame's 'helm'.
#   2. The two independent re-flights (Helm308/review.json, Wayfarer-Preview-308-final, each from the seat): A presses V first at frame
#      6 (正向进港), B at frame 260 (倒车入泊); both look around by the right mouse at 267, V at 270 and 275, Home at 278
#      (WayfarerMotionCapture307.inl, phases 59 and 60). Every photo is checked against its SHA, every frame's flight against run.json.
#      Each photo is kept as captured (installed readings shown) and as a readings-hidden copy made the P0 way (prep_window.py): the
#      tabs, the top-right commands and the docked notice filled from their edges, the seat's instrument screen cleared to its own
#      colour, the chase plate replaced by a blank plate where it stands.
# Usage: python prep_helm308.py <游戏 root> <ART-UI-07-window-motion-v2 dir>
import sys, os, io, json, hashlib, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work'); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); EVD = os.path.join(LAB, 'Automation', 'Evidence', 'Helm308')
INL = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerMotionCapture307.inl')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
RJ = os.path.join(W, 'run.json'); run = json.load(open(RJ, encoding='utf-8')); R = run['frames']
# ---------- 1. the helm fields ----------
HF = os.path.join(EVD, 'helm-fields.json'); hf = json.load(open(HF, encoding='utf-8-sig')); H = hf['frames']
assert hf['route'] == 'MAIN307 r2' and hf['fps'] == 12.5 and len(H) == 311
KEEP = ('mode', 'readout', 'trend', 'range', 'closing', 'travelCaption', 'docked', 'adviceId', 'guideKind')
for n, (h, r) in enumerate(zip(H, R)):
    assert h['frame'] == n and abs(h['seconds'] - n * .08) < 1e-9 and h['speedMps'] == r['v'] and abs(h['rangeM'] - r['d']) < 1e-6 and h['docked'] == r['dock'], n
    r['helm'] = {k: h[k] for k in KEEP}
md = lambda n: H[n]['mode']
moments = {'x': {'frame': 57, 'mode': md(57), 'readout': H[57]['readout'], 'trend': H[57]['trend'], 'range': H[57]['range']},
           'stop': {'frame': 79, 'mode': md(79), 'readout': H[79]['readout'], 'firstStill': next(n for n in range(311) if H[n]['trend'] == '静止')},
           'c': {'frame': 105, 'mode': md(105), 'travelCaption': H[105]['travelCaption'], 'readout': H[105]['readout'], 'range': H[105]['range']},
           'dock': {'frame': 310, 'mode': md(310), 'readout': H[310]['readout'], 'trend': H[310]['trend'], 'closing': H[310]['closing'], 'range': H[310]['range']}}
assert md(56) == '手动' and md(57) == '制动' and H[57]['readout'] == '35 m/s' and H[57]['speedMps'] > 30          # X: braking, still moving
assert all(md(n) != '待命' for n in range(79)) and md(79) == '待命' and H[79]['readout'] == '0 m/s' and all(md(n) == '待命' for n in range(79, 105))
assert md(105) == '进港' and H[105]['travelCaption'] == '导航接管中' and H[105]['range'] == '距港 137 m'               # C: navigation, not in port
assert all(md(n) != '已停靠' and not H[n]['docked'] for n in range(310)) and md(310) == '已停靠' and H[310]['docked'] == 'relay'
assert H[310]['trend'] == H[310]['closing'] == H[310]['range'] == '' and H[310]['readout'] == '—'                    # put away once docked
run['helmSource'] = {'file': os.path.relpath(HF, ROOT).replace('\\', '/'), 'sha256': sha(HF), 'source': hf['source'], 'moments': moments}
json.dump(run, open(RJ, 'w', encoding='utf-8'), ensure_ascii=False)
print('helm', json.dumps(moments, ensure_ascii=False))
# ---------- 2. the re-flights ----------
code = open(INL, encoding='utf-8').read()
for s in ('const int32 FirstReveal=Phase==60?260:6;', 'const bool EarlyReturn=Phase==59&&(Frame==15||Frame==100||Frame==110||Frame==260);',
          'if((Frame==FirstReveal||EarlyReturn||Frame==270||Frame==275)&&!Press(Pilot,EKeys::V))', 'if(Frame==267){Pilot.ApplyLookDelta(11,3,true);',
          'if(Frame==278&&!Press(Pilot,EKeys::Home))'):
    assert s in code, s
rv = json.load(open(os.path.join(EVD, 'review.json'), encoding='utf-8-sig')); assert rv['identicalNavigation'] and rv['manualOrbitPreserved']
FLIGHTS = {'A': {'name': '复飞 A · 正向进港首次按 V', 'first': 6, 'caps': {720: 'switch-final-720', 1080: 'switch-final-1080'}, 'phase': 59, 'V': [6, 15, 100, 110, 260, 270, 275]},
           'B': {'name': '复飞 B · 倒车入泊首次按 V', 'first': 260, 'caps': {720: 'reverse-final-720', 1080: 'reverse-final-1080'}, 'phase': 60, 'V': [260, 270, 275]}}
def inputs(fl, n):
    out = (['V'] if n in FLIGHTS[fl]['V'] else []) + (['右键'] if n == 267 else []) + (['Home'] if n == 278 else []) + (['X'] if n == 57 else []) + (['C'] if n == 105 else [])
    return out
SCREEN = [(428, 802), (1498, 802), (1522, 1080), (385, 1080)]                      # prep_window.py (1080p): the seat's instrument screen
# prep_window.py's boxes, a few px wider: the 308 buttons' shadows reach past the 306 ones
TABS = (22, 14, 518, 88); COMMANDS = {'seat': [(1408, 14, 1900, 86), (1686, 78, 1900, 148)], 'chase': [(1358, 14, 1900, 86)]}
NOTICE = (780, 18, 1140, 88)                                                         # the docked notice between them (frame 310)
S307 = json.load(open(os.path.join(W, 'frames.json'), encoding='utf-8'))['views']['seat']['frames']   # the continuous run's seat (screen empty)
def patch(img, x0, y0, x1, y1, rng):                                                 # prep_window.py: fill a box from its four edges
    L, Rr, T, B = img[y0:y1, x0 - 1], img[y0:y1, x1], img[y0 - 1, x0:x1], img[y1, x0:x1]
    u = ((np.arange(x0, x1) - x0 + 1) / (x1 - x0 + 1))[None, :, None]; t = ((np.arange(y0, y1) - y0 + 1) / (y1 - y0 + 1))[:, None, None]
    Hh = L[:, None, :] * (1 - u) + Rr[:, None, :] * u; V = T[None, :, :] * (1 - t) + B[None, :, :] * t
    edge = np.concatenate([L, Rr, T, B]); grain = rng.normal(0, min(2.5, max(.5, float(np.std(edge - np.median(edge, axis=0))) * .1)), Hh.shape)
    img[y0:y1, x0:x1] = (Hh + V) / 2 + grain
def plate(img, k):
    # the chase plate: its flat fill (about 11-17 / 24-30 / 30-36, green and blue well above red) in the bottom third; the rows where
    # it fills at least half as much as its fullest row, the columns it covers in those rows; widened by its border
    h, w = img.shape[:2]; y0 = int(h * .66); x0 = int(w * .15); sub = img[y0:, x0:int(w * .85)]
    R_, G_, B_ = sub[..., 0], sub[..., 1], sub[..., 2]
    m = (R_ >= 6) & (R_ <= 22) & (G_ >= 19) & (G_ <= 34) & (B_ >= 25) & (B_ <= 42) & (G_ - R_ >= 10) & (B_ - G_ >= 3) & (B_ - G_ <= 10)
    cnt = m.sum(1); full = np.where(cnt >= .5 * cnt.max())[0]; bot = int(full.max()); top = bot; gapr = 0
    for y in range(bot - 1, max(-1, bot - int(160 * k)), -1):                          # up from the bottom while the fill continues (label rows thinner)
        if cnt[y] >= .2 * cnt.max(): top, gapr = y, 0
        else:
            gapr += 1
            if gapr > 3 * k: break
    rows = np.arange(top, bot + 1)
    cols = np.where(m[rows.min():rows.max() + 1].sum(0) >= .25 * (rows.max() - rows.min() + 1))[0]
    assert len(rows) > 20 * k and len(cols) > 100 * k, 'no plate found'
    b = round(4 * k); return [int(x0 + cols.min() - b), int(y0 + rows.min() - b), int(x0 + cols.max() + b + 1), int(min(h, y0 + rows.max() + b + 1))]
def hidden(img, view, res, n):
    k = res / 1080; rng = np.random.default_rng(7); out = img.copy(); info = {'patched': []}
    for b in [TABS] + COMMANDS[view] + ([NOTICE] if n == 310 else []):
        bb = tuple(int(round(v * k)) for v in b); patch(out, *bb, rng); info['patched'].append(bb)
    if view == 'seat':
        # the screen as the continuous run shows it at the same frame (same flight, same seat camera, its screen empty); 1080p scales
        # the 720p pixels up. Outside the screen the two runs differ by 0.6-2.4 levels on average (blinking lights, the screen's glow).
        poly = Image.new('L', (img.shape[1], img.shape[0])); ImageDraw.Draw(poly).polygon([(round(x * k), round(y * k)) for x, y in SCREEN], fill=255)
        pm = np.asarray(poly.filter(ImageFilter.MaxFilter(5))) > 0
        sp = os.path.join(ROOT, *S307[n]['png'].split('/')); assert sha(sp) == S307[n]['pngSha256']
        s = Image.open(sp).convert('RGB'); s = s if res == 720 else s.resize((img.shape[1], img.shape[0]), Image.LANCZOS)
        out[pm] = np.asarray(s, np.float64)[pm]; info['screen'] = [[round(x * k), round(y * k)] for x, y in SCREEN]; info['screenFrom'] = S307[n]['png']
    else:
        x0, y0, x1, y1 = plate(img, k); pim = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(pim)
        d.rectangle((x0, y0, x1, y1), fill=(11, 20, 22), outline=(42, 57, 62), width=max(1, round(k)))      # square: the installed plate's corners stay covered
        out = np.asarray(pim, np.float64); info['blankPlate'] = [x0, y0, x1, y1]
    return np.clip(out, 0, 255).astype(np.uint8), info
REF = {}
for fl, F in FLIGHTS.items():
    REF[fl] = {'name': F['name'], 'first': F['first'], 'V': F['V'], 'photos': []}
    for res, cap in F['caps'].items():
        c = rv['captures'][cap]; d = os.path.join(LAB, *c['directory'].split('/')); st = json.load(open(os.path.join(d, 'status.json'), encoding='utf-8-sig'))
        assert st['passed'] and st['resolution'] == [res * 16 // 9, res] and not st['personalSaveAccessed'] and 'Wayfarer-Preview-308-final' in st['exe'], (cap, st)
        ph = json.load(open(os.path.join(d, 'phase-%d.json' % F['phase']), encoding='utf-8-sig')); rows = ph['presentationMetrics']['images']
        assert ph['passed'] and len(rows) == 311 and not ph['presentationMetrics']['noReadouts']
        for n, (a, b) in enumerate(zip(rows, R)):                                  # the same flight as the continuous run, frame by frame
            assert a['frame'] == n and a['offset'] == [b['X'], 0, b['Z']] and a['speed'] == b['v'] and a['yaw'] == b['yaw'] and a['dock'] == b['dock'], (cap, n)
            hd = a['hud']; assert all(hd[k] == H[n][k] for k in ('mode', 'travelCaption', 'range', 'trend', 'closing', 'readout')), (cap, n, hd)
        views = [a['view'] for a in rows]; seq = [n for n in range(1, 311) if views[n] != views[n - 1]]
        assert views[0] == 'seat' and seq == F['V'], (cap, seq)                    # starts in the seat; V switches exactly where the harness pressed it
        assert views[F['first']] == 'chase' and all(v == 'seat' for v in views[:F['first']])
        man = [n for n in range(311) if rows[n]['manualOrbit']]; assert man == list(range(267, 278)), (cap, man)   # right mouse 267 .. Home 278
        # the angle is kept over V (seat 270-274, chase again at 275); Home (278) drops it and the chase eases back from 279 on
        assert all(rows[n]['orbit'] == rows[267]['orbit'] for n in range(267, 279)) and rows[266]['orbit'] != rows[267]['orbit'] and not rows[278]['manualOrbit'] and rows[281]['orbit'] != rows[278]['orbit']
        photos = {p['frame']: p for p in c['photos']}
        od = os.path.join(W, 'reflight', fl, str(res)); os.makedirs(od, exist_ok=True)
        for n, p in sorted(photos.items()):
            src = os.path.join(d, p['file']); assert sha(src) == p['sha256'], src; assert rows[n]['file'] == p['file'] and rows[n]['view'] == p['view']
            img = np.asarray(Image.open(src).convert('RGB'), np.float64); assert img.shape[:2] == (res, res * 16 // 9)
            hid, info = hidden(img, p['view'], res, n); hp = os.path.join(od, 'f%04d-hidden.png' % n); Image.fromarray(hid).save(hp)
            enc = {}
            for var, arr in (('orig', np.clip(img, 0, 255).astype(np.uint8)), ('hidden', hid)):
                buf = io.BytesIO(); Image.fromarray(arr).save(buf, 'WEBP', quality=92, method=5); open(os.path.join(od, 'f%04d-%s.webp' % (n, var)), 'wb').write(buf.getvalue())
                enc[var] = hashlib.sha256(buf.getvalue()).hexdigest()
            e = next((q for q in REF[fl]['photos'] if q['n'] == n), None)
            if e is None:
                e = {'n': n, 'view': p['view'], 'inputs': inputs(fl, n), 'manualOrbit': rows[n]['manualOrbit'], 'hud': rows[n]['hud'], 'res': {}}; REF[fl]['photos'].append(e)
            assert e['view'] == p['view']
            e['res'][res] = {'png': os.path.relpath(src, ROOT).replace('\\', '/'), 'pngSha256': p['sha256'], 'hiddenPng': os.path.relpath(hp, ROOT).replace('\\', '/'),
                             'hiddenSha256': sha(hp), 'webpSha256': enc, 'hiding': info, 'capture': cap}
    REF[fl]['photos'].sort(key=lambda e: e['n'])
    # inputs between one photo and the next (V presses the photos do not land on)
    for i, e in enumerate(REF[fl]['photos']):
        lo = REF[fl]['photos'][i - 1]['n'] + 1 if i else 1
        e['since'] = [[m, k] for m in range(lo, e['n']) for k in inputs(fl, m)]
    print(fl, [(e['n'], e['view'], e['inputs']) for e in REF[fl]['photos']])
json.dump({'review': os.path.relpath(os.path.join(EVD, 'review.json'), ROOT).replace('\\', '/'), 'reviewSha256': sha(os.path.join(EVD, 'review.json')),
           'firstSwitch': rv['firstSwitch'], 'flights': REF}, open(os.path.join(W, 'reflight.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
