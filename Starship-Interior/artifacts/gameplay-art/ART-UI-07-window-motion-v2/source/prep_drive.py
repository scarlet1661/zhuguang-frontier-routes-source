# ART-UI-07-WINDOW-DRIVE (Claude, MAIN307): 偏航 -> 回正 -> 刹停 -> 导航接管入泊, the window alone, from the Flight307/r2 run.
# Reads the seat and the new chase capture that Flight307/r2/window-review.json points at (311 client frames each, 720p, frame n at
# n x 0.08 s, readings hidden by the client), checks that both are the same flight, and writes:
#   work/run.json            per frame: pose, speed, flags, the port's pixel in each view, the input the harness gave on that frame
#                            (WayfarerMotionCapture307.inl), the measured events
#   work/frames/<view>/NNNN.webp   the playback frames (the client PNG re-encoded, nothing re-rendered) and frames.json (both SHAs, PSNR)
#   work/measure.json        frames 3 -> 9 (one heading): the near right beacon, the port and the stars measured in the client frames;
#                            the stop (frames 79 -> 104): how still the picture is
# Usage: python prep_drive.py <游戏 root> <ART-UI-07-window-motion-v2 dir>
import sys, os, io, json, glob, math, hashlib
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work')
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
REVIEW = os.path.join(LAB, 'Automation', 'Evidence', 'Flight307', 'r2', 'window-review.json')
INL = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerMotionCapture307.inl')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rv = json.load(open(REVIEW, encoding='utf-8-sig'))
assert rv['framesPerView'] == 311 and rv['fps'] == 12.5 and rv['identicalFlight'] and rv['identicalChaseEye'], rv
VIEWS = ('seat', 'chase')
src = {}
for v in VIEWS:
    d = os.path.join(LAB, *rv['files'][v].split('/'))
    ph = glob.glob(os.path.join(d, 'phase-*.json')); assert len(ph) == 1, ph
    st = json.load(open(os.path.join(d, 'status.json'), encoding='utf-8-sig'))
    assert st['passed'] and st['resolution'] == [1280, 720] and not st['personalSaveAccessed'] and st['sha256'] == rv['exeSHA256'], st
    js = json.load(open(ph[0], encoding='utf-8-sig')); pm = js['presentationMetrics']
    assert js['passed'] and pm['passed'] and pm['noReadouts'] and pm['actualPackagedClient'] and pm['fps'] == 12.5
    src[v] = dict(dir=d, phase=ph[0], images=pm['images'])
S, C = src['seat']['images'], src['chase']['images']
assert len(S) == len(C) == 311
FL = ('offset', 'speed', 'yaw', 'auto', 'align', 'dock', 't', 'file')
for n, (a, b) in enumerate(zip(S, C)):
    assert a['frame'] == b['frame'] == n and abs(a['t'] - n * .08) < 1e-9, n
    assert all(a[k] == b[k] for k in FL), ('views differ', n)              # one flight, two cameras
# ---------- the input the harness gave (WayfarerMotionCapture307.inl): frames 10-26 yaw (+1 until 19) at 45 % throttle, 27-56 the
# analog yaw back toward the centreline, X before frame 57, C before frame 105; each frame is two 0.04 s steps ----------
code = open(INL, encoding='utf-8').read()
for s in ('if(Frame==57&&!Press(Pilot,EKeys::X))', 'if(Frame==105&&(F.Speed!=0', 'if(Frame>=10&&Frame<27)Axes={Frame<20?1.f:0.f,0,.45f};',
          'if(Frame>=27&&Frame<57){', 'for(int Step=0;Frame&&Step<2;++Step){', 'R.Simulate(.04f,Axes);'):
    assert s in code, s
wrap = lambda a: math.atan2(math.sin(a), math.cos(a))
def inputs(n):
    if 10 <= n < 27: return {'yaw': 1.0 if n < 20 else 0.0, 'thr': .45, 'key': None}
    if 27 <= n < 57: return {'yaw': round(wrap(S[n]['yaw'] - S[n - 1]['yaw']) / (.65 * .08), 4), 'thr': None, 'key': None}   # mean of the two steps
    return {'yaw': None, 'thr': None, 'key': 'X' if n == 57 else 'C' if n == 105 else None}
# yaw +1 is a left turn (the port moves right on screen) - A; the yaw rate of a full axis is .65 rad/s
assert all(abs(wrap(S[n]['yaw'] - S[n - 1]['yaw']) - .052) < 1e-4 for n in range(10, 20)) and S[10]['port']['x'] > S[9]['port']['x']
assert all(abs(wrap(S[n]['yaw'] - S[n - 1]['yaw'])) < 1e-6 for n in range(1, 10)) and all(abs(wrap(S[n]['yaw'] - S[n - 1]['yaw'])) < 1e-6 for n in range(20, 27))
run = []
for n, f in enumerate(S):
    X, Z = f['offset'][0], f['offset'][2]; d = math.hypot(X, Z)
    run.append({'n': n, 't': round(n * .08, 2), 'X': X, 'Z': Z, 'd': d, 'v': f['speed'], 'yaw': f['yaw'], 'auto': f['auto'], 'align': f['align'], 'dock': f['dock'],
                # where the berth is from the nose, right positive (the P0 convention); none when the ship sits on it
                'brg': (math.degrees(wrap(f['yaw'] - math.atan2(X, Z))) if d >= 1 else None),
                'port': {v: (src[v]['images'][n]['port'] if src[v]['images'][n]['port']['front'] else None) for v in VIEWS},
                'in': inputs(n)})
# ---------- the events, found in the data (not assumed) ----------
first = lambda cond, lo=0: next(n for n in range(lo, 311) if cond(run[n]))
ev = {'yaw': first(lambda r: r['in']['yaw']), 'back': first(lambda r: r['in']['yaw'] is not None and r['in']['yaw'] < 0),
      'x': first(lambda r: r['in']['key'] == 'X'), 'stop': first(lambda r: r['v'] == 0 and not r['dock']),
      'c': first(lambda r: r['in']['key'] == 'C'), 'align': first(lambda r: r['align']), 'dock': first(lambda r: bool(r['dock']))}
assert ev == {'yaw': 10, 'back': 27, 'x': 57, 'stop': 79, 'c': 105, 'align': 127, 'dock': 310}, ev
assert run[56]['v'] > run[57]['v'] > 0 and run[57]['v'] > 30 and not run[57]['dock']                       # X: braking starts, not stopped
assert all(r['v'] == 0 and not r['auto'] and not r['dock'] for r in run[79:105]) and run[100]['v'] == 0   # held outside the port
assert run[105]['auto'] and not run[105]['dock'] and run[105]['d'] > 130                                   # C: navigation, not in port
assert all(not r['dock'] for r in run[:310]) and run[310]['dock'] == 'relay' and run[310]['d'] == 0
# ---------- playback frames: the client PNG, re-encoded once to WebP (q 92) so 622 frames fit one page ----------
man = {'quality': 92, 'views': {}}
FJ = os.path.join(W, 'frames.json')
if os.path.exists(FJ):                                   # encoded before: keep the files if every PNG and WebP still matches its SHA
    old = json.load(open(FJ, encoding='utf-8'))
    if old['quality'] == 92 and all(sha(os.path.join(ROOT, *r['png'].split('/'))) == r['pngSha256'] and sha(os.path.join(W, 'frames', v, '%04d.webp' % r['n'])) == r['webpSha256']
                                    for v in VIEWS for r in old['views'][v]['frames']):
        man = old; print('frames: reused', FJ)
for v in VIEWS:
    if v in man['views']: continue
    od = os.path.join(W, 'frames', v); os.makedirs(od, exist_ok=True); rows = []
    for n in range(311):
        p = os.path.join(src[v]['dir'], 'window-%04d.png' % n); im = Image.open(p); a = np.asarray(im)
        assert im.size == (1280, 720) and (a.shape[2] == 3 or a[..., 3].min() == 255), (v, n)
        rgb = im.convert('RGB'); buf = io.BytesIO(); rgb.save(buf, 'WEBP', quality=92, method=5); b = buf.getvalue()
        open(os.path.join(od, '%04d.webp' % n), 'wb').write(b)
        x = np.asarray(rgb, dtype=np.float64); y = np.asarray(Image.open(io.BytesIO(b)).convert('RGB'), dtype=np.float64)
        mse = ((x - y) ** 2).mean()
        rows.append({'n': n, 'png': os.path.relpath(p, ROOT).replace('\\', '/'), 'pngSha256': sha(p), 'webpSha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b),
                     'psnr': round(10 * math.log10(255 ** 2 / mse), 2) if mse else 99})
    man['views'][v] = {'dir': os.path.relpath(src[v]['dir'], ROOT).replace('\\', '/'), 'phase': os.path.basename(src[v]['phase']), 'phaseSha256': sha(src[v]['phase']), 'frames': rows}
    ps = [r['psnr'] for r in rows]; print(v, 'webp MB %.1f' % (sum(r['bytes'] for r in rows) / 1e6), 'psnr min %.2f mean %.2f' % (min(ps), sum(ps) / len(ps)))
json.dump(man, open(os.path.join(W, 'frames.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
# ---------- measurements in the client frames ----------
gray = lambda im: np.asarray(im.convert('RGB'), dtype=np.float64) @ np.array([.299, .587, .114])
def frame(v, n, webp=False):
    return Image.open(os.path.join(W, 'frames', v, '%04d.webp' % n)) if webp else Image.open(os.path.join(src[v]['dir'], 'window-%04d.png' % n))
def cockpit(v):
    # what never moves on screen while the sky does (frames 0-60): the cockpit frame, console and handles - bright and still, grown 4 px
    st = np.stack([gray(frame(v, n)) for n in range(0, 61, 4)]); m = (st.std(0) < 1.0) & (st.mean(0) > 20)
    pad = np.pad(m, 4); return np.any(np.stack([pad[4 + dy:4 + dy + m.shape[0], 4 + dx:4 + dx + m.shape[1]] for dy in range(-4, 5) for dx in range(-4, 5)]), 0)
def stars(g, mask):
    # isolated points on dark sky (outside the cockpit): a local maximum of its 5x5, 6 above the 15x15 mean, dark surroundings, at most
    # 60 of its 9x9 above half height (the client draws a star as a soft 6-7 px disc); centroid over 7x7 above the local median
    H, Wd = g.shape; pad = np.pad(g, 7, mode='edge'); out = []
    cs = np.cumsum(np.cumsum(np.pad(g, ((8, 7), (8, 7)), mode='edge'), 0), 1)
    box = (cs[15:, 15:] - cs[:-15, 15:] - cs[15:, :-15] + cs[:-15, :-15]) / 225.0
    mx = np.max(np.stack([pad[7 + dy:7 + dy + H, 7 + dx:7 + dx + Wd] for dy in range(-2, 3) for dx in range(-2, 3)]), 0)
    for y, x in zip(*np.where((g == mx) & (g - box > 6) & (box < 45))):
        if y < 8 or x < 8 or y > H - 9 or x > Wd - 9 or mask[y, x]: continue
        w = g[y - 4:y + 5, x - 4:x + 5]; bg = np.median(g[y - 7:y + 8, x - 7:x + 8])
        if (w > bg + .5 * (g[y, x] - bg)).sum() > 60 or g[y, x] - bg < 12: continue          # 12 above the median: clear of the render noise
        c = np.clip(g[y - 3:y + 4, x - 3:x + 4] - bg, 0, None); s = c.sum()
        ys, xs = np.mgrid[-3:4, -3:4]; out.append((x + (c * xs).sum() / s, y + (c * ys).sum() / s, g[y, x]))
    return out
def lamp(g, x0, y0, xr, yr, level):
    # the brightest compact blob in a window: pixels above level, 4-connected, at most 60 px (the strut is a long bright band)
    sub = g[y0 - yr:y0 + yr + 1, x0 - xr[0]:x0 + xr[1] + 1]; on = sub > level; seen = np.zeros_like(on); best = None
    for sy, sx in zip(*np.where(on)):
        if seen[sy, sx]: continue
        st, comp = [(sy, sx)], []; seen[sy, sx] = True
        while st:
            y, x = st.pop(); comp.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < on.shape[0] and 0 <= xx < on.shape[1] and on[yy, xx] and not seen[yy, xx]: seen[yy, xx] = True; st.append((yy, xx))
        if len(comp) > 60: continue
        wts = np.array([sub[y, x] - level for y, x in comp]); cy = sum(w * y for w, (y, x) in zip(wts, comp)) / wts.sum(); cx = sum(w * x for w, (y, x) in zip(wts, comp)) / wts.sum()
        pk = max(sub[y, x] for y, x in comp)
        if best is None or pk > best[0]: best = (pk, x0 - xr[0] + cx, y0 - yr + cy, len(comp))
    return best
def star_shift(v, a, b, webp=False):
    mask = cockpit(v); A, B = stars(gray(frame(v, a, webp)), mask), stars(gray(frame(v, b, webp)), mask); pairs, used = [], []
    for x, y, p in A:
        if B:
            j = min(range(len(B)), key=lambda j: (B[j][0] - x) ** 2 + (B[j][1] - y) ** 2); dd = math.hypot(B[j][0] - x, B[j][1] - y)
            if dd < 2 and y < 240:                    # the sky above the station and the beacons (frames 3-9: the station's top is at y 285)
                pairs.append((B[j][0] - x, B[j][1] - y)); used.append([round(x, 2), round(y, 2), round(float(p), 1), round(dd, 4)])
    sh = [math.hypot(*q) for q in pairs]
    return {'starsA': len(A), 'starsB': len(B), 'matched': len(pairs), 'stars': used, 'medianPx': round(float(np.median(sh)), 4) if sh else None, 'maxPx': round(max(sh), 4) if sh else None,
            'meanVectorPx': [round(float(np.mean([q[0] for q in pairs])), 4), round(float(np.mean([q[1] for q in pairs])), 4)] if pairs else None}
mk = lambda n, k: next(m for m in S[n]['markers'] if m['id'] == k)
M = {'segment': [3, 9], 'seconds': round(6 * .08, 2), 'yawConstant': all(S[n]['yaw'] == S[3]['yaw'] for n in range(3, 10)),
     'markersPx': {}, 'portPx': None, 'starsSeat': star_shift('seat', 3, 9), 'starsSeatPlayback': star_shift('seat', 3, 9, True)}
for m in S[3]['markers']:
    if m['front']:
        b = mk(9, m['id']); M['markersPx'][m['id']] = round(math.hypot(b['x'] - m['x'], b['y'] - m['y']), 3)
pa, pb = S[3]['port'], S[9]['port']; M['portPx'] = round(math.hypot(pb['x'] - pa['x'], pb['y'] - pa['y']), 4)
# the near right beacon's lamp in the pictures themselves: found near its marker in frame 3, then searched for in frame 9 anywhere from
# 100 px left to 30 px right on the same rows (the frame-9 marker is not used)
g2r = mk(3, 'relay/approach/2/right'); x3, y3 = int(round(g2r['x'])), int(round(g2r['y'])) - 24
L3 = lamp(gray(frame('seat', 3)), x3, y3, (12, 12), 10, 150); L9 = lamp(gray(frame('seat', 9)), x3, y3, (100, 30), 10, .8 * L3[0])
M['nearRightLamp'] = {'frame3': [round(L3[1], 2), round(L3[2], 2), L3[3]], 'frame9': [round(L9[1], 2), round(L9[2], 2), L9[3]],
                      'shiftPx': round(math.hypot(L9[1] - L3[1], L9[2] - L3[2]), 3)}
assert abs(M['nearRightLamp']['shiftPx'] - M['markersPx']['relay/approach/2/right']) < 2, M['nearRightLamp']
assert M['yawConstant'] and abs(M['markersPx']['relay/approach/2/right'] - rv['fixedAttitude']['gateShiftPx']) < 1e-3 and abs(M['portPx'] - rv['fixedAttitude']['berthShiftPx']) < 1e-3
# the stop, frames 79 -> 104: how much the picture changes (so a C pressed anywhere in it can go on from frame 105)
M['stop'] = {}
for v in VIEWS:
    g0 = gray(frame(v, 79)); dif = [np.abs(gray(frame(v, n)) - g0) for n in range(80, 105)]
    p0, p1 = src[v]['images'][79]['port'], src[v]['images'][104]['port']; ch = np.any(np.stack(dif) > 24, 0); ys, xs = np.where(ch)
    M['stop'][v] = {'maxMeanAbsDiff': round(float(max(x.mean() for x in dif)), 4), 'maxPixelDiff': round(float(max(x.max() for x in dif)), 2),
                    'pixelsChangedOver24': int(ch.sum()), 'changedBox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
                    'portDriftPx': round(math.hypot(p1['x'] - p0['x'], p1['y'] - p0['y']), 4)}
json.dump(M, open(os.path.join(W, 'measure.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'source': {'review': os.path.relpath(REVIEW, ROOT).replace('\\', '/'), 'reviewSha256': sha(REVIEW), 'harness': os.path.relpath(INL, ROOT).replace('\\', '/'),
                      'harnessSha256': sha(INL), 'exeSha256': rv['exeSHA256'], 'fps': 12.5, 'frames': 311, 'seconds': 24.8},
           'events': ev, 'frames': run}, open(os.path.join(W, 'run.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('events', ev); print(json.dumps(M, ensure_ascii=False))
