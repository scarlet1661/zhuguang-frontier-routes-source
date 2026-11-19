# MAIN687 fallback (Claude; both gears lack an effective side light): one maintainable low service lamp, floor-parked (weighted stand on HangarFloor
# z -163), for the near-side FRONT gear. Grid of stations outside the hull plan (>= 150 cm from any K-01 vertex) and outside the boarding walk zone
# (x -150..330, y 300..1400: platform, stairs, approach); per station and head height: share of front-gear near-side samples with a clear straight
# path; best station + its vertical section (hull / floor) through the lamp and the gear centroid. Usage: run_bl.ps1 -Script b1_lamp_bl.py -ScriptArgs "<src dir>|<game root>|<lightpaths dir>|<out dir>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; SRC, G, LP, OUT = A[:4]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, SRC); sys.dont_write_bytecode = True; import k1_fbx
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; B = lambda ue: Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0)); GEO = {}; INFO = {}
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
            GEO[p['id']] = (V * [100, -100, 100] + p['origin'], k1_fbx.triangles(mm), mm['corners']); INFO[p['id']] = tag
SDW = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData', 'RuntimeWorld'); SDK = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData')
load(SDW, lambda p: 'FreightHangar' in p['sourcePath'], 'hangar'); load(SDK, lambda p: True, 'k01')
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
cam = np.array([1266.193, 2310.751, 515.188]); FLOOR = -163.0
pts = []
for pid in ('part_02214', 'part_02216', 'part_02218'):
    V, T, C = GEO[pid]; P = V[C[T]]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; cen = P.mean(1); vis = ((cam - cen) * n).sum(1) > 0
    for c, nn in zip(cen[vis], n[vis]): pts.append((pid, c + nn * 0.5, nn))
G0 = np.mean([p for _, p, _ in pts], 0)
Vk = np.concatenate([GEO[k][0] for k, t in INFO.items() if t == 'k01']); kbvh = BVHTree.FromPolygons([tuple(B(v)) for v in Vk], [])  # vertices only (distance proxy)
def near_hull(p): return float(np.min(np.linalg.norm(Vk - p, axis=1)))
WALK = (-150, 330, 300, 1400)
rows = []
for x in (500, 600, 700, 800, 900):
    for y in (750, 850, 950, 1100, 1250):
        if WALK[0] <= x <= WALK[1] and WALK[2] <= y <= WALK[3]: continue
        for hh in (60, 90, 120):
            lp = np.array([x, y, FLOOR + hh]); dh = near_hull(lp * [1, 1, 0] + [0, 0, FLOOR + 80])
            if dh < 150: continue
            clear = 0; fac = 0
            for pid, p, nn in pts:
                d = p - lp; dist = np.linalg.norm(d); u = d / dist
                if (-u) @ nn <= 0: continue
                fac += 1; h = SC.ray_cast(dg, B(lp), Vector((u[0], -u[1], u[2])), distance=dist / 100.0)
                if not h[0] or h[4].name in ('part_02214', 'part_02216', 'part_02218'): clear += 1
            rows.append({'x': x, 'y': y, 'headAboveFloorCm': hh, 'hullClearanceCm': round(dh, 1), 'facing': fac, 'clear': clear, 'distToGearCm': round(float(np.linalg.norm(G0 - lp)), 1)})
best = max(rows, key=lambda r: (r['clear'], -r['distToGearCm']))
lp = np.array([best['x'], best['y'], FLOOR + best['headAboveFloorCm']]); aim = G0 - lp; aimn = aim / np.linalg.norm(aim)
ang = [math.degrees(math.acos(max(-1, min(1, ((p - lp) / np.linalg.norm(p - lp)) @ aimn)))) for _, p, _ in pts]
# section through lamp and gear (vertical plane)
hd = (G0 - lp) * [1, 1, 0]; hd /= np.linalg.norm(hd); pn = np.cross(hd, [0, 0, 1.0]); segs = []
for k, t in INFO.items():
    if t != 'k01' and k not in ('wpart_00426',): continue
    V, T, C = GEO[k]; P = V[C[T]]; dd = (P - G0) @ pn
    for tr, d in zip(P, dd):
        q = [tr[i] + (tr[(i + 1) % 3] - tr[i]) * (d[i] / (d[i] - d[(i + 1) % 3])) for i in range(3) if d[i] * d[(i + 1) % 3] < 0]
        if len(q) == 2: segs.append([q[0].tolist(), q[1].tolist()])
json.dump({'gearCentroidUeCm': G0.round(1).tolist(), 'samples': len(pts), 'walkZoneXY': WALK, 'grid': rows, 'best': best, 'aimDir': aimn.round(4).tolist(), 'coneHalfAngleToCoverDeg': round(max(ang) + 3, 1),
           'section': {'origin': lp.tolist(), 'axis': hd.tolist(), 'normal': pn.tolist()}}, open(os.path.join(OUT, 'lamp.json'), 'w'), indent=1)
json.dump(segs, open(os.path.join(OUT, 'lamp-section.json'), 'w'))
print('LAMP_OK', json.dumps(best), 'cone', round(max(ang) + 3, 1), 'stations', len(rows))
