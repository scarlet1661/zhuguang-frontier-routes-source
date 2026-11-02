# ART-FLIGHT-02 (Claude, MAIN282 - MAIN285): review material for the clips (PIL only).
#   cue-timeline.png   per cue window (quantum entry / exit, orbital approach early / late): speed (log), attitude rate, distance to the
#                      destination and the cue bands of the INSTALLED presentation; red = the ship translates with no speed cue
#   contact-<clip>.png / contact-<clip>-chase.png  the key frames of each clip, both panels
#   chase-baseline-vs-rebuild.png  MAIN275 external stills 36-09 / 36-10 next to the rebuilt chase frame (off panel) at the same time
#   blind-cues.png + blind-check.json  window-only reading of each panel with the numbers covered, from the per-frame logs: a fixed
#                      reference moving in view (buoy / lane / beacon / station), its flow away from the heading point (approaching) or
#                      into the point behind (backing away), the drawn station growing, and whether the lane flow slows with the true speed
#   shot-table.json/.md  the answer key: clip time, plan time, MAIN275 record time, phase, true speed and distance, what each panel shows
# Usage: python fm_board.py <source dir> <work dir> <游戏 root>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC, WORK, ROOT = sys.argv[1:4]
P = json.load(open(os.path.join(SRC, 'fm_params.json'), encoding='utf-8')); TR = json.load(open(os.path.join(WORK, 'data', 'track.json'), encoding='utf-8'))
CA = json.load(open(os.path.join(WORK, 'data', 'chase.json'), encoding='utf-8'))['frames']
OUT = os.path.join(WORK, 'boards'); os.makedirs(OUT, exist_ok=True); FPS = TR['fps']; FR = TR['frames']; PT = TR['phaseTimes']
FONT = 'C:/Windows/Fonts/msyh.ttc'; F14, F16, F20 = (ImageFont.truetype(FONT, s) for s in (14, 16, 20))
ZH = {'quantumEntry': '量子进入（离港末段 → 充能 → 巡航起步）', 'quantumExit': '量子退出（退出 → 轨道进近起步）', 'orbitalApproachEarly': '轨道进近前段',
      'orbitalApproachLate': '轨道进近后段（背向目的地）'}
PHZ = {'orbital_depart': '离港爬升', 'charge': '量子充能', 'cruise': '量子航行', 'exit': '量子退出', 'orbital_arrive': '轨道进近', 'local_turn': '当地门转向', 'local_arrive': '进港',
       'dock_align': '门外对位', 'dock_final': '倒车入泊', 'manual_brake': '手动刹停', 'stopped': '停住待命', 'dock_resume': '再接管入泊', 'docked': '泊稳'}
OFF36 = P['baseline']['planOffsetS']['36']
FPX = {'cockpit': 480. / math.tan(math.radians(P['camera']['hfovDeg'] / 2)), 'chase': 480. / math.tan(math.radians(P['chase']['fovDeg'] / 2))}


def cue_flags(x):
    st = x['station']; vis = P['current']['stationDrawnWithinM']
    return {'streaks': x['fx']['streaks'] >= 0.1 or x['oneShot'] is not None, 'station': st['inWindow'] and st['distanceM'] < vis and abs(st.get('loomingDegS', 0)) >= 0.2,
            'buoys': any((b.get('screenRateDegS') or 0) >= 0.5 for b in x['buoys']), 'stars': x['attitudeRateDegS'] >= 2.0}


# ---------------------------------------------------------------- cue timeline
W, RH, L0, R0 = 1600, 230, 300, 40; img = Image.new('RGB', (W, 90 + RH * 4), (250, 250, 248)); d = ImageDraw.Draw(img)
d.text((20, 14), '现装表现的前窗线索（MAIN275 航线按运行时公式重建；24 帧/秒逐帧）', font=F20, fill=(30, 30, 30))
d.text((20, 46), '灰线 = 速度（对数，1 m/s – 10⁷ km/s）；蓝线 = 转向角速度（0–30°/s）；绿带 = 速度线索（量子流线 / 爆闪、站体逼近、浮标掠过）；浅蓝带 = 星空转动（只给航向）；红带 = 在平移却没有速度线索', font=F14, fill=(80, 80, 80))
for row, (name, cw) in enumerate(TR['cueWindows'].items()):
    y0 = 90 + row * RH; a, b = cw['window']; sel = [x for x in FR if a <= x['t'] < b]; span = b - a; X = lambda t: L0 + (t - a) / span * (W - L0 - R0)
    d.rectangle([L0, y0 + 10, W - R0, y0 + RH - 50], outline=(200, 200, 200))
    d.text((20, y0 + 12), ZH[name], font=F16, fill=(30, 30, 30))
    d.text((20, y0 + 40), '平移 %.1f s，其中无速度线索 %.1f s' % (cw['translatingSeconds'], cw['translatingWithoutSpeedCueSeconds']), font=F14, fill=(170, 30, 30) if cw['translatingWithoutSpeedCueSeconds'] > 3 else (60, 60, 60))
    d.text((20, y0 + 62), '转向合计 %.0f°，峰值 %.1f°/s' % (cw['attitudeChangeDeg'], cw['peakAttitudeRateDegS']), font=F14, fill=(60, 60, 60))
    d.text((20, y0 + 84), '距远望站 %.1f – %.1f km' % tuple(cw['distanceToDestinationKm']), font=F14, fill=(60, 60, 60))
    top, bot = y0 + 14, y0 + RH - 54
    for t_, nm in ((PT['charge'], '充能'), (PT['cruise'], '巡航'), (PT['exit'], '退出'), (PT['orbital_arrive'], '进近')):
        if a <= t_ <= b:
            d.line([X(t_), top, X(t_), bot], fill=(180, 180, 180), width=1); d.text((X(t_) + 3, top), nm, font=F14, fill=(120, 120, 120))
    for x in sel:
        c = cue_flags(x); xx = X(x['t']); w = max(1, (W - L0 - R0) / span / FPS + 1)
        if c['streaks'] or c['station'] or c['buoys']:
            d.rectangle([xx, bot + 4, xx + w, bot + 14], fill=(60, 170, 90))
        if c['stars']:
            d.rectangle([xx, bot + 16, xx + w, bot + 26], fill=(150, 190, 235))
        if x['speed'] > 1 and not (c['streaks'] or c['station'] or c['buoys']):
            d.rectangle([xx, bot + 28, xx + w, bot + 38], fill=(215, 60, 50))
    pts = [(X(x['t']), bot - (bot - top) * min(1, max(0, math.log10(max(x['speed'], 1)) / 10))) for x in sel]; d.line(pts, fill=(90, 90, 90), width=2)
    pts = [(X(x['t']), bot - (bot - top) * min(1, x['attitudeRateDegS'] / 30)) for x in sel]; d.line(pts, fill=(40, 110, 200), width=2)
    for tt in np.arange(math.ceil(a), b + 0.01, 2):
        d.text((X(tt) - 12, bot + 40), '%.0f s' % tt, font=F14, fill=(110, 110, 110))
img.save(os.path.join(OUT, 'cue-timeline.png'))


# ---------------------------------------------------------------- window-only reading (numbers covered)
def pose(view, k):
    if view == 'cockpit':
        fr = FR[k]; f = np.array(fr['ship']['forward']); u = np.array(fr['ship']['up']); return np.array(fr['eye']), f, np.cross(f, u), u
    c = CA[str(k)]; f = np.array(c['forward']); u = np.array(c['up']); return np.array(c['eye']), f, np.cross(f, u), u


def heading_point(view, k):
    """screen point of the travel direction (+1: heading into the view, flow expands from it) or of its opposite (-1: flow contracts into it)"""
    v = np.array(FR[k]['ship']['velocity']); s = np.linalg.norm(v)
    if s < 1e-6:
        return None
    _, f, r, u = pose(view, k); v = v / s; z = v @ f; sg = 1 if z > 0 else -1; v = v * sg
    if abs(z) < 0.02:
        return None
    return (480 + FPX[view] * (v @ r) / abs(z), 270 - FPX[view] * (v @ u) / abs(z)), sg


def markers(x, panel):
    m = {('buoy', b['gate'], b['side']): b['px'] for b in x['installedBuoysDrawn']}
    m.update({('door', it['id']): it['px'] for it in x.get('stationRefs', [])})
    if panel == 'on':
        m.update({('lane', it['gate'], it['memberDeg']): it['px'] for it in x['proposal']['lane'] if it['inWindow']})
        m.update({('beacon', it['side']): it['px'] for it in x['proposal']['beacon'] if it['inWindow']})
    return m


def ranks(a):
    o = np.argsort(a, kind='stable'); r = np.empty(len(a)); r[o] = np.arange(len(a)); return r


def peak_t(a, b):
    sel = [x for x in FR if a <= x['t'] < b]; return max(sel, key=lambda x: x['speed'])['t']


DECEL = {'orbitalArrival': (peak_t(PT['orbital_arrive'], PT['local_approach_ready']), PT['local_approach_ready']),
         'localArriveLeg': (peak_t(PT['local_arrive'], PT['dock_align']), PT['dock_align']),
         'dockBrakeToStop': (peak_t(PT['dock_final'], PT['stopped']), PT['stopped'] + 0.05),
         'resumeToBerth': (peak_t(PT['dock_resume'], PT['docked']), PT['docked'] + 0.05)}


def blind(view, log):
    out = {}; fpx = FPX[view]
    for panel in ('off', 'on'):
        rows = []; prev = None
        for i, x in enumerate(log):
            k = x['k']; mk = markers(x, panel); st = dict(x['station']); hp = heading_point(view, k); rates, radial = [], []
            if st['distM'] <= P['current']['stationRadiusM']:                  # inside the station's bounding sphere: the disc radius is undefined
                st['inFrame'] = False
            if prev is not None:
                for key, px in mk.items():
                    if key in prev[0]:
                        q = prev[0][key]; rates.append(math.degrees(math.hypot(px[0] - q[0], px[1] - q[1]) / fpx) * FPS)
                        if hp is not None and prev[1] is not None:
                            (hx, hy), sg = hp; (gx, gy), _ = prev[1]
                            radial.append((sg, math.degrees((math.hypot(px[0] - hx, px[1] - hy) - math.hypot(q[0] - gx, q[1] - gy)) / fpx) * FPS))
            grow = 0.
            if prev is not None and st['inFrame'] and prev[2] is not None:
                grow = math.degrees((st['radiusPx'] - prev[2]) / fpx) * FPS
            moving = any(r_ >= 0.5 for r_ in rates); looming = st['inFrame'] and st['radiusPx'] >= 1.0 and grow >= 0.05
            motes = panel == 'on' and x['proposal'].get('motesAlpha', 0) > 0 and x['proposal'].get('motesVisualSpeedMS', 0) >= 1.0
            rows.append({'t': x['t'], 'speed': x['speed'], 'fixed': moving or looming, 'approach': looming or any(sg > 0 and v >= 0.3 for sg, v in radial),
                         'backing': any(sg < 0 and v <= -0.3 for sg, v in radial), 'motes': motes, 'laneRate': float(np.percentile(rates, 90)) if rates else 0.,
                         'stationPx': st['radiusPx'] if st['inFrame'] else None})
            prev = (mk, hp, st['radiusPx'] if st['inFrame'] else None)
        mv = [r_ for r_ in rows if r_['speed'] > 0.5]; sm = np.convolve([r_['laneRate'] for r_ in rows], np.ones(12) / 12, 'same')
        pc = lambda key: round(100. * sum(r_[key] for r_ in mv) / max(1, len(mv)), 1)
        episodes = {}
        for name, (a_, b_) in DECEL.items():                            # braking episodes: does the flow of what is in view slow with the speed?
            sel = [i for i, r_ in enumerate(rows) if a_ <= r_['t'] < b_ and r_['speed'] > 0.5]; has = [i for i in sel if sm[i] > 0]
            rho = float(np.corrcoef(ranks(sm[has]), ranks(np.array([rows[i]['speed'] for i in has])))[0, 1]) if len(has) > 12 else None
            episodes[name] = {'planS': [round(a_, 2), round(b_, 2)], 'frames': len(sel), 'framesWithFlow': len(has), 'rankCorrFlowVsSpeed': None if rho is None else round(rho, 3),
                              'flowDegSByThird': [round(float(np.mean(sm[c_])), 2) for c_ in np.array_split(np.array(sel), 3)] if len(sel) >= 3 else []}
        gaps, start = [], None                                           # moving with nothing near in view: the periods to name
        for i, r_ in enumerate(rows + [{'t': rows[-1]['t'] + 1, 'speed': 0, 'fixed': True}]):
            blind_ = r_['speed'] > 0.5 and not r_['fixed']
            if blind_ and start is None:
                start = r_['t']
            if not blind_ and start is not None:
                if r_['t'] - start >= 0.25:
                    gaps.append([round(start - log[0]['t'], 2), round(r_['t'] - log[0]['t'], 2), round(start, 2), round(r_['t'], 2)])
                start = None
        out[panel] = {'movingFrames': len(mv), 'fixedReferenceMovingPct': pc('fixed'), 'approachFlowOrLoomingPct': pc('approach'), 'backingAwayFlowPct': pc('backing'),
                      'decelEpisodes': episodes, 'movingWithoutNearReference [clipS0, clipS1, planS0, planS1]': gaps,
                      'stationGrowthPx': [[round(r_['t'], 2), r_['stationPx']] for r_ in rows[::24] if r_['stationPx'] is not None]}
        out[panel]['rows'] = rows
    return out


# ---------------------------------------------------------------- contact sheets, blind check, shot table
BD = os.path.join(ROOT, *P['baseline']['dir'].split('/')); IMGS = json.load(open(os.path.join(BD, 'phase-36.json'), encoding='utf-8'))['presentationMetrics']['images']
EXT = [(i['file'][10:15], i['time'] - OFF36) for i in IMGS if i['external']]


def events(log):
    ev = []; prev = None
    for x in log:
        sig = (x['phase'], x['oneShot'] is not None, any(i['inWindow'] for i in x['proposal']['lane']), any(i['inWindow'] for i in x['proposal']['beacon']), x['station']['inFrame'],
               x['proposal'].get('motesAlpha', 0) > 0)
        if sig != prev:
            ev.append({'clipS': round(x['frame'] / FPS, 2), 'planS': round(x['t'], 2), 'phase': x['phase'], 'progress': round(x['progress'], 3), 'speedMS': round(x['speed'], 1),
                       'distanceKm': round(x['distanceM'] / 1e3, 2), 'burst': x['oneShot'], 'laneInView': sig[2], 'beaconInView': sig[3], 'stationInFrame': sig[4], 'motes': sig[5]})
            prev = sig
    return ev


shots, blinds = {}, {}
for clip, c in P['clips'].items():
    k0 = int(round(c['t0'] * FPS)); s = {}; logs = {}
    for view, sub in (('cockpit', clip), ('chase', clip + '-chase')):
        fd = os.path.join(WORK, 'frames', sub); log = json.load(open(os.path.join(fd, 'frames.json'), encoding='utf-8')); logs[view] = log; tiles = []
        for t in c['keyTimesS']:
            j = int(round(t * FPS)) - k0; im = Image.open(os.path.join(fd, '%04d.png' % j)); tiles.append(im.resize((im.width // 2, im.height // 2), Image.LANCZOS))
        tw, th = tiles[0].size; rows_ = (len(tiles) + 1) // 2; sheet = Image.new('RGB', (2 * tw + 10, rows_ * (th + 10)), (10, 12, 14))
        for i, t in enumerate(tiles):
            sheet.paste(t, ((i % 2) * (tw + 10), (i // 2) * (th + 10)))
        sheet.save(os.path.join(OUT, 'contact-%s.png' % sub))
        blinds.setdefault(clip, {})[view] = blind(view, log)
    lc = logs['cockpit']; pk = max(lc, key=lambda x: x['speed'])
    s = {'title': c['title'], 'planWindowS': [round(lc[0]['t'], 3), round(lc[-1]['t'], 3)], 'frames': len(lc), 'fps': FPS,
         'recordWindowS (MAIN275 phase-36)': [round(lc[0]['t'] + OFF36, 2), round(lc[-1]['t'] + OFF36, 2)],
         'baselineStillsCockpit': {k: {'planS': v['planS'], 'clipS': round(v['planS'] - lc[0]['t'], 2)} for k, v in TR['stills'].items() if lc[0]['t'] <= v['planS'] <= lc[-1]['t']},
         'baselineStillsChase': {sid: {'planS': round(ps, 2), 'clipS': round(ps - lc[0]['t'], 2)} for sid, ps in EXT if lc[0]['t'] <= ps <= lc[-1]['t']},
         'peakSpeed': {'planS': round(pk['t'], 2), 'clipS': round(pk['frame'] / FPS, 2), 'speedMS': round(pk['speed'], 1)}, 'keyTimesS': c['keyTimesS'],
         'events': {v: events(logs[v]) for v in logs}, 'grid': []}
    for j in range(0, len(lc), FPS):
        x = lc[j]; row = {'clipS': round(j / FPS, 2), 'planS': round(x['t'], 2), 'recordS': round(x['t'] + OFF36, 2), 'phase': x['phase'], 'speedMS': round(x['speed'], 1),
                          'distanceKm': round(x['distanceM'] / 1e3, 2), 'attitudeRateDegS': round(x['attitudeRateDegS'], 1)}
        for v in logs:
            y = logs[v][j]; ln = [i for i in y['proposal']['lane'] if i['inWindow']]
            row[v] = {'stationInFrame': y['station']['inFrame'], 'stationRadiusPx': y['station']['radiusPx'] if y['station']['inFrame'] else None,
                      'installedBuoysDrawn': len(y['installedBuoysDrawn']), 'laneInView': len(ln), 'nearestLaneM': min([i['distM'] for i in ln], default=None),
                      'beaconInView': sum(i['inWindow'] for i in y['proposal']['beacon']), 'motes': y['proposal'].get('motesAlpha', 0) > 0}
        s['grid'].append(row)
    s['chaseCameraShipCm'] = {('%.2f' % t): logs['chase'][int(round(t * FPS)) - k0]['cameraShipCm'] for t in c['keyTimesS']}
    shots[clip] = s
json.dump(shots, open(os.path.join(OUT, 'shot-table.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({c: {v: {p: {k: x for k, x in m.items() if k != 'rows'} for p, m in vv.items()} for v, vv in b.items()} for c, b in blinds.items()},
          open(os.path.join(OUT, 'blind-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# blind-cues.png: per view and panel, the window-only cue bands over the clip
for clip, b in blinds.items():
    rows_all = [(v, p, b[v][p]) for v in ('cockpit', 'chase') for p in ('off', 'on')]; Wd, L0, RH = 1700, 330, 120
    im = Image.new('RGB', (Wd, 110 + RH * len(rows_all)), (250, 250, 248)); d = ImageDraw.Draw(im); log0 = b['cockpit']['off']['rows']
    t0, t1 = log0[0]['t'], log0[-1]['t']; X = lambda t: L0 + (t - t0) / (t1 - t0) * (Wd - L0 - 30)
    d.text((20, 12), '遮住数字后只看窗外：%s（两机位 × 关 / 开）' % P['clips'][clip]['title'], font=F20, fill=(30, 30, 30))
    d.text((20, 44), '绿 = 有固定参照在动（浮标 / 浮标门 / 信标 / 门框 / 站体）；蓝 = 参照从前进点向外扩散或站体变大（看得出在接近）；橙 = 参照收向身后点（看得出在倒退离开）；红 = 在移动却看不到近物（需标明的时段）', font=F14, fill=(80, 80, 80))
    d.text((20, 66), '黑线 = 实际速度（对数，0 – 峰值）；紫线 = 窗外参照流过视野的角速度（90 分位，0.5 s 平均，0 – 60°/s）', font=F14, fill=(80, 80, 80))
    vmax = max(r_['speed'] for r_ in log0)
    for ri, (v, p, m) in enumerate(rows_all):
        y0 = 100 + ri * RH; top, bot = y0 + 8, y0 + RH - 40
        d.text((20, y0 + 10), '%s · %s' % ('驾驶座' if v == 'cockpit' else '追尾', '关（现有）' if p == 'off' else '开（建议）'), font=F16, fill=(30, 30, 30))
        d.text((20, y0 + 36), '固定参照在动 %.0f%% · 看得出接近 %.0f%% · 倒退 %.0f%%' % (m['fixedReferenceMovingPct'], m['approachFlowOrLoomingPct'], m['backingAwayFlowPct']), font=F14, fill=(60, 60, 60))
        ep = m['decelEpisodes']; d.text((20, y0 + 58), '刹车段流速~实速秩相关：' + ' / '.join('—' if e_['rankCorrFlowVsSpeed'] is None else '%.2f' % e_['rankCorrFlowVsSpeed'] for e_ in ep.values()),
                                        font=F14, fill=(60, 60, 60))
        d.rectangle([L0, top, Wd - 30, bot], outline=(200, 200, 200)); rw = m['rows']; w = max(1, (Wd - L0 - 30) / len(rw) + 1)
        for r_ in rw:
            xx = X(r_['t'])
            if r_['speed'] <= 0.5:
                continue
            col = (60, 170, 90) if r_['fixed'] else ((150, 150, 150) if r_['motes'] else (215, 60, 50))
            d.rectangle([xx, bot + 2, xx + w, bot + 12], fill=col)
            if r_['approach']:
                d.rectangle([xx, bot + 14, xx + w, bot + 22], fill=(60, 120, 220))
            if r_['backing']:
                d.rectangle([xx, bot + 14, xx + w, bot + 22], fill=(235, 140, 40))
        d.line([(X(r_['t']), bot - (bot - top) * math.log10(1 + r_['speed']) / math.log10(1 + vmax)) for r_ in rw], fill=(30, 30, 30), width=2)
        sm = np.convolve([r_['laneRate'] for r_ in rw], np.ones(12) / 12, 'same'); d.line([(X(r_['t']), bot - (bot - top) * min(1, sm[i] / 60)) for i, r_ in enumerate(rw)], fill=(140, 60, 200), width=2)
    for tt in np.arange(math.ceil(t0), t1 + 0.01, 2):
        d.text((X(tt) - 14, 100 + RH * len(rows_all) - 2), '%.0f s' % (tt - t0), font=F14, fill=(110, 110, 110))
    im.save(os.path.join(OUT, 'blind-cues.png'))
# ---------------------------------------------------------------- chase camera check against the MAIN275 external stills
cc = next(iter(P['clips'])); ca = P['clips'][cc]; ka = int(round(ca['t0'] * FPS)); rows = []
for sid, ps in EXT:
    if ca['t0'] <= ps < ca['t1']:
        j = int(round(ps * FPS)) - ka; fr = Image.open(os.path.join(WORK, 'frames', cc + '-chase', '%04d.png' % j)); hh = fr.height - 540
        rows.append((sid, ps, Image.open(os.path.join(BD, 'flight275-%s.png' % sid)).convert('RGB').resize((960, 540), Image.LANCZOS), fr.crop((0, hh, 960, fr.height))))
bv = Image.new('RGB', (1920, 40 + 570 * len(rows)), (10, 12, 14)); d = ImageDraw.Draw(bv)
d.text((14, 8), '追尾机位核对：左 = MAIN275 实机外视角静帧，右 = 同一计划时刻的 CPU 重建（关 · 现有表现面板，HUD 数字已遮）', font=F20, fill=(235, 235, 235))
for i, (sid, ps, a, b) in enumerate(rows):
    y = 40 + i * 570; bv.paste(a, (0, y + 24)); bv.paste(b, (960, y + 24))
    d.text((14, y + 2), '%s · 计划 %.2f s（记录 %.2f s）' % (sid, ps, ps + OFF36), font=F16, fill=(200, 200, 200))
bv.save(os.path.join(OUT, 'chase-baseline-vs-rebuild.png'))
# ---------------------------------------------------------------- MAIN288 reverse-docking shots (same dock distance and speed) vs the rebuild
M288 = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Dock288-20261101', 'visual'); LOCALPH = ('dock_final', 'manual_brake', 'stopped', 'dock_resume')
rows288 = []
for view, sub, name in (('cockpit', cc, 'cockpit'), ('chase', cc + '-chase', 'external')):
    J = json.load(open(os.path.join(M288, 'MAIN288-%s-1080.json' % name), encoding='utf-8')); sheet = Image.open(os.path.join(M288, 'MAIN288-%s-1080-frames.jpg' % name)).convert('RGB')
    lg = json.load(open(os.path.join(WORK, 'frames', sub, 'frames.json'), encoding='utf-8')); cand = [x for x in lg if x['phase'] in LOCALPH]
    tw, th = sheet.width // 2, sheet.height // 2
    for i, s in enumerate(J['selected']):
        x = min(cand, key=lambda x: abs(x['distanceM'] - s['dockDistanceM']) / 5. + abs(x['speed'] - s['speedMps']) / 3.)
        ref = sheet.crop(((i % 2) * tw, (i // 2) * th, (i % 2 + 1) * tw, (i // 2 + 1) * th)); fr = Image.open(os.path.join(WORK, 'frames', sub, '%04d.png' % x['frame'])); hh = fr.height - 540
        rows288.append((view, s, x, ref, fr.crop((0, hh, 960, fr.height)), fr.crop((960, hh, 1920, fr.height))))
RW = 330; bm = Image.new('RGB', (40 + 560 + 2 * 587 + 30, 50 + len(rows288) * (RW + 30)), (10, 12, 14)); d = ImageDraw.Draw(bm)
d.text((14, 10), 'MAIN288 倒车对位实拍（左，旧窗框 / 新停靠曲线）与同一泊位距离、相近速度的重建帧（中 = 关，右 = 开）：核对浮标、站门和船体的相对运动方向', font=F16, fill=(235, 235, 235))
for i, (view, s, x, ref, a, b) in enumerate(rows288):
    y = 50 + i * (RW + 30); bm.paste(ref.resize((560, int(560 * ref.height / ref.width))), (20, y + 22))
    bm.paste(a.resize((587, RW)), (600, y + 22)); bm.paste(b.resize((587, RW)), (1197, y + 22))
    d.text((20, y + 2), '%s · 实拍 %.1f m / %.1f m/s · 重建样片 %.2f s（计划 %.2f s，%s）%.1f m / %.1f m/s' % ('驾驶座' if view == 'cockpit' else '追尾', s['dockDistanceM'], s['speedMps'],
                                                                                     x['frame'] / FPS, x['t'], PHZ.get(x['phase'], x['phase']), x['distanceM'], x['speed']), font=F14, fill=(200, 200, 200))
bm.save(os.path.join(OUT, 'main288-vs-rebuild.png'))
# ---------------------------------------------------------------- shot table (answer key)
md = ['# 镜头表 / 盲看答案（ART-FLIGHT-02 航行运动感样片）', '', '时间为运行时计划时间（从离港起算，s）；MAIN275 phase-36 记录时间 = 计划时间 − 27.9 s。驾驶座与追尾用同一时间轴。样片画面不显示下表的速度和距离。', '']
YN = lambda b_: '是' if b_ else '—'
for clip, s in shots.items():
    md += ['## %s · %s' % (clip, s['title']), '', '- 计划 %.2f – %.2f s（%d 帧，%d fps）；对应 MAIN275 记录 %.2f – %.2f s' % (*s['planWindowS'], s['frames'], s['fps'], *s['recordWindowS (MAIN275 phase-36)']),
           '- 驾驶座基线静帧：' + ('，'.join('%s 在样片 %.2f s' % (k, v['clipS']) for k, v in s['baselineStillsCockpit'].items()) or '无'),
           '- 追尾基线静帧：' + ('，'.join('%s 在样片 %.2f s' % (k, v['clipS']) for k, v in s['baselineStillsChase'].items()) or '无'),
           '- 速度峰值 %.0f m/s，在样片 %.2f s（计划 %.2f s）' % (s['peakSpeed']['speedMS'], s['peakSpeed']['clipS'], s['peakSpeed']['planS']), '',
           '### 每秒答案（驾驶座 / 追尾：站体入画半径 px · 建议浮标门可见数 · 最近门距离）', '',
           '| 样片 s | 计划 s | 阶段 | 速度 m/s | 距远望站 km | 转向 °/s | 驾驶座 | 追尾 |', '|---|---|---|---|---|---|---|---|']
    for g in s['grid']:
        cell = lambda v: '站 %s · 门 %d%s' % ('%.1f' % g[v]['stationRadiusPx'] if g[v]['stationInFrame'] else '—', g[v]['laneInView'], ' · %.0f m' % g[v]['nearestLaneM'] if g[v]['nearestLaneM'] else '')
        md.append('| %.0f | %.2f | %s | %.0f | %.2f | %.1f | %s | %s |' % (g['clipS'], g['planS'], PHZ.get(g['phase'], g['phase']), g['speedMS'], g['distanceKm'], g['attitudeRateDegS'], cell('cockpit'), cell('chase')))
    md.append('')
    for view, ev in s['events'].items():
        md += ['### %s视角事件' % ('驾驶座' if view == 'cockpit' else '追尾'), '', '| 样片 s | 计划 s | 阶段 | 速度 m/s | 距远望站 km | 爆闪 | 浮标门 | 信标 | 站体入画 | 微尘 |', '|---|---|---|---|---|---|---|---|---|---|']
        for e in ev:
            md.append('| %.2f | %.2f | %s %.0f%% | %.0f | %.2f | %s | %s | %s | %s | %s |' % (e['clipS'], e['planS'], PHZ.get(e['phase'], e['phase']), e['progress'] * 100, e['speedMS'], e['distanceKm'],
                                                                                   e['burst'] or '—', YN(e['laneInView']), YN(e['beaconInView']), YN(e['stationInFrame']), YN(e['motes'])))
        md.append('')
open(os.path.join(OUT, 'shot-table.md'), 'w', encoding='utf-8').write('\n'.join(md))
print('FM_BOARD', json.dumps({c: {v: {p: {k: m[k] for k in ('fixedReferenceMovingPct', 'approachFlowOrLoomingPct', 'backingAwayFlowPct')} |
                                          {'decelRho': {n: e_['rankCorrFlowVsSpeed'] for n, e_ in m['decelEpisodes'].items()}, 'gaps': len(m['movingWithoutNearReference [clipS0, clipS1, planS0, planS1]'])}
                                      for p, m in vv.items()} for v, vv in b.items()} for c, b in blinds.items()}, ensure_ascii=False), flush=True)
