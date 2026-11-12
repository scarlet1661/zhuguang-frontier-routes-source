# ART-SHIP-C03 candidate-p12-airlock-thin (Claude): the airlock version of the frozen P12 panel - same outline, bezel, lens and two slots, 0.9 cm thick.
# Local frame: origin = centre of the back face (it sits on the mounting surface), +Z = out of the surface into the room, +X = the long axis.
#   SM_C03_Fixture_Panel (type A, 8 instances): 16 x 10 x 3 cm rounded plate, chamfered bezel, recessed flat lens 13 x 7.
#   SM_C03_Fixture_Task  (type B, 2 instances): same outline, front plane falls from 3.0 to 1.4 cm along +X so the lens leans 5.7 deg toward the aim.
# Slots: 0 = housing (bound to an installed grey-white or dark-grey instance), 1 = lens (own slot; engineering owns its emission). No UV1 / LOD / collision.
# Usage: python p12_mesh.py <work dir>   -> <work>/fixtures.json
import sys, os, json, math
import numpy as np
WORK = sys.argv[1]
L, Wd, H = 16.0, 10.0, 3.0; R = 2.0; SEG = 4; BEZ = 0.6; LENS_L, LENS_W, LENS_R, RECESS = 13.0, 7.0, 1.0, 0.25
def outline(l, w, r, seg):
    pts = []
    for cx, cy, a0 in ((l / 2 - r, w / 2 - r, 0), (-l / 2 + r, w / 2 - r, 90), (-l / 2 + r, -w / 2 + r, 180), (l / 2 - r, -w / 2 + r, 270)):
        for k in range(seg + 1): a = math.radians(a0 + 90 * k / seg); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(pts)
def build(front):
    """front(x) = height of the front plane at x (cm above the back face)"""
    O = outline(L, Wd, R, SEG); I = outline(L - 2 * BEZ, Wd - 2 * BEZ, R - BEZ, SEG); N = outline(LENS_L, LENS_W, LENS_R, SEG); n = len(O); V, F, S = [], [], []
    def ring(xy, zf): b = len(V); V.extend([(x, y, zf(x)) for x, y in xy]); return b
    back = ring(O, lambda x: 0.0); side = ring(O, lambda x: front(x) - 0.5); cham = ring(I, lambda x: front(x)); lo = ring(N, lambda x: front(x)); li = ring(N, lambda x: front(x) - RECESS)
    def strip(a, b, slot):
        for i in range(n): j = (i + 1) % n; F.append([a + i, a + j, b + j, b + i]); S.append(slot)
    c = len(V); V.append((0, 0, 0.0)); [F.append([c, back + (i + 1) % n, back + i]) or S.append(0) for i in range(n)]         # back face (faces -Z, onto the surface)
    strip(back, side, 0); strip(side, cham, 0); strip(cham, lo, 0); strip(lo, li, 0)                                              # wall, chamfer, bezel ring, lens recess wall
    c2 = len(V); V.append((0, 0, front(0) - RECESS)); [F.append([c2, li + i, li + (i + 1) % n]) or S.append(1) for i in range(n)] # lens (faces +Z, slot 1)
    return np.array(V), F, S
H = 0.9                                                                                # MAIN482 envelope 16 x 10 x <= 1.0 cm; wall 0.4, bezel 0.9, lens 0.65
MESH = {'SM_C03_Fixture_PanelThin': build(lambda x: H)}
OUT = {'units': 'cm', 'frame': 'local UE: origin back-face centre on the surface, +Z into the room, +X long axis', 'slots': ['housing', 'lens'], 'meshes': {}}
for name, (V, F, S) in MESH.items():
    tris = sum(len(f) - 2 for f in F); vol = 0.0
    for f in F:
        for i in range(1, len(f) - 1): vol += np.dot(V[f[0]], np.cross(V[f[i]], V[f[i + 1]])) / 6
    ext = (V.max(0) - V.min(0)).round(3).tolist(); assert vol > 0, (name, 'faces must wind outward in UE coordinates', vol); assert ext[0] <= 16 and ext[1] <= 10 and ext[2] <= 1.0, ext
    OUT['meshes'][name] = {'V': V.round(5).tolist(), 'F': F, 'slot': S, 'triangles': tris, 'extentCm': ext, 'signedVolumeCm3': round(vol, 2), 'lensAreaCm2': round(sum(0.5 * np.linalg.norm(np.cross(V[f[i]] - V[f[0]], V[f[i + 1]] - V[f[0]])) for f, s in zip(F, S) if s == 1 for i in range(1, len(f) - 1)), 2),
                           'lensTiltDeg': round(math.degrees(math.atan(1.6 / L)), 2) if name.endswith('Task') else 0.0}
json.dump(OUT, open(os.path.join(WORK, 'fixtures.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
for k, v in OUT['meshes'].items(): print(k, 'tris', v['triangles'], 'extent', v['extentCm'], 'volume', v['signedVolumeCm3'], 'lens', v['lensAreaCm2'], 'tilt', v['lensTiltDeg'])
print('total tris', sum(v['triangles'] for v in OUT['meshes'].values()))
