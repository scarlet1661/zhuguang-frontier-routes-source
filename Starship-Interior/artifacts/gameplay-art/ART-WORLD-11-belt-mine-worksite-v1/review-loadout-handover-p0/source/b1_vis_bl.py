# MAIN662 (user scope: where the ore leaves 001 and where it enters 000, seen from the berth). Engineering MineMouth.blend (read only, never saved: its
# 000 / 001 / 002 meshes are the installed Gantry619 / Connections577 visuals, 660 / 616 / 972 triangles) + installed rock (Rim619) and north wall (MAIN622).
# Ray from the canonical berth eye to sample points on: the 001 gallery's last 6 m (its head end), the 000 receiving hopper's camera-facing faces, the
# 000 spout. Each sample: in frame, HUD, first object hit and whether the hit is the sample itself.   Usage: run_bl.ps1 -Blend <MineMouth.blend> -Script b1_vis_bl.py -ScriptArgs "<rock fbx>|<wall fbx>|<comparison.json>|<out json>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; ROCK, WALL, CAMJ, OUT = A[:4]
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
ar = lambda nd: K.value(nd.props[0]); B = lambda v: (float(v[0]), -float(v[1]), float(v[2]))
def build(name, path):
    d = K.read(path); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1
    S = VR[:, [1, 0, 2]] / 100.0; me = bpy.data.meshes.new(name); me.from_pydata([B(v) for v in S], [], [tuple(map(int, t)) for t in P.reshape(-1, 3)]); me.update(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob
SC = bpy.context.scene
for nm in ('foundation574/rock00', 'North wall - quarry to mouth'): o = bpy.data.objects[nm]; o.hide_render = True; o.hide_viewport = True
build('rock (Rim619)', ROCK); build('north wall (MAIN622)', WALL); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
cam = json.load(open(CAMJ, encoding='utf-8-sig'))['cameras']['berth-wide']; E = np.array(cam['eye']); FW, RT, UP = [np.array(x, float) for x in cam['basis']]; FPX = 640 / math.tan(math.radians(cam['fov'] / 2))
HUD = [(18, 14, 295, 50), (488, 18, 792, 54), (1040, 14, 1262, 50), (414, 614, 866, 694)]
def proj(p): d = p - E; z = d @ FW; return [640 + FPX * (d @ RT) / z, 360 - FPX * (d @ UP) / z]
def world_tris(name):
    o = bpy.data.objects[name]; ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles(); M = np.array(o.matrix_world); V = np.array([v.co[:] for v in me.vertices]); W = (np.c_[V, np.ones(len(V))] @ M.T)[:, :3]; W[:, 1] *= -1
    T = W[np.array([t.vertices[:] for t in me.loop_triangles])]; ev.to_mesh_clear(); return T
def look(p):
    d = p - E; L = float(np.linalg.norm(d)); u = d / L; q = proj(p); inhud = any(a <= q[0] <= c and b <= q[1] <= e for a, b, c, e in HUD); inframe = 0 <= q[0] < 1280 and 0 <= q[1] < 720
    h = SC.ray_cast(dg, Vector(B(E)), Vector(B(u)), distance=L + 1.0); name = h[4].name if h[0] else None; hp = np.array(B(h[1])) if h[0] else None
    me = h[0] and abs(float(np.linalg.norm(hp - E)) - L) < 0.12
    return {'site': [round(float(v), 3) for v in p], 'px': [round(v, 1) for v in q], 'inFrame': bool(inframe), 'underHud': bool(inhud), 'seen': bool(me and inframe and not inhud), 'firstHit': name, 'hitDistM': round(float(np.linalg.norm(hp - E)), 2) if h[0] else None, 'sampleDistM': round(L, 2)}
def samples(T, keep, step=0.35, toward=0.03):
    out = []
    for t in T:
        n = np.cross(t[1] - t[0], t[2] - t[0]); nn = np.linalg.norm(n)
        if nn < 1e-9: continue
        n = n / nn
        if n @ (E - t.mean(0)) < 0: n = -n                                   # offset towards the camera side of the face
        Lm = max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0])); k = max(1, int(Lm / step))
        for i in range(k + 1):
            for j in range(k + 1 - i):
                p = t[0] + (t[1] - t[0]) * i / k + (t[2] - t[0]) * j / k
                if keep(p) and (n @ (E - p)) > 0: out.append(p + n * toward)
    return out
T1 = world_tris('001'); T0 = world_tris('000')
G = {'001 gallery head (last 6 m, y <= 86.5)': samples(T1[(T1[:, :, 1].mean(1) < 87.5) & (np.abs(T1[:, :, 0]).max(1) <= 2.51) & (T1[:, :, 2].mean(1) > 29)], lambda p: p[1] <= 86.5),
     '000 receiving hopper (x +-7, y 64.9-81, z 25.7-34)': samples(T0[(np.abs(T0[:, :, 0]).max(1) <= 7.01) & (T0[:, :, 1].min(1) >= 64.8) & (T0[:, :, 2].min(1) >= 25.6) & (T0[:, :, 2].max(1) <= 34.01)], lambda p: True),
     '001 gallery whole (|x| <= 2.5, z > 22)': samples(T1[(np.abs(T1[:, :, 0]).max(1) <= 2.51) & (T1[:, :, 2].min(1) > 22.4)], lambda p: True),
     '000 spout (x +-1.4, y 60.3-69.5, z 14.1-27.5)': samples(T0[(np.abs(T0[:, :, 0]).max(1) <= 1.41) & (T0[:, :, 1].max(1) <= 69.6) & (T0[:, :, 2].max(1) <= 27.6)], lambda p: True)}
RES = {}
for k, pts in G.items():
    rs = [look(np.array(p)) for p in pts]; seen = [r for r in rs if r['seen']]; hid = [r for r in rs if not r['seen']]
    blk = {}
    for r in hid: blk[r['firstHit'] if r['inFrame'] and not r['underHud'] else ('HUD' if r['underHud'] else 'out of frame')] = blk.get(r['firstHit'] if r['inFrame'] and not r['underHud'] else ('HUD' if r['underHud'] else 'out of frame'), 0) + 1
    RES[k] = {'samples': len(rs), 'seen': len(seen), 'hiddenBy': blk, 'seenPxBox': [round(min(r['px'][0] for r in seen), 1), round(min(r['px'][1] for r in seen), 1), round(max(r['px'][0] for r in seen), 1), round(max(r['px'][1] for r in seen), 1)] if seen else None,
              'hiddenPxBox': [round(min(r['px'][0] for r in hid), 1), round(min(r['px'][1] for r in hid), 1), round(max(r['px'][0] for r in hid), 1), round(max(r['px'][1] for r in hid), 1)] if hid else None, 'detail': rs}
    print(k, len(rs), len(seen), blk, flush=True)
# the actual hand-over: the 001 head end face (y = 80.41) and the line where the gallery top meets the hopper top / north edge
end = [np.array([x, 80.45, z]) for x in np.linspace(-2.4, 2.4, 7) for z in np.linspace(31.1, 34.9, 6)]
RES['001 head end face (y 80.45)'] = {'detail': [look(p) for p in end]}; RES['001 head end face (y 80.45)']['seen'] = sum(r['seen'] for r in RES['001 head end face (y 80.45)']['detail']); RES['001 head end face (y 80.45)']['samples'] = len(end)
hb = {}
for r in RES['001 head end face (y 80.45)']['detail']:
    if not r['seen']: hb[r['firstHit']] = hb.get(r['firstHit'], 0) + 1
RES['001 head end face (y 80.45)']['hiddenBy'] = hb; print('end face', RES['001 head end face (y 80.45)']['seen'], hb)
RES['camera'] = cam; RES['scene'] = 'Starship-Unreal-Lab/Automation/Evidence/Transfer622/clear/MineMouth.blend (read only) + candidate-rim-p0 rock + candidate-north-mouth-surface-p0 wall'
json.dump(RES, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('VIS done')
