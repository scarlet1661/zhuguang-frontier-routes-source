# ART-SHIP-C03 MAIN517 backup (Claude): read-only cockpit light calibration map. NO render, no asset edit.
# Lights = the installed bindings rows cockpit_ambient / helm_stair with the runtime conversion of WayfarerVesselInterior.cpp (lines 94-100):
# candela = sourceIntensity x LampScale (DefaultGame.ini [WayfarerLighting], fixture scale by preset tag, else the role scale), inverse-square with the
# UE radius window, spot inner 50 / outer max(cone / 2, 78) deg with UE's squared cone falloff. For each camera ray (320 x 180) that hits a cockpit
# class (liner, reveal, console, seat, screens, supports, deck), the direct illuminance from each light: facing (n.L of the side the camera sees),
# occlusion (shadow ray against the installed geometry), distance, cone. Usage: run_bl.ps1 -Script p23_light_scope.py -ScriptArgs "<out json>|<ship>|<bindings>|<ini>|<dx dy dz or ->"
import bpy, sys, os, json, math, re
from mathutils import Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; OUTF, SHIP, BIND, INI, AIM = ARGS[0], ARGS[1], ARGS[2], ARGS[3], ARGS[4]
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
def imp(path, tag):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1; o = new[0]; o.name = tag; return o
P17 = os.path.join(SHIP, 'candidate-p17-cockpit-detail')
imp(os.path.join(SHIP, 'candidate-p22-cockpit-surfaces', 'fbx', 'SM_C03_Interior.fbx'), 'Interior'); H = imp(os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx'), 'Hull')
imp(os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Glass.fbx'), 'Glass'); imp(os.path.join(SHIP, 'candidate-p8-interior-material', 'fbx', 'SM_C03_Deck.fbx'), 'Deck')
for k in ('SM_C03_Cooling_A', 'SM_C03_Cooling_B'): imp(os.path.join(SHIP, 'candidate-p16-coldchain-detail', 'fbx', k + '.fbx'), k)
FR = json.load(open(os.path.join(P17, 'reports', 'fbx-report.json'), encoding='utf-8'))['pieces']; IP = {}
for p, r in FR.items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): IP[f] = p
MW = H.matrix_world.copy(); W = lambda p: MW @ Vector((p[0], -p[1], p[2])); MI = MW.inverted(); s = (W((100, 0, 0)) - W((0, 0, 0))).length / 100
UEv = lambda v: (lambda q: Vector((q.x, -q.y, q.z)))(MI.to_3x3() @ v)
ini = open(INI, encoding='utf-8-sig').read(); sec = ini[ini.index('[WayfarerLighting]'):]; sec = sec[:sec.index('\n[', 1)] if '\n[' in sec[1:] else sec
KV = {m.group(1): m.group(2).strip() for m in re.finditer(r'^\s*([A-Za-z_0-9]+)\s*=\s*([^;\r\n]+)', sec, re.M)}
ROLE = {'02231': 'Cockpit', '01238': 'Cockpit', '01239': 'Cockpit'}
def lamp_scale(preset):
    part = preset.replace('light_', ''); fx = KV.get('FixtureScale_' + part)
    if KV.get('WorklightEnabled', 'False').lower() == 'true':
        if fx: return float(fx), 'FixtureScale_' + part
        return float(KV['CockpitIntensityScale']), 'CockpitIntensityScale (role Cockpit)'
    return float(KV['CabinIntensityScale']), 'CabinIntensityScale'
B = json.load(open(BIND, encoding='utf-8')); L = {r['id']: r for r in B['scene']['lights'] if r['id'] in ('cockpit_ambient', 'helm_stair')}
LIGHTS = {}
for k, r in L.items():
    sc, why = lamp_scale(r['preset']); d = Vector(r['direction'])
    if k == 'helm_stair' and AIM != '-': d = Vector([float(x) for x in AIM.split()]).normalized()
    LIGHTS[k] = {'pos': Vector(r['position']), 'dir': d, 'cd': r['sourceIntensity'] * sc, 'range': r['rangeCm'], 'type': r['type'], 'inner': 50.0, 'outer': max(r['coneDegrees'] / 2, 78.0), 'scale': sc, 'scaleKey': why, 'source': r['sourceIntensity']}
dg = bpy.context.evaluated_depsgraph_get()
def E_from(lt, P, n):
    v = lt['pos'] - P; dcm = v.length; l = v / dcm; cosi = n.dot(l)
    if cosi <= 0: return 0.0, 'backfacing'
    if dcm >= lt['range']: return 0.0, 'outOfRange'
    cone = 1.0
    if lt['type'] == 'spot':
        c = (-l).dot(lt['dir']); co, ci = math.cos(math.radians(lt['outer'])), math.cos(math.radians(lt['inner'])); cone = min(1, max(0, (c - co) / (ci - co))) ** 2
        if cone <= 0: return 0.0, 'outsideCone'
    o = W(P * 1.0); tgt = W(lt['pos']); dd = (tgt - o); hit, loc, *_ = SC.ray_cast(dg, o + dd.normalized() * 0.002 * s * 100, dd.normalized(), distance=dd.length - 0.004 * s * 100)
    if hit: return 0.0, 'occluded'
    dm = dcm / 100.0; window = max(0.0, 1 - (dcm / lt['range']) ** 4) ** 2
    return lt['cd'] / (dm * dm + 1e-4) * window * cosi * cone, 'lit'
VIEWS = json.load(open(os.path.join(SHIP, 'candidate-p22-cockpit-surfaces', 'data', 'views.json'), encoding='utf-8-sig'))
th = math.tan(math.radians(76) / 2); tv = th * 9 / 16; OUT = {'lights': {k: {kk: (list(vv) if isinstance(vv, Vector) else vv) for kk, vv in v.items()} for k, v in LIGHTS.items()}, 'aim': AIM, 'views': {}}
def cls(ob, fi, slot):
    if ob.name == 'Interior':
        p = IP.get(fi, '')
        if slot == 'mat_0003': return 'screens'
        if p in ('pilot_seat_base', 'pilot_seat_back'): return 'seat'
        if p == 'instrument_console': return 'console'
        if p.endswith('_support'): return 'supports'
        return {'inner_liner': 'liner', 'windshield_reveal': 'reveal'}.get(p, 'interiorOther')
    return {'Deck': 'deck', 'Glass': 'glass', 'Hull': 'hull'}.get(ob.name, 'other')
for vn, v in VIEWS.items():
    eye = W(v['eye']); rot = (W(v['target']) - eye).normalized().to_track_quat('-Z', 'Y').to_matrix(); acc = {}
    for j in range(180):
        for i in range(320):
            d = (rot @ Vector((((i + .5) / 320 * 2 - 1) * th, -(((j + .5) / 180 * 2 - 1) * tv), -1))).normalized(); hit, loc, nrm, fi, ob, _ = SC.ray_cast(dg, eye, d)
            if not hit: continue
            slot = ob.material_slots[ob.data.polygons[fi].material_index].material.name.split('.')[0] if ob.material_slots else ''; c = cls(ob, fi, slot)
            if c in ('glass', 'hull', 'other'): continue
            n = UEv(nrm).normalized(); dv = UEv(d)
            if n.dot(dv) > 0: n = -n                                                    # the side the camera sees
            P = UEv(loc - Vector((0, 0, 0))) if False else (lambda q: Vector((q.x, -q.y, q.z)))(MI @ loc)
            a = acc.setdefault(c, {'n': 0, 'nz': [], 'E': {k: [] for k in LIGHTS}, 'state': {k: {} for k in LIGHTS}, 'x': [], 'z': []})
            a['n'] += 1; a['nz'].append(n.z); a['x'].append(P.x); a['z'].append(P.z)
            for k, lt in LIGHTS.items():
                e, st = E_from(lt, P, n); a['E'][k].append(e); a['state'][k][st] = a['state'][k].get(st, 0) + 1
    OUT['views'][vn] = {c: {'rays': a['n'], 'meanNormalZ': round(sum(a['nz']) / a['n'], 3), 'ueX': [round(min(a['x']), 1), round(max(a['x']), 1)], 'ueZ': [round(min(a['z']), 1), round(max(a['z']), 1)],
                            'lux': {k: {'mean': round(sum(a['E'][k]) / a['n'], 4), 'max': round(max(a['E'][k]), 4)} for k in LIGHTS}, 'luxBothMean': round(sum(sum(a['E'][k]) for k in LIGHTS) / a['n'], 4),
                            'state': a['state']} for c, a in acc.items()}
json.dump(OUT, open(OUTF, 'w', encoding='utf-8', newline='\n'), indent=1); print('P23_LIGHT_DONE', json.dumps({vn: {c: [v2['rays'], v2['luxBothMean'], v2['meanNormalZ']] for c, v2 in v.items()} for vn, v in OUT['views'].items()}))
