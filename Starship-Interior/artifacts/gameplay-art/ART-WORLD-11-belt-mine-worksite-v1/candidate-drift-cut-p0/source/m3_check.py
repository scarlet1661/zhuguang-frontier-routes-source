# 砾环 drift cut faces (Claude): embedding checks against the installed mother rock (Foreground660) and a look at the installed cut-face slot.
#   wall end: sample points on each slab's wall-side cap; a point is buried if the ray towards the tunnel axis hits the rock before the axis
#   top: sample top points; exposed if the ray straight up leaves without hitting rock (pokes out of the rock mass)
#   bottom: z0 below the tunnel floor under the slab
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import g1_scene as G
sys.argv = [sys.argv[0]]
import g6_limit as L6
S = G.scene(); R = S['foundation574/rock00']; PR = json.load(open(os.path.join(HERE, 'design_params.json')))
out = {}
for key, wall_end in (('shoulder', 0), ('backwall', -1)):
    s = PR[key]; P = np.array(s['plan'], float); Q = P + np.array(s['backDir']) * s['depth']; zt = np.array(s['ztop'], float)
    a, b = P[wall_end], Q[wall_end]; ztop = zt[wall_end]
    pts = np.array([a + (b - a) * u for u in np.linspace(0, 1, 5)]); res = []
    for z in np.linspace(s['z0'] + 0.5, ztop - 0.5, 7):
        for p in pts:
            o = np.array([p[0], p[1], z]); tgt = np.array([p[0], 0.0, z]); d = tgt - o; dist = np.linalg.norm(d); d /= dist
            t, w = L6.first_hit(o[None], d[None], R); bur = bool(t[0] < dist)
            t2, w2 = L6.first_hit(o[None], -d[None], R); res.append(bur and bool(np.isfinite(t2[0])))   # buried AND still inside the rock mass (outer skin beyond)
    tops = []
    for i in range(len(P)):
        for p in (P[i], Q[i]):
            o = np.array([p[0], p[1], zt[i] + (2 if p is Q[i] else 0) + 0.2]); t, w = L6.first_hit(o[None], np.array([[0, 0, 1.0]]), R); tops.append(bool(np.isfinite(t[0])))
    floor = []
    for p in P:
        o = np.array([p[0], p[1], 30.0]); t, w = L6.first_hit(o[None], np.array([[0, 0, -1.0]]), R); floor.append(round(float(30 - t[0]), 2) if np.isfinite(t[0]) else None)
    out[key] = dict(wallEndBuriedFraction=round(float(np.mean(res)), 3), wallEndSamples=len(res), topsUnderRockFraction=round(float(np.mean(tops)), 3), floorZunderFront=floor, z0=s['z0'])
    print(key, out[key])
# installed cut-face slot appearance in the near frame vs lit natural rock
import k6_fbxio as K
d = K.read(r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Foreground660\SM_MineRock_Foreground.fbx'); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
MT = np.asarray(K.value(g.one('LayerElementMaterial').one('Materials').props[0]))
b = np.load(os.path.join(HERE, 'buf_approach-near.npz')); oid, tri = b['oid'], b['tri']; names = json.loads(str(b['names'])); k = names.index('foundation574/rock00')
img = np.asarray(Image.open(G.cameras()['approach-near']['image']).convert('RGB'), float); lum = img @ [.2126, .7152, .0722]
m1 = (oid == k) & (MT[np.maximum(tri, 0)] == 1); m0 = (oid == k) & (MT[np.maximum(tri, 0)] == 0) & (lum > 60)
out['cutFaceSlotInNearFrame'] = dict(px=int(m1.sum()), meanRGB=img[m1].mean(0).round(1).tolist() if m1.any() else None, lumMedian=float(np.median(lum[m1])) if m1.any() else None,
                                     litNaturalMeanRGB=img[m0].mean(0).round(1).tolist(), litNaturalLumMedian=float(np.median(lum[m0])))
print(out['cutFaceSlotInNearFrame'])
json.dump(out, open(os.path.join(HERE, 'm', 'embed-check.json'), 'w'), indent=1)
