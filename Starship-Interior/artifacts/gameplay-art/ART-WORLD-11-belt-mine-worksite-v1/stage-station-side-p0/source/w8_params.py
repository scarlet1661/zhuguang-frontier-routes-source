# 砾环 whole mother rock reshape v2 (Claude): convex ADD blocks (unioned) and CUT blocks (subtracted), site metres, planes [nx, ny, nz, d] with
# n.x <= d inside. Base = the selected N1-N3 model (SM_MineRock_Foreground719 geometry).
#   roofA  : mouth roof overhang, right-centre block (y -92..40): front faces the camera / star (bright), stands furthest out (x ~330),
#            lowest underside (z ~110-116, never below the current opening top at y 0 -> route headroom kept); its -y end stops in front of
#            the recessed upper-right face (occludes it)
#   roofB  : left-centre block (y 15..170): front turned ~25 deg towards +y (darker), set back ~15 m, underside higher (~119-126):
#            stepped bottom edge; +y end splays back into the left face (merge end)
#   slot   : left side V-notch (plan) between the mouth's left jamb and the outer left mass: a dark crack that separates two masses
#   bench  : pad west edge, north visible segment: rock bench 5 cm under the pad plane (z -1.65) so the pad edge reads as inlaid in rock
#   step   : thick rock step behind the bench, top +4 m at the north end falling into the bench towards the south (merge end)
# Usage: python w8_params.py <out json>
import sys, json
import numpy as np
def side(p, q, keep):
    t = np.array(q, float) - np.array(p, float); n = np.array([t[1], -t[0]]); n /= np.linalg.norm(n); d = n @ np.array(p, float)
    if n @ np.array(keep, float)[:2] > d: n, d = -n, -d
    return [float(n[0]), float(n[1]), 0.0, float(d)]
def plane(n, p, keep):                       # plane with normal n through p; inside = side containing 'keep'
    n = np.array(n, float); n /= np.linalg.norm(n); d = float(n @ np.array(p, float))
    if n @ np.array(keep, float) > d: n, d = -n, -d
    return [*n.tolist(), d]
cA = (280, -25, 135); cB = (270, 85, 140)
roofA = dict(name='roof A', kind='add', planes=[
    plane((1, -0.12, -0.12), (332, -25, 130), cA),             # front, tipped slightly down (mid tone over the dark mouth)
    [-1.0, 0, 0, -225.0],                                      # back inside rock
    plane((-0.06, 0.03, -1), (332, -25, 110.5), cA),           # underside, rising slightly inward / towards +y
    plane((0.15, 0.0, 1), (332, -25, 158), cA),                # top: nearly level, its back half buried in the receding face (old crest kept)
    plane((0.25, -1, -0.1), (332, -82, 130), cA),              # -y end, slanted in plan (sharp end in front of the recessed face)
    plane((0.15, 1, 0.1), (332, 30, 130), cA)],                # +y end
    faceNames=['roofA front', 'roofA back', 'roofA underside', 'roofA top', 'roofA -y end', 'roofA +y end'])
roofB = dict(name='roof B', kind='add', planes=[
    plane((1, 0.45, -0.05), (306, 85, 135), cB),               # front turned towards +y (darker), set back
    [-1.0, 0, 0, -225.0],
    plane((-0.05, -0.04, -1), (306, 85, 121.0), cB),           # underside higher than A (stepped bottom edge)
    plane((0.15, 0.05, 1), (306, 85, 157), cB),
    side((318, 15), (240, 30), cB),                            # -y end hidden behind A
    plane((1, 1.6, 0), (306, 140, 0), cB),                     # +y splay back into the left face
    [0, 1.0, 0, 165.0]],
    faceNames=['roofB front', 'roofB back', 'roofB underside', 'roofB top', 'roofB -y end', 'roofB +y splay', 'roofB +y end'])
cS = (330, 240, 40)
slot = dict(name='left fault', kind='cut', planes=[
    plane((0.09, -0.985, 0.17), (330, 229, 40), cS), plane((0.09, 0.985, -0.17), (330, 251, 40), cS), [-1.0, 0, 0, -236.0], [1.0, 0, 0, 400.0], [0, 0, -1.0, 110.0], [0, 0, 1.0, 95.0]],
    faceNames=['fault -y wall', 'fault +y wall', 'fault back', 'x out', 'fault bottom', 'fault top'])
# MAIN721 brief: the through passage box X -500..500, Y -45..45, Z -5..35 must stay free of rock -> bench and step only at y >= 45.5
YB0 = 45.5
bench = dict(name='pad bench', kind='add', planes=[[-1.0, 0, 0, 84.0], [1.0, 0, 0, -65.0], [0, -1.0, 0, -YB0], [0, 1.0, 0, 58.0], [0, 0, -1.0, 7.0], [0, 0, 1.0, -1.70]],
    faceNames=['bench west', 'bench under pad', 'bench south', 'bench north', 'bench bottom', 'bench top'])
SZ0, SFALL = 6.0, 1.2
step = dict(name='pad step', kind='add', planes=[[-1.0, 0, 0, 96.0], plane((1, 0.08, 0.12), (-82, 52, 0), (-90, 52, 0)), [0, -1.0, 0, -YB0], [0, 1.0, 0, 58.0], [0, 0, -1.0, 7.0],
    plane((-0.05, 0, 1), (-82, 52, SZ0), (-90, 52, 0)),        # level top +6 m (tiny tilt towards the pad)
    [0, -SFALL, 1.0, -1.70 - SFALL * YB0]],                    # south end falls into the bench (merge): z <= -1.70 + SFALL (y - 45.5)
    faceNames=['step back', 'step face', 'step south', 'step north', 'step bottom', 'step top', 'step south ramp'])
# v5: faceted roof chunks as convex hulls of irregular point sets (front bottom edge, mid bulge, top edge, buried back), no boxes
roofA = dict(name='roof A', kind='add', points=[
    (330, -80, 112), (336, -55, 109.5), (333, -30, 111), (338, -5, 110), (332, 20, 113), (326, 30, 116),
    (342, -60, 128), (340, -30, 124), (344, -10, 132), (338, 15, 127),
    (322, -78, 150), (328, -50, 158), (320, -25, 154), (326, 0, 160), (318, 25, 152),
    (240, -85, 175), (240, 30, 178), (250, -30, 180), (230, -85, 112), (230, 30, 110),
    (300, -92, 120), (295, -90, 150), (305, 38, 125), (300, 36, 150)])
roofB = dict(name='roof B', kind='add', points=[
    (312, 25, 121), (306, 60, 123), (298, 95, 120), (288, 130, 124), (276, 160, 126),
    (316, 45, 135), (304, 85, 138), (292, 120, 136),
    (306, 30, 155), (298, 70, 158), (288, 110, 154), (276, 150, 156),
    (235, 25, 172), (235, 160, 170), (232, 90, 180), (232, 25, 120), (232, 160, 122)])
json.dump(dict(note='site m; base = SM_MineRock_Foreground719 geometry; adds unioned then cuts subtracted; see w8_params.py header (v2)',
               numbers=dict(roofA=dict(frontX=330, y=[-92, 40], undersideZ=110.5), roofB=dict(frontX=316, yaw='~25 deg to +y', y=[15, 178], undersideZ=121),
                            slot=dict(mouthY=[226, 250], backX=232, z=[-130, 140]), bench=dict(x=[-84, -65], y=[YB0, 58], topZ=-1.70, padPlaneZ=-1.65), step=dict(x=[-96, -82], y=[YB0, 58], topZ=SZ0, fall=SFALL),
                            passageBox=dict(x=[-500, 500], y=[-45, 45], z=[-5, 35])),
               blocks=[roofA, roofB, bench, step]), open(sys.argv[1], 'w'), indent=1)
print('ok')
