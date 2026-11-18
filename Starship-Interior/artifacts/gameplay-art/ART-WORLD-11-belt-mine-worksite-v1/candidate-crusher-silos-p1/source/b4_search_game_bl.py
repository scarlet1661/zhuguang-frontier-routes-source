# MAIN635 (E631-05): choose the placement of the camera-facing brace of each silo by what the berth camera actually sees in the engineering
# scene (Transfer622/clear/MineMouth.blend, read only; mother rock = rim candidate, north wall = MAIN622, crusher = P1 build with the front brace
# removed). For each candidate brace (head on the cone shoulder at z 12.6, foot on the base top at z 3.06) the brace axis is sampled from the foot
# up to where it enters the cone; each sample is visible if nothing lies between the camera and it; behind each visible sample the next surface
# is classified light (crusher slot 0 = MineShell) or dark (crusher slot 1 = MineFrame, or anything else).
# Usage: run_bl.ps1 -Blend <MineMouth.blend> -Script b3_search_bl.py -ScriptArgs "<crusher fbx without front braces>|<rock fbx>|<wall fbx>|<out json>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; CR, ROCK, WALL, OUT = A[:4]; GL = np.load(A[4]); OB = np.load(A[5])
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
ar = lambda nd: K.value(nd.props[0]); B = lambda v: (float(v[0]), -float(v[1]), float(v[2]))
def load(path, off=(0.0, 0.0, 0.0)):
    d = K.read(path); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1
    return VR[:, [1, 0, 2]] / 100.0 + np.array(off), P.reshape(-1, 3), np.asarray(ar(g.one('LayerElementMaterial').one('Materials')))
def build(name, path, off=(0.0, 0.0, 0.0)):
    S, T, M = load(path, off); me = bpy.data.meshes.new(name); me.from_pydata([B(v) for v in S], [], [tuple(map(int, t)) for t in T]); me.update(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob, M
SC = bpy.context.scene
for nm in ('foundation574/rock00', 'North wall - quarry to mouth', '002'): bpy.data.objects[nm].hide_render = True; bpy.data.objects[nm].hide_viewport = True
build('rock', ROCK); build('wall', WALL); cro, CM = build('crusher', CR, (0.0, 117.0, -2.05)); dg = bpy.context.evaluated_depsgraph_get()
eye = np.array([109.82372, -109.82372, 39.4383]); fw = np.array([-0.686398220313228, 0.6863982203132281, -0.24023939373397238]); rt = np.array([-0.7071067811865476, -0.7071067811865475, 0.0]); up = np.array([-0.16987490441743683, 0.16987490441743686, 0.9707136723557227]); fpx = 640 / math.tan(math.radians(26))
proj = lambda p: np.array([640 + fpx * ((p - eye) @ rt) / ((p - eye) @ fw), 360 - fpx * ((p - eye) @ up) / ((p - eye) @ fw)])
cone_r = lambda z: 2.6 + 3.9 * (z - 5.0) / 7.8 if z < 12.8 else 6.5
def cast(o, d, dist):
    h = SC.ray_cast(dg, Vector(B(o)), Vector(B(d)), distance=dist); return h
def classify(p):
    d = p - eye; L = float(np.linalg.norm(d)); d = d / L; h = cast(eye, d, L - 0.05)
    if h[0]: return 'hidden'
    h2 = cast(p + d * 0.05, d, 5000.0)
    if not h2[0]: return 'dark'
    if h2[4].name == 'crusher': return 'light' if CM[h2[3]] == 0 else 'dark'
    return 'dark'
res = {}
for cx in (21.0,):
    phi = math.atan2(eye[1] - 112.0, eye[0] - cx); rows = []; rows_rej = []
    for dh in range(-90, 91, 10):
        for fa in range(-180, 180, 15):
            for fr in (4.0, 4.4, 4.8, 5.2):
                th_h = phi + math.radians(dh); th_f = math.radians(fa)
                top = np.array([cx + 5.6 * math.cos(th_h), 112 + 5.6 * math.sin(th_h), 12.6]); bot = np.array([cx + fr * math.cos(th_f), 112 + fr * math.sin(th_f), 3.06])
                ax = (top - bot) / np.linalg.norm(top - bot); e1 = np.cross(ax, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
                feet = [bot + 0.5 * (a * e1 + b * e2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                if not all(abs(q[0] - cx) <= 3.95 and abs(q[1] - 112) <= 3.95 for q in feet): rows_rej.append((dh, fa, fr, 'base', 0)); continue
                ts = np.linspace(0, 1, 61); ins = [math.hypot(*(bot * (1 - t) + top * t - np.array([cx, 112, 0]))[:2]) - 0.5 < cone_r((bot * (1 - t) + top * t)[2]) for t in ts]
                first = ins.index(True) if True in ins else 61
                if not all(ins[first:]) or first < 15: rows_rej.append((dh, fa, fr, 'cone', first)); continue
                cls = [classify(bot * (1 - t) + top * t + (eye - (bot * (1 - t) + top * t)) / np.linalg.norm(eye - (bot * (1 - t) + top * t)) * 0.55) for t in ts[:first]]
                L = float(np.linalg.norm(proj(top) - proj(bot))) * ts[first - 1]; light = cls.count('light') / len(cls); vis = 1 - cls.count('hidden') / len(cls)
                q0, q1 = proj(bot), proj(top); slant = abs(math.degrees(math.atan2(q1[0] - q0[0], q0[1] - q1[1])))
                pts = [bot * (1 - t) + top * t for t in ts[:first]]; gl = []
                for p_, c_ in zip(pts, cls):
                    if c_ == 'hidden': continue
                    u, v = proj(p_); u, v = int(round(u)), int(round(v))
                    if 0 <= u < 1280 and 0 <= v < 720 and not OB[v, u]: gl.append(float(GL[v, u]))
                litPx = L * sum(1 for g_ in gl if g_ > 15) / len(cls)
                rows.append({'gameLitPx': round(litPx, 1), 'gameKnownSamples': len(gl), 'headAzFromCameraDeg': dh, 'footAzDeg': fa, 'footR': fr, 'outsideShare': round(ts[first - 1], 2), 'visibleShare': round(vis, 2), 'onLightShare': round(light, 2), 'footVisible': cls[0] != 'hidden', 'visiblePx': round(L * vis, 1), 'onLightPx': round(L * light, 1), 'slantDeg': round(slant, 1)})
    rows.sort(key=lambda r: -r['gameLitPx'])
    res['%+.0f' % cx] = {'rejected': rows_rej, 'cameraAzimuthDeg': round(math.degrees(phi), 2), 'candidates': len(rows), 'top': rows}
    print('SILO', cx, len(rows), json.dumps(rows[:5]), flush=True)
json.dump(res, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1); print('B3 done')
