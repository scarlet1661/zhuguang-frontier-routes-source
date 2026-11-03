# ART-COMBAT-08 MAIN333 (Claude): the conflict frames - lane lights and the GP007 in the same seat / chase view as the rendezvous lamps - on the
# installed drill track. Runs the scene setup of rv_render.py (staging-p0 source, copied unchanged next to this file) and adds:
#   track     rv_sim.py branch D (engineer dispatched, never trimmed): the damaged ship spins, so the window turns past the lanes and the GP007
#             (cf_scan.py: lanes + enemy 31.8-34.7 s, zone + lanes 40.6-41.8 s; the zone and the enemy never share a view on any branch)
#   K1 33.86 s  lanes 9 / 10 and the GP007 (1.8 km) in view, the zone behind the ship - A and C are the same picture, rendered once as C
#   K2 41.44 s  the zone and lane gate 13 in view, the GP007 behind - A (dark phase) and C (lit phase); in the seat the left window pillar
#               crosses the triangle at this instant (an occlusion condition, kept)
#   K3 43.90 s  seat only: the triangle clear of the pillar near the window centre, lane gate 14 at the right edge - A and C
#   (resume: frames already in <work>/renders are kept)
#   lanes     installed slots 0..3: gates Nearest-1 (slot gate 1: double flash) and Nearest (slot gate 2), (g x 300, +/-52, -12) m, amber left /
#             teal right, base 1 / flash 6 at their phase T = fmod(t + gate x .25, 1); same buoy, LOD and far card rules as the zone lamps
#   enemy     GP007-P2 LOD0 parts of the C01 scene, weapons deployed (C01 hinge pose, as ART-COMBAT-04), at the sim raider, turned to the drill's
#             frozen Incoming.Aim (PresentInterceptor); no lights. Its installed red corner marker is drawn by cf_compose.py.
#   ship      as rv_render.py, except a side with no capacity has no fan glow (WayfarerDrivePlumes330.inl: Gain = Capacity > 0 ? .15 + .85 O : 0).
# Writes <work>/renders/<seat|chase>-<k1|k2>-<A|C>-<720|1080>.png and <work>/data/conflict.json.
# Usage: blender -b <frozen C01 blend> --python cf_render.py -- <C01 source dir> <GP010 source dir> <游戏 root> <work dir> [tests]
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); RV = os.path.join(HERE, 'rv_render.py')
ns = {'__name__': 'rv_render_setup', '__file__': RV}
exec(compile(open(RV, encoding='utf-8').read().split("if MODE == 'calib':")[0], RV, 'exec'), ns)
globals().update({k: v for k, v in ns.items() if not k.startswith('__')})
TESTS = 'tests' in sys.argv[sys.argv.index('--') + 1:]
ns['SAMPLES'] = SIM['samples']['D']; SAMPLES = ns['SAMPLES']
SCAN = json.load(open(os.path.join(WORK, 'data', 'scan.json'), encoding='utf-8')); AIM = SCAN['enemyAim']
MOMENTS = [('k1', '航道灯与敌艇同框（接应在船后）', 33.86, ['C']), ('k2', '接应与航道灯同框', 41.44, ['A', 'C', 'C2']), ('k3', '接应离开立柱、航道灯在窗右', 43.90, ['A', 'C', 'C2'])]
# C2 = C plus the existing far halo card at each rendezvous lamp head (+276 cm, 80 cm toward the eye so the body cannot hide it) from 400 m out
# (LOD1 band too), 6 px minimum: between 400 and 1500 m the LOD1
# lamp head (48 cm) is under 1 px in both views, so C alone shows faint specks there - fainter than at 3 km, where the halo card applies.
HALO_FROM_M = 400.0
MOMENT_CAMS = {'k1': ('seat', 'chase'), 'k2': ('seat', 'chase'), 'k3': ('seat',)}     # k3: in the seat the left pillar crosses the k2 triangle
ASM7 = json.load(open(os.path.join(ROOT, C.PKG['GP007-P1'], 'assembly.json'), encoding='utf-8')); HINGE = ASM7['hinges']
GP7 = {comp: bpy.data.objects['SM_GP007_%s_LOD0' % comp] for comp in ASM7['components']}
M_ = np.diag([1.0, -1.0, 1.0])
REP2 = {'generator': 'cf_render.py (scene setup: rv_render.py)', 'branch': 'D', 'moments': MOMENTS, 'enemyAim': AIM, 'frames': {}}


def mat_B(R_ue, t_ue):
    R = M_ @ np.asarray(R_ue) @ M_; t = M_ @ np.asarray(t_ue, float); m = Matrix.Identity(4)
    for i in range(3):
        for j in range(3): m[i][j] = R[i, j]
        m[i][3] = t[i]
    return m


def gp007(c, P, Rn):
    """ART-COMBAT-04 rf_render.py gp007(): GP007-P2 LOD0 parts, bay doors open 90 deg, barrels run out"""
    root = mat_B(Rn, P)
    for comp, tpl in GP7.items():
        pose = Matrix.Identity(4)
        if comp in HINGE:
            h = HINGE[comp]; hb = Vector(np.array(h['pointCm']) * [1, -1, 1])
            if h['type'] == 'revolute':
                sign = 1.0 if comp.endswith('_l') else -1.0; pose = Matrix.Translation(hb) @ Matrix.Rotation(math.radians(90.0 * sign), 4, 'X') @ Matrix.Translation(-hb)
            else:
                pose = Matrix.Translation(Vector((h['rangeCm'][1], 0.0, 0.0)))
        ob = bpy.data.objects.new('CF_GP007_%s' % comp, tpl.data); c.objects.link(ob); ob.matrix_world = root @ pose @ tpl.matrix_world


def lane_lamps(s, R, t):
    """installed PlaceBuoys slots 0..3 on a TwinDrive drill: gate Nearest-1 in slots 0 / 1 (slot gate 1), Nearest in 2 / 3 (slot gate 2)"""
    n = math.floor(s['hp'][0] / 300.0); out = []
    for gslot, g in ((1, n - 1), (2, n)):
        T = math.fmod(t + gslot * 0.25 + 1000.0, 1.0); inten = 6.0 if (T < 0.18 or (gslot == 1 and 0.35 <= T < 0.53)) else 1.0
        for side, y, rgb in (('left', -52.0, AMBER), ('right', 52.0, TEAL)):
            world = np.array([g * 300.0, y, -12.0]); local = R.T @ (world - np.array(s['hp'])) * 100.0
            out.append({'side': 'lane%d_%s' % (g, side), 'id': 'range/lane/%d/%s' % (g, side), 'gate': g, 'slotGate': gslot, 'phase': T, 'worldM': world.tolist(),
                        'shipLocalCm': local.tolist(), 'rgb': rgb, 'intensity': inten})
    return out


def ship_layer2(key, s, o_port, o_stbd, eye, c):
    drawn = []
    for side, o, cap in (('port', o_port, s['port']), ('stbd', o_stbd, s['stbd'])):
        glow = (FAN['idle'] + (1 - FAN['idle']) * o) if cap > 0 else 0.0
        if glow > 0: mesh('CF_%s_fan_%s' % (key, side), *disc_geom(NOZ[side]), c, emission_mat('CF_%s_fan_%s_m' % (key, side), FAN['rgb'], FAN['strength100'] * glow))
        drawn.append('%s fan %.3f' % (side, glow))
        if o > 1e-4:
            Lf, Wf = 0.45 + 0.55 * o, 0.8 + 0.2 * o; mat = additive_mat('CF_%s_plume_%s_m' % (key, side), THRUST_IMG, TINT, I100 * o); p = NOZ[side] + EXH * 1.5
            sprite('CF_%s_sprite_%s' % (key, side), p, EXH, eye, 300.0 * SCALE * Lf, 110.0 * SCALE * Wf, mat, c); cone('CF_%s_cone_%s' % (key, side), p, EXH, Lf, Wf, mat, c)
            drawn.append('%s plume %.3f' % (side, o))
    decal_mesh('CF_%s_decal_hull' % key, DV, DF, c); dv, df = disc_geom(NOZ['port']); decal_mesh('CF_%s_decal_glow' % key, dv, df, c); drawn.append('breach decal')
    return drawn


if 'diag' in sys.argv[sys.argv.index('--') + 1:]:
    # MAIN334 independent diagnostic composition (NOT the drill track): the real branch-A instant 27.94 s (zone 1.99 km dead ahead, C lit,
    # trimmed 39 %) with two diagnostic elements added so that lane gates, the rendezvous triangle and the GP007 share one view:
    #   lanes  three approach gates in front of the zone at X 4500 / 4200 / 3900 m (+/-52, -12 m), flashing by the installed approach rule
    #          (PlaceBuoys: gate 1 nearest the target double flash, T = fmod(Clock + gate x .25, 1)); in the drill they are never ahead
    #   enemy  the GP007 1.2 km ahead at bearing +10 deg, elevation +3 deg, crossing at 125 m/s on heading -100 deg (ship axes);
    #          on the drill track it is dead astern (bearing 180 deg) at 2.4 - 1.33 km
    DG = {'t': 27.94, 'branch': 'A', 'lanes': [(1, 4500.0), (2, 4200.0), (3, 3900.0)], 'enemy': {'rangeM': 1200.0, 'bearingDeg': 10.0, 'elevationDeg': 3.0, 'headingDeg': -100.0, 'speedMs': 125.0}}
    ns['SAMPLES'] = SIM['samples']['A']; t = DG['t']; s, entered, R, o_port, o_stbd = frame_state(t, 'diag'); hp = np.array(s['hp'])
    e = DG['enemy']; b, el = math.radians(e['bearingDeg']), math.radians(e['elevationDeg'])
    enemy_local = np.array([math.cos(el) * math.cos(b), math.cos(el) * math.sin(b), math.sin(el)]) * e['rangeM'] * 100.0
    en = coll('RV_dg_enemy'); gp007(en, enemy_local, rotm(e['headingDeg'], 0.0))
    lanes = []
    for gate, X in DG['lanes']:
        T = math.fmod(t + gate * 0.25 + 1000.0, 1.0); inten = 6.0 if (T < 0.18 or (gate == 1 and 0.35 <= T < 0.53)) else 1.0
        for side, y, rgb in (('left', -52.0, AMBER), ('right', 52.0, TEAL)):
            world = np.array([X, y, -12.0]); lanes.append({'side': 'gate%d_%s' % (gate, side), 'gate': gate, 'phase': T, 'worldM': world.tolist(),
                                                            'shipLocalCm': (R.T @ (world - hp) * 100.0).tolist(), 'rgb': rgb, 'intensity': inten})
    zone = lamps_for('C', s, R, entered, t); DREP = {'generator': 'cf_render.py diag', 'diagnostic': DG, 'frames': {}}
    for cn, cd in CAMS.items():
        place(cd); set_ship_visible(cn == 'chase')
        sh = coll('RV_dg_%s_ship' % cn) if cn == 'chase' else None
        drawn = ship_layer2('dg_%s' % cn, s, o_port, o_stbd, cd['eyeUe'], sh) if sh else []
        for size in SIZES:
            c = coll('RV_dg_%s_%d' % (cn, size[1]))
            for c2 in bpy.data.collections:
                if c2.name.startswith('RV_') and c2.name not in ('RV_base', c.name, en.name) and not (sh and c2.name == sh.name): c2.hide_render = True
            zinfo = build_beacons(c.name + '_z', 'C', zone, cd, size, c); linfo = build_beacons(c.name + '_l', 'A', lanes, cd, size, c)
            c.hide_render = False; en.hide_render = False
            if sh: sh.hide_render = False
            SC.render.resolution_x, SC.render.resolution_y = size; bpy.context.view_layer.update()
            name = '%s-diag-C-%d.png' % (cn, size[1]); lamp_px = lambda L: screen(np.array(L['shipLocalCm']) + [0, 0, 276.0])
            DREP['frames'][name] = {'camera': cn, 't': s['t'], 'size': list(size), 'stage': s['stage'], 'speed': s['speed'], 'outputs': [o_port, o_stbd], 'zoneDistanceM': float(np.linalg.norm(GATE - hp)),
                                    'lamps': [{**i, 'lampPx': lamp_px(i)} for i in zinfo], 'lanes': [{**i, 'lampPx': lamp_px(i)} for i in linfo], 'enemyLocalCm': enemy_local.tolist(),
                                    'enemyPx': screen(enemy_local), 'enemyDistM': float(np.linalg.norm(enemy_local - np.array(cd['eyeUe'])) / 100.0), 'ship': drawn}
            if not TESTS and not os.path.exists(os.path.join(WORK, 'renders', name)):
                render(os.path.join(WORK, 'renders', name), size); print('DG_RENDER', name, [(i['side'], i['lod'], i['farPx'], i['shownIntensity']) for i in zinfo + linfo], flush=True)
            c.hide_render = True
        if sh: sh.hide_render = True
    json.dump(DREP, open(os.path.join(WORK, 'data', 'diag.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float); print('DG_RENDER_OK', flush=True); sys.exit(0)

for key, label, t, variants in MOMENTS:
    s, entered, R, o_port, o_stbd = frame_state(t, key); hp = np.array(s['hp'])
    enemy_local = R.T @ (np.array(s['rp']) - hp) * 100.0; Rn = R.T @ rotm(AIM['yawDeg'], AIM['pitchDeg'])
    en = coll('RV_cf_%s_enemy' % key); gp007(en, enemy_local, Rn)
    lanes = lane_lamps(s, R, t)
    for cn, cd in CAMS.items():
        if cn not in MOMENT_CAMS[key]: continue
        place(cd); set_ship_visible(cn == 'chase')
        sh = coll('RV_cf_%s_%s_ship' % (cn, key)) if cn == 'chase' else None
        drawn = ship_layer2('%s_%s' % (cn, key), s, o_port, o_stbd, cd['eyeUe'], sh) if sh else []
        for var in variants:
            zone = lamps_for('C' if var == 'C2' else var, s, R, entered, t)
            for size in SIZES:
                c = coll('RV_cf_%s_%s_%s_%d' % (cn, key, var, size[1]))
                for c2 in bpy.data.collections:
                    if c2.name.startswith('RV_') and c2.name not in ('RV_base', c.name, en.name) and not (sh and c2.name == sh.name): c2.hide_render = True
                zinfo = build_beacons(c.name + '_z', 'C' if var == 'C2' else var, zone, cd, size, c); linfo = build_beacons(c.name + '_l', 'A', lanes, cd, size, c)
                if var == 'C2':
                    for L in zinfo:
                        if L['lod'] in ('LOD0', 'LOD1') and L['eyeDistM'] > HALO_FROM_M and L['shownIntensity'] > 0:
                            wpp = 2.0 * L['eyeDistM'] * 100.0 * math.tan(math.radians(cd['fovHDeg']) / 2) / size[0]; px = min(max(LOD['cardCm'] / wpp, 6.0), LOD['farMaxPx'])
                            head = np.array(L['shipLocalCm']) + [0, 0, 276.0]; to_eye = np.array(cd['eyeUe']) - head; head = head + to_eye / np.linalg.norm(to_eye) * 80.0
                            far_card('%s_z_%s_halo' % (c.name, L['side']), head, cd['eyeUe'], px * wpp, L['rgb'], L['shownIntensity'], c); L['farPx'] = px   # at the lamp head, clear of the body
                c.hide_render = False; en.hide_render = False
                if sh: sh.hide_render = False
                SC.render.resolution_x, SC.render.resolution_y = size; bpy.context.view_layer.update()
                name = '%s-%s-%s-%d.png' % (cn, key, var, size[1]); lamp_px = lambda L: screen(np.array(L['shipLocalCm']) + [0, 0, 276.0])
                REP2['frames'][name] = {'camera': cn, 'moment': key, 'label': label, 't': s['t'], 'variant': var, 'size': list(size), 'stage': s['stage'], 'yaw': s['yaw'],
                                        'speed': s['speed'], 'outputs': [o_port, o_stbd], 'zoneDistanceM': float(np.linalg.norm(GATE - hp)), 'zoneCentrePx': screen(R.T @ (GATE - hp) * 100.0),
                                        'lamps': [{**i, 'lampPx': lamp_px(i)} for i in zinfo], 'lanes': [{**i, 'lampPx': lamp_px(i)} for i in linfo],
                                        'enemyPx': screen(enemy_local), 'enemyDistM': float(np.linalg.norm(enemy_local - np.array(cd['eyeUe'])) / 100.0), 'ship': drawn}
                if not TESTS and not os.path.exists(os.path.join(WORK, 'renders', name)):
                    render(os.path.join(WORK, 'renders', name), size)
                    print('CF_RENDER', name, [(i['side'], i['lod'], i['shownIntensity']) for i in zinfo + linfo], flush=True)
                c.hide_render = True
        if sh: sh.hide_render = True
    en.hide_render = True
json.dump(REP2, open(os.path.join(WORK, 'data', 'conflict.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('CF_RENDER_OK', len(REP2['frames']), flush=True)
