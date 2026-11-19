# MAIN675 build + evaluate (Claude). Static pickup greybox at the engineering anchors (MAIN675 / MAIN676, site m): base on the rock, slewing turret, pin
# seat, two-piece ochre boom along the MAIN676 axis (pivot -> elbow -> wrist), knuckle, wrist collar, ochre cutter body and a dark pick crown whose front
# sinks ~0.5 m into the north wall at the contact; plus the FeedPocket629 chute and receiving pocket (concept masses, walls given 8 cm thickness) on their
# four legs. MineMouth.blend read only. Writes parts.npz (site m, faces, role, material), clash report, sub-sampled ray casts before / after over the
# pickup window, and rock section lines at x = -171. Usage: run_bl.ps1 -Blend MineMouth.blend -Script b1_build_eval_bl.py -ScriptArgs "<comparison.json>|<concept obj>|<out dir>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; CAMJ, OBJ, OUT = A[:3]; os.makedirs(OUT, exist_ok=True)
B = lambda v: (float(v[0]), -float(v[1]), float(v[2])); SC = bpy.context.scene
cam = json.load(open(CAMJ, encoding='utf-8-sig'))['cameras']['berth-wide']; E = np.array(cam['eye']); FW, RT, UP = [np.array(x, float) for x in cam['basis']]; FPX = 640 / math.tan(math.radians(cam['fov'] / 2))
PIV = np.array([-171.0, 101.0, -2.609]); ELB = np.array([-178.0, 104.0, 4.0]); WRI = np.array([-171.0, 113.343, 6.0]); CON = np.array([-171.0, 115.943, 6.0])
V, F, ROLE, MAT = [], [], [], []
def add(verts, faces, role, mat):
    o = len(V); V.extend([np.asarray(v, float) for v in verts]); F.extend([[a + o for a in f] for f in faces]); ROLE.extend([role] * len(faces)); MAT.extend([mat] * len(faces))
def frame_of(d):
    d = d / np.linalg.norm(d); a = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0]); u = np.cross(d, a); u /= np.linalg.norm(u); return d, u, np.cross(d, u)
def tube(p0, p1, r0, r1, n, role, mat, caps=True, phase=0.0):        # prism / frustum between p0 and p1, n sides, outward winding
    d, u, w = frame_of(np.asarray(p1, float) - np.asarray(p0, float)); ang = [phase + 2 * math.pi * k / n for k in range(n)]
    ring = lambda p, r: [np.asarray(p) + r * (math.cos(t) * u + math.sin(t) * w) for t in ang]
    vs = ring(p0, r0) + ring(p1, r1); fs = []
    for k in range(n):
        a, b = k, (k + 1) % n; fs += [[a, b, n + b], [a, n + b, n + a]]
    if caps:
        vs += [np.asarray(p0, float), np.asarray(p1, float)]; c0, c1 = 2 * n, 2 * n + 1
        for k in range(n): a, b = k, (k + 1) % n; fs += [[c0, b, a], [c1, n + a, n + b]]
    add(vs, fs, role, mat)
def box(c, ax, hs, role, mat):                                         # oriented box: centre, 3 unit axes (rows), half sizes
    c = np.asarray(c, float); ax = [np.asarray(a, float) for a in ax]; vs = [c + sx * hs[0] * ax[0] + sy * hs[1] * ax[1] + sz * hs[2] * ax[2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    fs = [[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]]
    add(vs, fs, role, mat)
# --- base (rock-seated pedestal), turret, pin seat
box([-171, 101, -4.1], [[1, 0, 0], [0, 1, 0], [0, 0, 1]], [2.0, 2.0, 0.7], 'base', 'dark')            # z -4.8 .. -3.4 (feet into rock 0.13-0.26 m)
tube([-171, 101, -3.4], [-171, 101, -2.95], 1.6, 1.6, 16, 'turret', 'ochre')
b1 = ELB - PIV; d1, u1, w1 = frame_of(b1); side = np.cross(d1, [0, 0, 1.0]); side /= np.linalg.norm(side)
for sgn in (-1, 1): box(PIV + sgn * 0.95 * side + 0.1 * d1, [d1, side, np.cross(d1, side)], [1.0, 0.18, 0.95], 'pinseat', 'dark')
tube(PIV - 1.2 * side, PIV + 1.2 * side, 0.42, 0.42, 12, 'pin', 'dark')
# --- boom
tube(PIV + 0.2 * d1, ELB, 0.78, 0.7, 8, 'boom1', 'ochre', phase=math.pi / 8)
b2 = WRI - ELB; d2 = b2 / np.linalg.norm(b2); kax = np.cross(d1, d2); kax /= np.linalg.norm(kax)
tube(ELB - 0.95 * kax, ELB + 0.95 * kax, 0.92, 0.92, 14, 'knuckle', 'dark')
tube(ELB, WRI, 0.7, 0.62, 8, 'boom2', 'ochre', phase=math.pi / 8)
# --- cutter head along +y from the wrist; the pick crown sinks past the contact into the wall
hd = np.array([0, 1.0, 0]); tube(WRI - 0.25 * hd, WRI + 0.35 * hd, 0.9, 0.9, 16, 'wrist', 'dark')
tube(WRI + 0.35 * hd, CON - 0.75 * hd, 1.05, 1.05, 16, 'cutterBody', 'ochre')
tube(CON - 0.75 * hd, CON + 0.5 * hd, 1.05, 0.72, 16, 'pickCrown', 'dark')
_, hu, hw = frame_of(hd)
for k in range(10):                                                     # picks: small dark cones on the crown, pointing forward-outward
    t = 2 * math.pi * k / 10 + 0.3; rdir = math.cos(t) * hu + math.sin(t) * hw; base_ = CON - 0.35 * hd + 0.95 * rdir; tip = base_ + 0.45 * (0.6 * hd + 0.8 * rdir)
    tube(base_, tip, 0.14, 0.03, 6, 'picks', 'dark')
# --- FeedPocket629 chute + pocket (+ the four pocket legs) from the concept OBJ, walls thickened 8 cm
cur = None; OV = []; G = []
for l in open(OBJ, encoding='utf-8'):
    t = l.split()
    if not t: continue
    if t[0] in ('o', 'g'): cur = t[1]
    elif t[0] == 'v': OV.append([float(x) for x in t[1:4]])
    elif t[0] == 'f': G.append((cur, [int(x.split('/')[0]) - 1 for x in t[1:]]))
OV = np.array(OV)
def thick(tri, th, role, mat_out, mat_in, ref):                         # triangle -> thin slab; outer face points away from ref point
    p = OV[tri]; n = np.cross(p[1] - p[0], p[2] - p[0]); n /= np.linalg.norm(n)
    if n @ (p.mean(0) - ref) < 0: n = -n
    q = p - n * th                                                      # inner surface toward ref
    add([p[0], p[1], p[2]], [[0, 1, 2]] if np.cross(p[1] - p[0], p[2] - p[0]) @ n > 0 else [[0, 2, 1]], role, mat_out)
    add([q[0], q[1], q[2]], [[0, 2, 1]] if np.cross(q[1] - q[0], q[2] - q[0]) @ n > 0 else [[0, 1, 2]], role, mat_in)
    for a, b in ((0, 1), (1, 2), (2, 0)):                               # edge strips
        vs = [p[a], p[b], q[b], q[a]]; nn = np.cross(p[b] - p[a], n); mid = (p[a] + p[b]) / 2
        if nn @ (mid - p.mean(0)) < 0: nn = -nn
        fs = [[0, 1, 2], [0, 2, 3]] if np.cross(vs[1] - vs[0], vs[2] - vs[0]) @ nn > 0 else [[0, 2, 1], [0, 3, 2]]
        add(vs, fs, role, mat_out)
for nm, f in G:
    if nm == 'chute': thick(f, 0.08, 'chute', 'wear', 'wear', np.array([-171.0, 110.0, 6.0]))
    if nm == 'pocket': thick(f, 0.08, 'pocket', 'ochre', 'wear', np.array([-171.0, 107.0, 0.0]))
    if nm == 'frame' and OV[f][:, 0].max() <= -166.9: add([OV[i] for i in f], [[0, 1, 2]], 'pocketLegs', 'dark')
V = np.array(V); F = np.array(F); ROLE = np.array(ROLE); MAT = np.array(MAT)
np.savez_compressed(os.path.join(OUT, 'parts.npz'), V=V, F=F, ROLE=ROLE, MAT=MAT)
me = bpy.data.meshes.new('P675'); me.from_pydata([B(v) for v in V], [], [tuple(map(int, f)) for f in F]); me.update(); P = bpy.data.objects.new('P675', me); SC.collection.objects.link(P); bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
# --- clashes: each role vs every scene mesh (intended: base / legs into the floor rock, pickCrown / picks into the north wall)
def bvh_of(ob):
    m = ob.evaluated_get(dg).to_mesh(); M = ob.matrix_world; t = BVHTree.FromPolygons([tuple(M @ v.co) for v in m.vertices], [tuple(p.vertices) for p in m.polygons]); ob.evaluated_get(dg).to_mesh_clear(); return t
scene = {o.name: bvh_of(o) for o in SC.objects if o.type == 'MESH' and o.name != 'P675' and not o.hide_render}
clash = {}
for r in np.unique(ROLE):
    idx = np.where(ROLE == r)[0]; t = BVHTree.FromPolygons([B(v) for v in V], [tuple(map(int, F[i])) for i in idx])
    hits = {n: len(t.overlap(b)) for n, b in scene.items() if len(t.overlap(b))}
    if hits: clash[str(r)] = hits
# self clearance: arm / head vs chute / pocket (closest vertex distances, both ways)
def mind(ra, rb):
    a = V[np.unique(F[np.isin(ROLE, ra)])]; tb = BVHTree.FromPolygons([B(v) for v in V], [tuple(map(int, F[i])) for i in np.where(np.isin(ROLE, rb))[0]])
    return float(min(tb.find_nearest(Vector(B(p)))[3] for p in a))
clr = {'boom/head -> chute': mind(['boom1', 'boom2', 'knuckle', 'wrist', 'cutterBody', 'pickCrown', 'picks'], ['chute']), 'boom/head -> pocket': mind(['boom1', 'boom2', 'knuckle', 'wrist', 'cutterBody', 'pickCrown', 'picks'], ['pocket', 'pocketLegs'])}
# --- ray casts (4x4 sub-samples) over the pickup window, before (P675 hidden) and after
X0, Y0, X1, Y1 = 740, 135, 870, 225; n_ = 4; off = (np.arange(n_) + 0.5) / n_
def cast():
    dg2 = bpy.context.evaluated_depsgraph_get(); H, W = Y1 - Y0, X1 - X0; NMs = np.full((H, W, n_ * n_), '', dtype=object); FI = np.full((H, W, n_ * n_), -1, np.int32); NN = np.zeros((H, W, n_ * n_, 3)); PT = np.zeros((H, W, n_ * n_, 3))
    for y in range(Y0, Y1):
        for x in range(X0, X1):
            k = 0
            for b_ in off:
                for a_ in off:
                    dr = FW + RT * ((x + a_ - 640) / FPX) - UP * ((y + b_ - 360) / FPX); dr /= np.linalg.norm(dr); h = SC.ray_cast(dg2, Vector(B(E)), Vector(B(dr)), distance=5000.0)
                    if h[0]:
                        NMs[y - Y0, x - X0, k] = h[4].name; NN[y - Y0, x - X0, k] = B(h[2]); PT[y - Y0, x - X0, k] = B(h[1])
                        if h[4].name == 'P675': FI[y - Y0, x - X0, k] = h[3]
                    k += 1
    return NMs.astype(str), FI, NN, PT
P.hide_render = True; P.hide_viewport = True; bpy.context.view_layer.update(); NMb, _, NNb, PTb = cast()
P.hide_render = False; P.hide_viewport = False; bpy.context.view_layer.update(); NMa, FIa, NNa, PTa = cast()
np.savez_compressed(os.path.join(OUT, 'casts.npz'), NMb=NMb, NNb=NNb, PTb=PTb, NMa=NMa, FIa=FIa, NNa=NNa, PTa=PTa, box=np.array([X0, Y0, X1, Y1]))
# --- rock section lines at x = -171 (north wall + floor rock), site m (y, z)
sec = {}
for nm in ('North wall - quarry to mouth', 'foundation574/rock00'):
    ob = bpy.data.objects[nm]; m = ob.evaluated_get(dg).to_mesh(); M = ob.matrix_world; W_ = np.array([B(M @ v.co) for v in m.vertices]); segs = []
    for p in m.polygons:
        vv = W_[list(p.vertices)]; d = vv[:, 0] + 171.0; pts = []
        for i in range(len(vv)):
            j = (i + 1) % len(vv)
            if d[i] * d[j] < 0: pts.append(vv[i] + (vv[j] - vv[i]) * (d[i] / (d[i] - d[j])))
        if len(pts) == 2 and all(95 < q[1] < 125 and -8 < q[2] < 14 for q in pts): segs.append([[float(q[1]), float(q[2])] for q in pts])
    ob.evaluated_get(dg).to_mesh_clear(); sec[nm] = segs
json.dump({'triangles': int(len(F)), 'byRole': {str(r): int((ROLE == r).sum()) for r in np.unique(ROLE)}, 'clashes': clash, 'selfClearanceM': clr, 'sectionX': -171.0,
           'sectionSegments': {k: len(v) for k, v in sec.items()}}, open(os.path.join(OUT, 'build-eval.json'), 'w'), indent=1)
json.dump(sec, open(os.path.join(OUT, 'rock-section.json'), 'w'))
print('EVAL_OK', json.dumps({'tris': int(len(F)), 'clashes': clash, 'clr': clr}))
