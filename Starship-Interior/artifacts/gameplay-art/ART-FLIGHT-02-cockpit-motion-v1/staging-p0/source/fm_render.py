# ART-FLIGHT-02 (Claude, MAIN282 - MAIN285): renders a comparison clip from the cockpit seat frame by frame (CPU, numpy). Each frame holds
# two panels with the SAME camera (track.json pose at the same plan time), the SAME speed and the SAME exposure; they differ only in the
# proposal layers (same-camera on / off):
#   left   off  - MAIN279 star map, WORLD01 bodies, the cockpit objects pass of fm_chase_bl.py (relay station within
#                 current.stationDrawnWithinM, installed buoy meshes), FLIGHT-01 quantum curves at the standard level (gain measured on
#                 still 36-08), the installed buoy beacon rule, MAIN275 cockpit / glass / HUD plate of the phase
#   right  on   - the same plus fm_params.proposal: streak / sheath flow and length following the true speed, the approach-lane buoys
#                 (cockpit-lane pass + beacon cards), the destination beacon pair, the drift motes
# With fm_params.blind enabled the header carries no speed, distance or phase and the plate number fields are painted over.
# Writes work/frames/<clip>/NNNN.png and frames.json (per frame: true numbers, what each panel drew, marker pixel positions).
# Usage: python fm_render.py <source dir> <游戏 root> <work dir> <clip id> [first last]
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC, ROOT, WORK, CLIP = sys.argv[1:5]; RANGE = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else None
LIST = sys.argv[5] if len(sys.argv) == 6 else None                     # optional json list of clip frame indices to (re)composite
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import fm_layers as L
import fm_lane
K = L.Kit(SRC, ROOT, WORK); P = K.P; PR = P['proposal']; TR = json.load(open(os.path.join(WORK, 'data', 'track.json'), encoding='utf-8'))
C = P['clips'][CLIP]; FPS = TR['fps']; FR = TR['frames']; PT = TR['phaseTimes']; DFR = {k: np.array(v) for k, v in TR['destinationFrame'].items()}
OUT = os.path.join(WORK, 'frames', CLIP); os.makedirs(OUT, exist_ok=True)
FONT = 'C:/Windows/Fonts/msyh.ttc'; F16, F18, F22 = (ImageFont.truetype(FONT, s) for s in (16, 18, 22))
T_EXIT, T_ARR = PT['exit'], PT['orbital_arrive']
PHASE_ZH = {'cruise': '量子航行', 'exit': '量子退出', 'orbital_arrive': '轨道进近', 'charge': '量子充能', 'orbital_depart': '离港爬升', 'local_turn': '当地门转向',
            'local_arrive': '进港', 'dock_align': '门外对位', 'dock_final': '倒车入泊', 'manual_brake': '手动刹停', 'stopped': '停住待命', 'dock_resume': '再接管入泊', 'docked': '泊稳'}
HDR, LBL = 64, 30; BL = P['blind']
if BL['enabled']:
    for sid in K.plates:
        L.paint_rects(K.plates[sid], BL['maskRects1080'].get(sid, []), BL['fillLinear'])


def station_point(b):                                                  # station165 Blender frame (x right, y outbound, z up) -> system
    return DFR['origin'] + DFR['right'] * b[0] - DFR['back'] * b[1] + DFR['up'] * b[2]


AMBER, TEAL = K.MK['identification']['portSideLinear'], K.MK['identification']['starboardSideLinear']
LN = PR['approachLane']; LANE = [dict(it, rgb=AMBER if it['side'] == 'left' else TEAL) for it in fm_lane.lane_points(LN, DFR)]
DB = PR['destinationBeacon']; BEACONS = [{'side': 'left' if m[0] < 0 else 'right', 'pos': station_point(m), 'rgb': AMBER if m[0] < 0 else TEAL} for m in DB['mountsStationM']]
BUOYS = [{'gate': b['gate'], 'side': b['side'], 'pos': np.array(b['position']), 'rgb': AMBER if b['side'] == 'left' else TEAL} for b in TR['buoys']]
DOOR = [{'id': 'door_' + n, 'pos': DFR['origin'] + DFR['right'] * x + DFR['up'] * y + DFR['back'] * z} for n, (x, y, z) in   # hangar mouth, WayfarerFlight::Safe
        (('ll', (-17., -.3, -55.)), ('lr', (17., -.3, -55.)), ('ul', (-17., 15., -55.)), ('ur', (17., 15., -55.)))]


def station_refs(eye, f, r, u):
    """the drawn station's door frame corners inside the window (same in both panels): the near structure the blind check tracks"""
    out = []
    if np.linalg.norm(DFR['origin'] - eye) > P['current']['stationDrawnWithinM']:
        return out
    for it in DOOR:
        pr = K.project(eye, f, r, u, it['pos'])
        if pr is not None and 0 <= pr[0] < K.W and 0 <= pr[1] < K.H and K.mask[int(pr[1]), int(pr[0])] >= 0.5:
            out.append({'id': it['id'], 'px': [round(pr[0], 2), round(pr[1], 2)], 'distM': round(pr[2], 1)})
    return out


def fx_curves(ph, p):
    if ph == 'cruise':
        return {'ring': 0., 'motes': 0., 'sheath': 1., 'streaks': 1.}
    if ph == 'exit':
        return {'ring': 0., 'motes': 0., 'sheath': (1 - p) ** 2, 'streaks': 1 - p}
    return {'ring': 0., 'motes': 0., 'sheath': 0., 'streaks': 0.}


def cards(acc, eye, f, r, u, t, items, steady, rng_m, chase, px_range):
    drawn = []; g = P['exposure']['markerGain'] * K.MK['identification']['beaconEmissive']
    for it in items:
        pr = K.project(eye, f, r, u, it['pos'])
        if pr is None:
            continue
        x, y, dist = pr
        if dist > rng_m or x < -8 or x > K.W + 8 or y < -8 or y > K.H + 8:
            continue
        fade = float(np.clip((rng_m - dist) / (0.1 * rng_m), 0, 1)); on = K.pulse(t, it.get('gate', 1), double=chase) if chase else K.pulse(t, 1, double=False)
        inten = g * fade * (steady + (1 - steady) * (1.0 if on else 0.0)); size = K.card_px(dist, px_range)
        if inten > 0:
            K.card(acc, x, y, size, it['rgb'], inten)
        drawn.append({'side': it['side'], 'gate': it.get('gate'), 'memberDeg': it.get('memberDeg'), 'px': [round(x, 1), round(y, 1)], 'distM': round(dist, 1),
                      'sizePx': round(size, 2), 'intensity': round(inten, 3), 'inWindow': bool(0 <= x < K.W and 0 <= y < K.H and K.mask[int(y), int(x)] >= 0.5)})
    return drawn


def installed_buoys(acc, eye, f, r, u, t):
    """FLIGHT-01 as installed: beacon flash only (no steady part), fade 5-6 km; nearer than 1.5 km the LOD mesh is in the objects pass"""
    drawn = []
    for it in BUOYS:
        pr = K.project(eye, f, r, u, it['pos'])
        if pr is None:
            continue
        x, y, dist = pr
        if not (0 <= x < K.W and 0 <= y < K.H) or K.mask[int(y), int(x)] < 0.5 or dist > 6000:
            continue
        fade = float(np.clip((6000 - dist) / 1000., 0, 1)); inten = P['exposure']['markerGain'] * K.MK['identification']['beaconEmissive'] * fade * (1.0 if K.pulse(t, it['gate']) else 0.)
        if inten > 0:
            K.card(acc, x, y, K.card_px(dist), it['rgb'], inten)
        drawn.append({'gate': it['gate'], 'side': it['side'], 'distM': round(dist, 1), 'px': [round(x, 1), round(y, 1)]})
    return drawn


def layer(view, k):
    p = os.path.join(WORK, 'objects', view, 'k%05d.npz' % k)
    return np.load(p)['rgba'].astype(np.float64) if os.path.isfile(p) else None


k0, k1 = int(round(C['t0'] * FPS)), int(round(C['t1'] * FPS)); idx = list(range(k0, k1))
MO = PR['driftMotes']; MOTES = L.Motes(K, MO); OFFS = [np.zeros(3)]


def vdir(fr):
    v = np.array(fr['ship']['velocity']); s = np.linalg.norm(v); return v / s if s > 1e-6 else np.zeros(3)


for k in range(k0, k1 - 1):                                            # integrated visual displacement of the dust field from the clip start
    OFFS.append(OFFS[-1] + MOTES.vis_speed(FR[k]['speed']) * vdir(FR[k]) / FPS)
SL = PR['speedLinkedStreaks']; RATE, CLK = L.speed_clock(FR, k0, k1, FPS, SL)
if RANGE:
    idx = idx[RANGE[0]:RANGE[1]]
if LIST:
    idx = [k0 + j for j in json.load(open(LIST, encoding='utf-8')) if 0 <= j < k1 - k0]
LOGD = os.path.join(OUT, 'log'); os.makedirs(LOGD, exist_ok=True)
for k in idx:
    fr = FR[k]; t = fr['t']; f = np.array(fr['ship']['forward']); u = np.array(fr['ship']['up']); r = np.cross(f, u); eye = np.array(fr['eye']); j = k - k0
    ph, p = fr['phase'], fr['progress']; base = K.stars(f, r, u); bl, binfo = K.bodies_layer(eye, f, r, u); base = base + bl; obj_a = lane_a = 0.
    ob = layer('cockpit', k)                                           # station within the drawn range / installed buoy meshes
    if ob is not None:
        base = base * (1 - ob[..., 3:4]) + ob[..., :3]; obj_a = round(float(ob[..., 3].sum()), 2)
    base_p = base
    lb = layer('cockpit-lane', k) if LN['enabled'] else None           # proposal lane buoy meshes
    if lb is not None:
        base_p = base * (1 - lb[..., 3:4]) + lb[..., :3]; lane_a = round(float(lb[..., 3].sum()), 2)
    os_ = fr['oneShot']; ot = t - (T_ARR if os_ == 'ExitCompleted' else PT['cruise']); cv = fx_curves(ph, p)
    fx_c = L.fx_layer(K, cv, streak_clock=t, sheath_clock=t, oneshot=os_, ot=ot) if (sum(cv.values()) > 0 or os_) else 0.
    if SL['enabled'] and ph in ('cruise', 'exit'):                     # streak / sheath flow and streak length follow the true speed
        cvp = dict(cv)
        if ph == 'exit':
            cvp['streaks'] = (1 - p) ** SL['exitIntensityPower']
        fx_p = L.fx_layer(K, cvp, streak_clock=CLK[j], sheath_clock=CLK[j], oneshot=os_, ot=ot, streak_len=max(SL['lengthMin'], RATE[j] ** SL['lengthPower']))
    else:
        fx_p = fx_c
    cur = base + fx_c; prop = base_p + fx_p
    bc = installed_buoys(cur, eye, f, r, u, t); installed_buoys(prop, eye, f, r, u, t)
    mk = {'lane': [], 'beacon': [], 'laneMeshCoveragePx': lane_a, 'motesAlpha': 0., 'streakRate': round(RATE[j], 3) if ph in ('cruise', 'exit') else None}
    if MO['enabled'] and ph in MO['phases']:
        start = T_ARR if ph == 'orbital_arrive' else 0.; alpha = min(1., (t - start) / MO['fadeInS']) if MO['fadeInS'] > 0 else 1.
        step = MOTES.vis_speed(fr['speed']) * vdir(fr) * MO['shutterS']
        prop += MOTES.layer(OFFS[j], step, eye - np.array(fr['ship']['position']), f, r, u, alpha); mk['motesAlpha'] = round(alpha, 3)
        mk['motesVisualSpeedMS'] = round(MOTES.vis_speed(fr['speed']), 2)
    if ph not in ('cruise', 'exit') or t >= T_EXIT:
        if LN['enabled']:
            mk['lane'] = cards(prop, eye, f, r, u, t, LANE, LN['steady'], LN['visibleWithinM'], True, LN['pxRange'])
        if DB['enabled']:
            mk['beacon'] = cards(prop, eye, f, r, u, t, BEACONS, DB['steady'], DB['maxDistanceM'], False, DB['pxRange'])
    stv = L.station_view(K, eye, f, r, u, DFR['origin'], P['current']['stationRadiusM'], P['current']['stationDrawnWithinM'])
    plate = C['overlay'][ph]; a = L.to_srgb(K.composite(cur, plate)); b = L.to_srgb(K.composite(prop, plate))
    im = Image.new('RGB', (K.W * 2, K.H + HDR + LBL), (10, 12, 14)); im.paste(Image.fromarray((a * 255 + .5).astype(np.uint8)), (0, HDR + LBL))
    im.paste(Image.fromarray((b * 255 + .5).astype(np.uint8)), (K.W, HDR + LBL)); d = ImageDraw.Draw(im)
    if BL['enabled']:
        d.text((14, 6), '%s · 驾驶座 · 样片 %.2f s' % (C['title'], j / FPS), font=F22, fill=(235, 235, 235))
        d.text((14, 38), 'CPU 重建样片，非实机；同机位（座舱眼点 725,0,187 cm · 76°）、同速度、同曝光 · 速度 / 距离 / 阶段与 HUD 数字已遮，答案见 data/shot-table.md · 窗框 / 玻璃 / HUD 取自 MAIN275 静帧 %s' % plate,
               font=F16, fill=(170, 170, 170))
    else:
        d.text((14, 6), '%s · 计划 %.2f s · %s · 速度 %.0f m/s · 距远望站 %.1f km' % (C['title'], t, PHASE_ZH.get(ph, ph), fr['speed'], fr['distanceToDestinationM'] / 1e3), font=F22, fill=(235, 235, 235))
        d.text((14, 38), 'CPU 重建样片，非实机；同机位、同速度、同曝光 · 窗框 / 玻璃 / HUD 取自 MAIN275 实机静帧 %s' % plate, font=F16, fill=(170, 170, 170))
    d.text((14, HDR + 4), '关 · 现有表现（MAIN275 航线与姿态 + 现装 FLIGHT-01 规则 + MAIN279 星图）', font=F18, fill=(200, 200, 200))
    d.text((K.W + 14, HDR + 4), '开 · 建议表现（只加：流线随实速 · 进近浮标门 · 目的地信标）', font=F18, fill=(255, 214, 140))
    d.line([(K.W, HDR), (K.W, K.H + HDR + LBL)], fill=(60, 64, 70), width=2)
    im.save(os.path.join(OUT, '%04d.png' % j))
    json.dump({'frame': j, 'k': k, 't': t, 'phase': ph, 'progress': p, 'speed': fr['speed'], 'distanceM': fr['distanceToDestinationM'], 'attitudeRateDegS': fr['attitudeRateDegS'],
               'oneShot': os_, 'bodies': binfo, 'objectsCoveragePx': obj_a, 'station': stv, 'stationRefs': station_refs(eye, f, r, u), 'installedBuoysDrawn': bc, 'proposal': mk},
              open(os.path.join(LOGD, '%04d.json' % j), 'w', encoding='utf-8'), ensure_ascii=False)
    print('FM_RENDER', CLIP, j, round(t, 3), ph, len(mk['lane']), len(mk['beacon']), flush=True)
L.gather_log(OUT, k1 - k0)                                            # frames.json from every per-frame log present (ranges may run apart)
