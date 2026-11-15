# ART-SHIP-C03 candidate-p25-cockpit-lighting (Claude, MAIN523): read-only DIRECT-light map (no bounce, no render) for three configurations at
# the three engineering cameras (approach / seated / stairs, ship cm = capture camera - 98.5 Z): installed baseline, the rejected MAIN521 spot, and
# the P25 candidate. Per first-hit class: mean / p95 direct lux (UE candela, inverse square with the radius window, squared cone falloff, shadow ray
# to the light against the installed meshes; fixtures do not cast shadows), share below 0.02 lux ("no direct light"), and the ceiling-liner maximum
# (hotspot). The candela values follow WayfarerVesselInterior.cpp (sourceIntensity x LampScale from DefaultGame.ini). This is not a brightness proof.
# Usage: run_bl.ps1 -Script p25_light_map.py -ScriptArgs "<configs json>|<ship>|<out json>"
import bpy, sys, os, json, math
from mathutils import Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; CFG, SHIP, OUTF = ARGS[0], ARGS[1], ARGS[2]
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
def imp(path, tag):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1; o = new[0]; o.name = tag; return o
imp(os.path.join(SHIP, 'candidate-p22-cockpit-surfaces', 'fbx', 'SM_C03_Interior.fbx'), 'Interior'); H = imp(os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx'), 'Hull')
imp(os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Glass.fbx'), 'Glass'); imp(os.path.join(SHIP, 'candidate-p8-interior-material', 'fbx', 'SM_C03_Deck.fbx'), 'Deck'); imp(os.path.join(SHIP, 'candidate-p24-cockpit-joints', 'fbx', 'SM_C03_CockpitClosure.fbx'), 'Closure')
for k in ('SM_C03_Cooling_A', 'SM_C03_Cooling_B'): imp(os.path.join(SHIP, 'candidate-p16-coldchain-detail', 'fbx', k + '.fbx'), k)
FR = json.load(open(os.path.join(SHIP, 'candidate-p17-cockpit-detail', 'reports', 'fbx-report.json'), encoding='utf-8'))['pieces']; IP = {}
for p, r in FR.items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): IP[f] = p
MW = H.matrix_world.copy(); W = lambda p: MW @ Vector((p[0], -p[1], p[2])); MI = MW.inverted(); s = (W((100, 0, 0)) - W((0, 0, 0))).length / 100
UEp = lambda v: (lambda q: Vector((q.x, -q.y, q.z)))(MI @ v); UEd = lambda v: (lambda q: Vector((q.x, -q.y, q.z)))(MI.to_3x3() @ v)
CFGS = json.load(open(CFG, encoding='utf-8')); dg = bpy.context.evaluated_depsgraph_get()
def cls(ob, fi, slot, P):
    if ob.name == 'Interior':
        p = IP.get(fi, '')
        if slot == 'mat_0003': return 'screens'
        if p in ('pilot_seat_base', 'pilot_seat_back'): return 'seat'
        if p == 'instrument_console': return 'console'
        if p.endswith('_support'): return 'supports'
        if p == 'inner_liner': return 'header' if P.x > 845 else ('ceiling' if P.z > 280 else 'wallLiner')
        if p == 'windshield_reveal': return 'reveal'
        return 'interiorOther'
    if ob.name == 'Deck': return 'stairs' if (455 <= P.x <= 665 and abs(P.y) <= 62) else 'deck'
    return {'Glass': 'glass', 'Hull': 'hull', 'Closure': 'closure'}.get(ob.name, 'other')
def E(lt, P, n):
    v = Vector(lt['pos']) - P; dcm = v.length; l = v / dcm; c = n.dot(l)
    if c <= 0 or dcm >= lt['range']: return 0.0
    cone = 1.0
    if lt['type'] == 'spot':
        cc = (-l).dot(Vector(lt['dir']).normalized()); co, ci = math.cos(math.radians(lt['outer'])), math.cos(math.radians(lt['inner'])); cone = min(1, max(0, (cc - co) / (ci - co))) ** 2
        if cone <= 0: return 0.0
    o = W(P); t = W(lt['pos']); dd = t - o; hit, *_ = SC.ray_cast(dg, o + dd.normalized() * 0.003 * s * 100, dd.normalized(), distance=dd.length - 0.006 * s * 100)
    if hit: return 0.0
    dm = dcm / 100.0; win = max(0.0, 1 - (dcm / lt['range']) ** 4) ** 2; return lt['cd'] / (dm * dm + 1e-4) * win * c * cone
CAMS = {'approach': ([760.0, -110.0, 262.0], 39.173658, -32.747418), 'seated': ([842.0, 0.0, 220.0], 0.0, 0.0), 'stairs': ([550.0, -70.0, 132.0], 14.534455, 17.51024)}
th = math.tan(math.radians(38)); tv = th * 9 / 16; OUT = {'configs': {k: v for k, v in CFGS.items()}, 'cameras': CAMS, 'views': {}}
HITS = {}
for vn, (eye, yaw, pitch) in CAMS.items():
    y, pt = math.radians(yaw), math.radians(pitch); f = Vector((math.cos(pt) * math.cos(y), math.cos(pt) * math.sin(y), math.sin(pt)))
    e = W(eye); fw = W(Vector(eye) + f * 100) - e; rot = fw.normalized().to_track_quat('-Z', 'Y').to_matrix(); rows = []
    for j in range(90):
        for i in range(160):
            d = (rot @ Vector((((i + .5) / 160 * 2 - 1) * th, -(((j + .5) / 90 * 2 - 1) * tv), -1))).normalized(); hit, loc, nrm, fi, ob, _ = SC.ray_cast(dg, e, d)
            if not hit: continue
            slot = ob.material_slots[ob.data.polygons[fi].material_index].material.name.split('.')[0] if ob.material_slots else ''; P = UEp(loc); n = UEd(nrm).normalized(); dv = UEd(d)
            if n.dot(dv) > 0: n = -n
            c = cls(ob, fi, slot, P)
            if c in ('glass', 'hull', 'other'): continue
            rows.append((c, P, n))
    HITS[vn] = rows
for cn, lights in CFGS.items():
    OUT['views'][cn] = {}
    for vn, rows in HITS.items():
        acc = {}
        for c, P, n in rows:
            e = sum(E(lt, P, n) for lt in lights); acc.setdefault(c, []).append(e)
        res = {}
        for c, v in acc.items():
            v = sorted(v); res[c] = {'rays': len(v), 'meanLux': round(sum(v) / len(v), 4), 'p95Lux': round(v[int(0.95 * (len(v) - 1))], 4), 'maxLux': round(v[-1], 3), 'shareBelow0p02': round(sum(1 for x in v if x < 0.02) / len(v), 3)}
        allv = [x for c, v in acc.items() for x in v]
        res['_all'] = {'rays': len(allv), 'shareBelow0p02': round(sum(1 for x in allv if x < 0.02) / max(1, len(allv)), 3)}
        OUT['views'][cn][vn] = res
json.dump(OUT, open(OUTF, 'w', encoding='utf-8', newline='\n'), indent=1)
for cn in CFGS:
    for vn in CAMS:
        r = OUT['views'][cn][vn]; print('P25_MAP', cn, vn, {c: (v['meanLux'], v.get('maxLux'), v['shareBelow0p02']) for c, v in r.items() if c != '_all'}, 'allDark', r['_all']['shareBelow0p02'])
