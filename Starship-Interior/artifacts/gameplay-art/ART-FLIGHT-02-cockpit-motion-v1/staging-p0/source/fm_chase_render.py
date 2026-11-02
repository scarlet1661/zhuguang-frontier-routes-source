# ART-FLIGHT-02 (Claude, MAIN284 / MAIN285): the same comparison from the MAIN275 chase (default external) camera. Camera = fm_chase.py
# (WayfarerOrbit / UpdateOrbit rebuild, 52 deg); both panels share it, the speed and the display transform (same exposure).
#   left   off  - star map, bodies, the chase objects pass (K-01, relay station, installed buoy LOD0 meshes; fm_chase_bl.py), FLIGHT-01
#                 quantum meshes from the chase eye (depth-tested against the ship), installed buoy beacon rule, HUD plate from the
#                 MAIN275 external still of the phase
#   right  on   - the same plus fm_params.proposal (speed-linked streaks, approach-lane buoys from the chase-lane pass + beacon cards,
#                 destination beacon pair, drift motes depth-tested against the ship)
# With fm_params.blind enabled the header carries no speed, distance or phase and the HUD number fields are painted over.
# Writes work/frames/<clip>-chase/NNNN.png and frames.json.
# Usage: python fm_chase_render.py <source dir> <游戏 root> <work dir> <clip id> [first last]
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC, ROOT, WORK, CLIP = sys.argv[1:5]; RANGE = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else None
LIST = sys.argv[5] if len(sys.argv) == 6 else None                     # optional json list of clip frame indices to (re)composite
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import fm_layers as L
import fm_lane
K = L.Kit(SRC, ROOT, WORK); P = K.P; PR = P['proposal']; CHS = P['chase']; TR = json.load(open(os.path.join(WORK, 'data', 'track.json'), encoding='utf-8'))
CA = json.load(open(os.path.join(WORK, 'data', 'chase.json'), encoding='utf-8'))['frames']
K.W, K.H = CHS['width'], CHS['height']; K.tx = math.tan(math.radians(CHS['fovDeg'] / 2)); K.ty = K.tx * K.H / K.W; K.fpx = (K.W / 2) / K.tx
C = P['clips'][CLIP]; FPS = TR['fps']; FR = TR['frames']; PT = TR['phaseTimes']; DFR = {k: np.array(v) for k, v in TR['destinationFrame'].items()}
OUT = os.path.join(WORK, 'frames', CLIP + '-chase'); os.makedirs(OUT, exist_ok=True)
FONT = 'C:/Windows/Fonts/msyh.ttc'; F16, F18, F22 = (ImageFont.truetype(FONT, s) for s in (16, 18, 22))
T_EXIT, T_ARR = PT['exit'], PT['orbital_arrive']
PHASE_ZH = {'cruise': '量子航行', 'exit': '量子退出', 'orbital_arrive': '轨道进近', 'charge': '量子充能', 'orbital_depart': '离港爬升', 'local_turn': '当地门转向',
            'local_arrive': '进港', 'dock_align': '门外对位', 'dock_final': '倒车入泊', 'manual_brake': '手动刹停', 'stopped': '停住待命', 'dock_resume': '再接管入泊', 'docked': '泊稳'}
HDR, LBL = 64, 30; BL = P['blind']
BD = os.path.join(ROOT, *P['baseline']['dir'].split('/')); HUD = {}
for ph, sid in CHS['hudStills'].items():                                 # MAIN275 external still -> 960 x 540 linear, kept inside its HUD rects
    im = Image.open(os.path.join(BD, 'flight275-%s.png' % sid)).convert('RGB'); hm = np.zeros((K.H, K.W))
    L.paint_rects(hm, CHS['hudRects1080'][sid], 1.0); plate = L.lin(np.asarray(im.resize((K.W, K.H), Image.LANCZOS), dtype=np.float64) / 255.0)
    if BL['enabled']:
        L.paint_rects(plate, BL['maskRects1080'].get(sid, []), BL['fillLinear'])
    HUD[ph] = (sid, plate, hm[..., None])


def station_point(b):
    return DFR['origin'] + DFR['right'] * b[0] - DFR['back'] * b[1] + DFR['up'] * b[2]


AMBER, TEAL = K.MK['identification']['portSideLinear'], K.MK['identification']['starboardSideLinear']
LN = PR['approachLane']; LANE = [dict(it, rgb=AMBER if it['side'] == 'left' else TEAL) for it in fm_lane.lane_points(LN, DFR)]
DB = PR['destinationBeacon']; BEACONS = [{'side': 'left' if m[0] < 0 else 'right', 'pos': station_point(m), 'rgb': AMBER if m[0] < 0 else TEAL} for m in DB['mountsStationM']]
BUOYS = [{'gate': b['gate'], 'side': b['side'], 'pos': np.array(b['position']), 'rgb': AMBER if b['side'] == 'left' else TEAL} for b in TR['buoys']]
DOOR = [{'id': 'door_' + n, 'pos': DFR['origin'] + DFR['right'] * x + DFR['up'] * y + DFR['back'] * z} for n, (x, y, z) in   # hangar mouth, WayfarerFlight::Safe
        (('ll', (-17., -.3, -55.)), ('lr', (17., -.3, -55.)), ('ul', (-17., 15., -55.)), ('ur', (17., 15., -55.)))]
ZB = None                                                                # per-frame object depth (m, planar), used by the depth tests below


def station_refs(eye, f, r, u):
    """the drawn station's door frame corners in frame and not behind the hull (same in both panels): the near structure the blind check tracks"""
    out = []
    if np.linalg.norm(DFR['origin'] - eye) > P['current']['stationDrawnWithinM']:
        return out
    for it in DOOR:
        pr = K.project(eye, f, r, u, it['pos'])
        if pr is not None and 0 <= pr[0] < K.W and 0 <= pr[1] < K.H and not occluded(pr[0], pr[1], (it['pos'] - eye) @ f - 5.0):
            out.append({'id': it['id'], 'px': [round(pr[0], 2), round(pr[1], 2)], 'distM': round(pr[2], 1)})
    return out


def occluded(x, y, depth_m):
    xi, yi = int(x), int(y)
    return 0 <= xi < K.W and 0 <= yi < K.H and ZB[yi, xi] < depth_m


def _raster_z(cam, Pw, attrs, shade, acc):
    """L._raster with a depth test against the objects pass (translucent FX are depth-tested against opaque meshes)"""
    W, H = cam.W, cam.H
    for t in range(len(Pw)):
        pc = cam.to_cam(Pw[t])
        if (pc[:, 2] < 10).all():
            continue
        tris = [(pc, attrs[t])] if (pc[:, 2] >= 10).all() else L._clip_near(pc, attrs[t])
        for pcc, at in tris:
            sx = (pcc[:, 0] / pcc[:, 2] / cam.tx + 1) * 0.5 * W; sy = (1 - pcc[:, 1] / pcc[:, 2] / cam.ty) * 0.5 * H
            x0, x1 = int(max(0, math.floor(sx.min()))), int(min(W - 1, math.ceil(sx.max()))); y0, y1 = int(max(0, math.floor(sy.min()))), int(min(H - 1, math.ceil(sy.max())))
            if x1 < x0 or y1 < y0:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            d = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0])
            if abs(d) < 1e-9:
                continue
            l1 = ((X - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (Y - sy[0])) / d; l2 = ((sx[1] - sx[0]) * (Y - sy[0]) - (X - sx[0]) * (sy[1] - sy[0])) / d; l0 = 1 - l1 - l2
            m = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
            if not m.any():
                continue
            iz = 1 / pcc[:, 2]; w = l0[m] * iz[0] + l1[m] * iz[1] + l2[m] * iz[2]
            yy, xx = (Y[m] - 0.5).astype(int), (X[m] - 0.5).astype(int); vis = (1 / w) <= ZB[yy, xx] * 100.0
            if not vis.any():
                continue
            a = (l0[m][:, None] * at[0] * iz[0] + l1[m][:, None] * at[1] * iz[1] + l2[m][:, None] * at[2] * iz[2]) / w[:, None]
            np.add.at(acc, (yy[vis], xx[vis]), shade(a[vis], (1 / w)[vis]))


L._raster = _raster_z


class ChaseFxCam:
    """FLIGHT-01 FxCam at the chase eye: ship-local B frame cm (x forward, y left, z up)"""
    def __init__(self, eye_ship_cm, f_ship, u_ship):
        self.eye = L._bl(eye_ship_cm); self.f = L._bl(f_ship); u = L._bl(u_ship); r = np.cross(self.f, u); self.r = r / np.linalg.norm(r); self.u = np.cross(self.r, self.f)
        self.tx, self.ty, self.W, self.H = K.tx, K.ty, K.W, K.H

    def to_cam(self, Pw):
        d = Pw - self.eye; return np.stack([d @ self.r, d @ self.u, d @ self.f], -1)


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
        if dist > rng_m or x < -8 or x > K.W + 8 or y < -8 or y > K.H + 8 or occluded(x, y, (it['pos'] - eye) @ f - 3.0):
            continue
        fade = float(np.clip((rng_m - dist) / (0.1 * rng_m), 0, 1)); on = K.pulse(t, it.get('gate', 1), double=chase) if chase else K.pulse(t, 1, double=False)
        inten = g * fade * (steady + (1 - steady) * (1.0 if on else 0.0)); size = K.card_px(dist, px_range)
        if inten > 0:
            K.card(acc, x, y, size, it['rgb'], inten)
        drawn.append({'side': it['side'], 'gate': it.get('gate'), 'memberDeg': it.get('memberDeg'), 'px': [round(x, 1), round(y, 1)], 'distM': round(dist, 1),
                      'sizePx': round(size, 2), 'intensity': round(inten, 3), 'inWindow': bool(0 <= x < K.W and 0 <= y < K.H)})
    return drawn


def installed_buoys(acc, eye, f, r, u, t):
    """FLIGHT-01 as installed: beacon flash only (no steady part), fade 5-6 km; nearer than 1.5 km the LOD mesh is in the objects pass"""
    drawn = []
    for it in BUOYS:
        pr = K.project(eye, f, r, u, it['pos'])
        if pr is None:
            continue
        x, y, dist = pr
        if not (0 <= x < K.W and 0 <= y < K.H) or dist > 6000 or occluded(x, y, (it['pos'] - eye) @ f - 3.0):
            continue
        on = K.pulse(t, it['gate']); fade = float(np.clip((6000 - dist) / 1000., 0, 1))
        inten = P['exposure']['markerGain'] * K.MK['identification']['beaconEmissive'] * fade * (1.0 if on else 0.)
        if inten > 0:
            K.card(acc, x, y, K.card_px(dist), it['rgb'], inten)
        drawn.append({'gate': it['gate'], 'side': it['side'], 'distM': round(dist, 1), 'px': [round(x, 1), round(y, 1)]})
    return drawn


def layer(view, k):
    p = os.path.join(WORK, 'objects', view, 'k%05d.npz' % k)
    return np.load(p) if os.path.isfile(p) else None


k0, k1 = int(round(C['t0'] * FPS)), int(round(C['t1'] * FPS)); idx = list(range(k0, k1))
MO = PR['driftMotes']; MOTES = L.Motes(K, MO); OFFS = [np.zeros(3)]


def vdir(fr):
    v = np.array(fr['ship']['velocity']); s = np.linalg.norm(v); return v / s if s > 1e-6 else np.zeros(3)


def motes_z(offset, step, eye_rel, f, r, u, alpha):
    """Motes.layer with a per-mote depth test against the objects pass (no dust drawn through the hull)"""
    keep = MOTES.base.copy(); h = MO['halfBoxM']; rel1 = (keep - offset + h) % (2 * h) - h; ok = np.ones(len(keep), bool)
    for i in range(len(rel1)):
        d1 = rel1[i] - eye_rel; z = d1 @ f
        if z > 0.5:
            x, y = K.W / 2 + K.fpx * (d1 @ r) / z, K.H / 2 - K.fpx * (d1 @ u) / z; ok[i] = not occluded(x, y, z)
    MOTES.base = keep[ok]; g0 = MOTES.gain; MOTES.gain = g0[ok]
    try:
        return MOTES.layer(offset, step, eye_rel, f, r, u, alpha)
    finally:
        MOTES.base, MOTES.gain = keep, g0


for k in range(k0, k1 - 1):
    OFFS.append(OFFS[-1] + MOTES.vis_speed(FR[k]['speed']) * vdir(FR[k]) / FPS)
SL = PR['speedLinkedStreaks']; RATE, CLK = L.speed_clock(FR, k0, k1, FPS, SL)
if RANGE:
    idx = idx[RANGE[0]:RANGE[1]]
if LIST:
    idx = [k0 + j for j in json.load(open(LIST, encoding='utf-8')) if 0 <= j < k1 - k0]
LOGD = os.path.join(OUT, 'log'); os.makedirs(LOGD, exist_ok=True)
for k in idx:
    fr = FR[k]; t = fr['t']; c = CA[str(k)]; f = np.array(c['forward']); u = np.array(c['up']); r = np.cross(f, u); eye = np.array(c['eye']); j = k - k0
    sf, su = np.array(fr['ship']['forward']), np.array(fr['ship']['up']); sr = np.cross(sf, su)
    ob = layer('chase', k); rgba = ob['rgba'].astype(np.float64); ZB = ob['depth'].astype(np.float64); a = rgba[..., 3:4]
    K.fxcam = ChaseFxCam(c['eyeShipCm'], [f @ sf, f @ sr, f @ su], [u @ sf, u @ sr, u @ su])
    ph, p = fr['phase'], fr['progress']; sky = K.stars(f, r, u); bl, binfo = K.bodies_layer(eye, f, r, u); sky = sky + bl
    os_ = fr['oneShot']; ot = t - (T_ARR if os_ == 'ExitCompleted' else PT['cruise']); cv = fx_curves(ph, p)
    fx_c = L.fx_layer(K, cv, streak_clock=t, sheath_clock=t, oneshot=os_, ot=ot) if (sum(cv.values()) > 0 or os_) else 0.
    if SL['enabled'] and ph in ('cruise', 'exit'):
        cvp = dict(cv)
        if ph == 'exit':
            cvp['streaks'] = (1 - p) ** SL['exitIntensityPower']
        fx_p = L.fx_layer(K, cvp, streak_clock=CLK[j], sheath_clock=CLK[j], oneshot=os_, ot=ot, streak_len=max(SL['lengthMin'], RATE[j] ** SL['lengthPower']))
    else:
        fx_p = fx_c
    cur = sky * (1 - a) + rgba[..., :3]; prop = cur.copy(); lane_a = 0.
    lb = layer('chase-lane', k) if LN['enabled'] else None              # proposal lane buoy meshes (K-01 as holdout)
    if lb is not None:
        la = lb['rgba'].astype(np.float64); prop = prop * (1 - la[..., 3:4]) + la[..., :3]; lane_a = round(float(la[..., 3].sum()), 2)
    glow_c, glow_p = np.zeros_like(cur), np.zeros_like(cur)             # beacon cards ride on top of the meshes, depth-tested
    bc = installed_buoys(glow_c, eye, f, r, u, t); installed_buoys(glow_p, eye, f, r, u, t)
    mk = {'lane': [], 'beacon': [], 'laneMeshCoveragePx': lane_a, 'motesAlpha': 0., 'streakRate': round(RATE[j], 3) if ph in ('cruise', 'exit') else None}
    if ph not in ('cruise', 'exit') or t >= T_EXIT:
        if LN['enabled']:
            mk['lane'] = cards(glow_p, eye, f, r, u, t, LANE, LN['steady'], LN['visibleWithinM'], True, LN['pxRange'])
        if DB['enabled']:
            mk['beacon'] = cards(glow_p, eye, f, r, u, t, BEACONS, DB['steady'], DB['maxDistanceM'], False, DB['pxRange'])
    cur = cur + glow_c + fx_c; prop = prop + glow_p + fx_p
    if MO['enabled'] and ph in MO['phases']:
        start = T_ARR if ph == 'orbital_arrive' else 0.; alpha = min(1., (t - start) / MO['fadeInS']) if MO['fadeInS'] > 0 else 1.
        step = MOTES.vis_speed(fr['speed']) * vdir(fr) * MO['shutterS']
        prop = prop + motes_z(OFFS[j], step, eye - np.array(fr['ship']['position']), f, r, u, alpha); mk['motesAlpha'] = round(alpha, 3)
        mk['motesVisualSpeedMS'] = round(MOTES.vis_speed(fr['speed']), 2)
    stv = L.station_view(K, eye, f, r, u, DFR['origin'], P['current']['stationRadiusM'], P['current']['stationDrawnWithinM'])
    sid, plate, hm = HUD[ph]; ca = L.to_srgb(cur * (1 - hm) + plate * hm); cb = L.to_srgb(prop * (1 - hm) + plate * hm)
    im = Image.new('RGB', (K.W * 2, K.H + HDR + LBL), (10, 12, 14)); im.paste(Image.fromarray((ca * 255 + .5).astype(np.uint8)), (0, HDR + LBL))
    im.paste(Image.fromarray((cb * 255 + .5).astype(np.uint8)), (K.W, HDR + LBL)); d = ImageDraw.Draw(im)
    if BL['enabled']:
        d.text((14, 6), '%s · 追尾视角 · 样片 %.2f s' % (C['title'], j / FPS), font=F22, fill=(235, 235, 235))
        d.text((14, 38), 'CPU 重建样片，非实机；同机位（MAIN275 默认追尾：WayfarerOrbit 重建，臂长 31 m · 52°）、同速度、同曝光 · 速度 / 距离 / 阶段与 HUD 数字已遮，答案见 data/shot-table.md', font=F16, fill=(170, 170, 170))
    else:
        d.text((14, 6), '%s · 追尾视角 · 计划 %.2f s · %s · 速度 %.0f m/s · 距远望站 %.1f km' % (C['title'], t, PHASE_ZH.get(ph, ph), fr['speed'], fr['distanceToDestinationM'] / 1e3), font=F22, fill=(235, 235, 235))
        d.text((14, 38), 'CPU 重建样片，非实机；同机位、同速度、同曝光 · HUD 取自 MAIN275 外视角静帧 %s' % sid, font=F16, fill=(170, 170, 170))
    d.text((14, HDR + 4), '关 · 现有表现（MAIN275 航线、姿态与追尾相机 + 现装 FLIGHT-01 规则 + MAIN279 星图）', font=F18, fill=(200, 200, 200))
    d.text((K.W + 14, HDR + 4), '开 · 建议表现（只加：流线随实速 · 进近浮标门 · 目的地信标）', font=F18, fill=(255, 214, 140))
    d.line([(K.W, HDR), (K.W, K.H + HDR + LBL)], fill=(60, 64, 70), width=2)
    im.save(os.path.join(OUT, '%04d.png' % j))
    json.dump({'frame': j, 'k': k, 't': t, 'phase': ph, 'progress': p, 'speed': fr['speed'], 'distanceM': fr['distanceToDestinationM'], 'attitudeRateDegS': fr['attitudeRateDegS'],
               'oneShot': os_, 'bodies': binfo, 'cameraShipCm': c['eyeShipCm'], 'objectsAlphaMean': round(float(a.mean()), 4), 'station': stv, 'stationRefs': station_refs(eye, f, r, u), 'installedBuoysDrawn': bc, 'proposal': mk},
              open(os.path.join(LOGD, '%04d.json' % j), 'w', encoding='utf-8'), ensure_ascii=False)
    print('FM_CHASE_RENDER', CLIP, j, round(t, 3), ph, len(mk['lane']), len(mk['beacon']), flush=True)
L.gather_log(OUT, k1 - k0)                                            # frames.json from every per-frame log present (ranges may run apart)
