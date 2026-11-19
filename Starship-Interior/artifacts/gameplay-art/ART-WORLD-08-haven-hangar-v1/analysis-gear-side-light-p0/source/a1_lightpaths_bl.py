# MAIN687 light-path check (Claude): the six haven spot lights (SourceData/RuntimeWorld/ship.json; pose as install_runtime_world.py: position UE =
# (m11, m3, m7) x 100, forward = (m10, m2, m6); attenuation = range x 100 cm; outer half-angle = spotAngle / 2; runtime candela = intensity x scale
# from WayfarerLighting.cpp + DefaultGame.ini) against the near-side front / rear gear casings and shoe tops of K-01 (SourceData manifest, ship frame =
# world at the haven berth). Per light x target: share of sample points inside range, inside the cone, unblocked; first occluder by count; and two
# vertical section cuts (hull / floor / wall) through the nearest high-bay light and each gear. Usage: run_bl.ps1 -Script a1_lightpaths_bl.py -ScriptArgs "<src dir>|<game root>|<out dir>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SRC, G, OUT = A[:3]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, SRC); sys.dont_write_bytecode = True; import k1_fbx
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; B = lambda ue: Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0)); UEp = lambda v: np.array([v.x * 100, -v.y * 100, v.z * 100])
INFO = {}; GEO = {}
def load(SD, filt, tag):
    MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8-sig')); byfbx = {}
    for p in MAN['parts']:
        if p.get('fbx') and p.get('slots') and filt(p): byfbx.setdefault(p['fbx'], []).append(p)
    for fb, plist in sorted(byfbx.items()):
        models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
        for p in plist:
            mm = models.get(p['id'])
            if mm is None: continue
            me = bpy.data.meshes.new(p['id']); V = mm['V']; me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
            me.loops.add(len(mm['corners'])); me.loops.foreach_set('vertex_index', mm['corners'].astype(np.int32)); me.polygons.add(len(mm['starts'])); me.polygons.foreach_set('loop_start', mm['starts'].astype(np.int32))
            me.update(calc_edges=True); me.validate(verbose=False); o = bpy.data.objects.new(p['id'], me); SC.collection.objects.link(o); o.location = B(p['origin'])
            INFO[p['id']] = {'tag': tag, 'name': p['name'], 'sourcePath': p['sourcePath']}; GEO[p['id']] = (V * [100, -100, 100] + p['origin'], k1_fbx.triangles(mm), mm['corners'])
SDW = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData', 'RuntimeWorld'); SDK = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData')
load(SDW, lambda p: 'FreightHangar' in p['sourcePath'], 'hangar'); load(SDK, lambda p: True, 'k01')
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
SJ = json.load(open(os.path.join(SDW, 'ship.json'), encoding='utf-8-sig')); SP = {p['id']: p for p in SJ['parts']}
SCALE = {'high': 512.0, 'station': 64.0}; HIGH = {'wpart_00454', 'wpart_00461', 'wpart_00488', 'wpart_00495'}
LIGHTS = []
for L in SJ['lights']:
    if L['id'] not in ('wpart_00454', 'wpart_00461', 'wpart_00488', 'wpart_00495', 'wpart_00700', 'wpart_00701'): continue
    m = SP[L['id']]['matrix']; pos = np.array([m[11], m[3], m[7]]) * 100; fw = np.array([m[10], m[2], m[6]]); fw /= np.linalg.norm(fw)
    LIGHTS.append({'id': L['id'], 'posUeCm': pos.round(1).tolist(), 'forward': fw.round(4).tolist(), 'rangeCm': L['range'] * 100, 'halfAngleDeg': L['spotAngle'] / 2, 'innerHalfDeg': round(L['innerSpotAngle'] / 2, 2),
                   'candela': round(L['intensity'] * (SCALE['high'] if L['id'] in HIGH else SCALE['station']), 1), 'shadows': L['shadows'], 'heightAboveFloorCm': round(pos[2] + 163.0, 1)})
TARGETS = {'front': ['part_02214', 'part_02216', 'part_02218'], 'rear': ['part_02225', 'part_02227', 'part_02229']}
cam = np.array([1266.193, 2310.751, 515.188])
res = {}
for gname, pids in TARGETS.items():
    pts = []
    for pid in pids:
        V, T, C = GEO[pid]; P = V[C[T]]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); a = np.linalg.norm(n, axis=1); n /= np.maximum(a, 1e-9)[:, None]; cen = P.mean(1)
        vis = ((cam - cen) * n).sum(1) > 0                                   # faces turned to the berth camera (the near side)
        for c, nn in zip(cen[vis], n[vis]): pts.append((pid, c + nn * 0.5, nn))
    res[gname] = {'samples': len(pts), 'centroidUeCm': np.round(np.mean([p for _, p, _ in pts], 0), 1).tolist(), 'lights': {}}
    for L in LIGHTS:
        lp = np.array(L['posUeCm']); fw = np.array(L['forward']); inr = inc = clear = 0; occ = {}; dmin = 1e9; best_angle = 999; facing = 0
        for pid, p, nn in pts:
            d = p - lp; dist = np.linalg.norm(d); u = d / dist; ang = math.degrees(math.acos(max(-1, min(1, u @ fw)))); dmin = min(dmin, dist); best_angle = min(best_angle, ang)
            if (-u) @ nn > 0: facing += 1
            if dist < L['rangeCm']: inr += 1
            if ang < L['halfAngleDeg']: inc += 1
            h = SC.ray_cast(dg, B(lp), Vector((u[0], -u[1], u[2])), distance=dist / 100.0)
            if not h[0] or h[4].name in pids: clear += 1
            else:
                k = h[4].name; occ[k] = occ.get(k, 0) + 1
        top = sorted(occ.items(), key=lambda t: -t[1])[:3]
        res[gname]['lights'][L['id']] = {'inRange': inr, 'inCone': inc, 'unblocked': clear, 'facingLight': facing, 'nearestCm': round(dmin, 1), 'minAngleDeg': round(best_angle, 1),
                                          'firstOccluders': [[k, INFO.get(k, {}).get('name', ''), v] for k, v in top], 'usable': int(sum(1 for _ in [0]) if False else 0)}
# section cuts: vertical plane through the nearest high-bay light and the gear centroid
def cut(plane_p, plane_n, keys):
    segs = []
    for k in keys:
        V, T, C = GEO[k]; P = V[C[T]]; dd = (P - plane_p) @ plane_n
        for t, d in zip(P, dd):
            q = [t[i] + (t[(i + 1) % 3] - t[i]) * (d[i] / (d[i] - d[(i + 1) % 3])) for i in range(3) if d[i] * d[(i + 1) % 3] < 0]
            if len(q) == 2: segs.append([q[0].tolist(), q[1].tolist()])
    return segs
k01 = [k for k, v in INFO.items() if v['tag'] == 'k01']; hang = [k for k, v in INFO.items() if v['tag'] == 'hangar' and ('Floor' in v['name'] or k in ('wpart_00281',))]
SEC = {}
for gname in TARGETS:
    g = np.array(res[gname]['centroidUeCm']); hl = min([L for L in LIGHTS if L['id'] in HIGH], key=lambda L: np.linalg.norm(np.array(L['posUeCm'])[:2] - g[:2])); lp = np.array(hl['posUeCm'])
    hdir = (g - lp) * [1, 1, 0]; hdir /= np.linalg.norm(hdir); pn = np.cross(hdir, [0, 0, 1.0])
    SEC[gname] = {'light': hl['id'], 'origin': lp.tolist(), 'axis': hdir.tolist(), 'normal': pn.tolist(), 'segs': cut(g, pn, k01 + hang)}
# stairs / boarding walk zone and hull footprint from K-01 parts
stairs = [k for k, v in INFO.items() if v['tag'] == 'k01' and any(s in v['sourcePath'] for s in ('Stair', 'Landing', 'Rail', 'Boarding'))]
def bbox(keys):
    Vs = np.concatenate([GEO[k][0] for k in keys]); return [np.round(Vs.min(0), 1).tolist(), np.round(Vs.max(0), 1).tolist()]
hullkeys = [k for k, v in INFO.items() if v['tag'] == 'k01' and 'Hull' in v['name']]
footprint = bbox(hullkeys) if hullkeys else None
low = [k for k in stairs if GEO[k][0][:, 1].max() > 330]
json.dump({'lights': LIGHTS, 'targets': res, 'sections': {k: {kk: vv for kk, vv in v.items() if kk != 'segs'} | {'segments': len(v['segs'])} for k, v in SEC.items()}, 'hullBox': footprint, 'boardingParts': len(low),
           'boardingBox': bbox(low) if low else None, 'boardingNames': sorted({INFO[k]['name'] for k in low})[:30]}, open(os.path.join(OUT, 'lightpaths.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
json.dump(SEC, open(os.path.join(OUT, 'sections.json'), 'w'))
# plan outline of the hull: max z silhouette not needed; store hull vertex xy convex extents per x slice
Vh = np.concatenate([GEO[k][0] for k in k01]); xs = np.arange(np.floor(Vh[:, 0].min() / 50) * 50, Vh[:, 0].max() + 50, 50); prof = []
for x in xs:
    m = (Vh[:, 0] >= x - 25) & (Vh[:, 0] < x + 25) & (Vh[:, 2] > -100)
    if m.any(): prof.append([float(x), float(Vh[m, 1].min()), float(Vh[m, 1].max())])
json.dump({'hullPlanProfile': prof}, open(os.path.join(OUT, 'hullplan.json'), 'w'))
print('PATHS_OK', json.dumps({g: {l: (v['inRange'], v['inCone'], v['unblocked'], v['firstOccluders'][:1]) for l, v in r['lights'].items()} for g, r in res.items()}, ensure_ascii=False))
