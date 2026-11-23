# Clevis pose selection (Claude): the EXISTING clevis of candidate-sample-cassette-p0 rebuilt in its own frame, so it can be posed freely.
# Local frame: origin = centre of the base top face; a = pin axis (+a = front ear side), b = across the ears, u = up.
#   base 9.4 (a) x 7.3 (b) x 2 (u -2..0); two ears 2 cm thick centred at a = +-3.4, outline b +-3.5 from u -0.1 to 7.5 + semicircle r 3.5;
#   bore r 1.8 along a through both ears at (b 0, u 7.5). Identical to r1_build_bl.py (installed: yaw 45 deg, base top z -18.9 at (-370, 11190.35)).
# Labels per triangle: 0 base, 1 front ear (a > 0), 2 back ear (a < 0); kind: 0 face (normal ~ +-a), 1 perimeter / side (thickness), 2 bore wall.
# Usage: run_bl.ps1 -Script k3_clevis_local_bl.py -ScriptArgs "<out dir>"
import bpy, bmesh, sys, os, math
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]; os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; MAT = bpy.data.materials.get("Z_metal") or bpy.data.materials.new("Z_metal")
BOXF = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
def mk(V, F, name="p"):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], F); me.update(); me.materials.append(MAT)
    o = bpy.data.objects.new(name, me); SC.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.update(); return o
def boolean(a, b, op):
    m = a.modifiers.new("b", 'BOOLEAN'); m.operation = op; m.object = b; m.solver = 'MANIFOLD'
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(a.evaluated_get(dg))
    a.modifiers.remove(m); old = a.data; a.data = me; bpy.data.meshes.remove(old); bpy.data.objects.remove(b, do_unlink=True); return a
def rev_a(r, s0, s1, uc, seg):                     # cylinder along a
    V = []
    for s in (s0, s1):
        for k in range(seg):
            t = 2 * math.pi * k / seg; V.append((s, r * math.cos(t), uc + r * math.sin(t)))
    F = [tuple(range(seg))[::-1], tuple(range(seg, 2 * seg))] + [(k, (k + 1) % seg, seg + (k + 1) % seg, seg + k) for k in range(seg)]
    return mk(V, F)
base = mk([(sa * 4.7, sb * 3.65, su) for sa in (-1, 1) for sb in (-1, 1) for su in (-2.0, 0.0)], BOXF)
parts = [base]
for s in (-3.4, 3.4):
    outline = [(-3.5, -0.1), (3.5, -0.1)] + [(3.5 * math.cos(math.pi * k / 12), 7.5 + 3.5 * math.sin(math.pi * k / 12)) for k in range(13)]
    n = len(outline); EV = [(s + sa, b, u) for sa in (-1.0, 1.0) for b, u in outline]
    parts.append(mk(EV, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]))
clev = parts[0]
for p in parts[1:]: clev = boolean(clev, p, 'UNION')
clev = boolean(clev, rev_a(1.8, -6, 6, 7.5, 20), 'DIFFERENCE')
me = clev.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.2), use_dissolve_boundaries=False, verts=bm.verts, edges=bm.edges)
bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); nm = sum(1 for e in bm.edges if not e.is_manifold); bm.to_mesh(me); bm.free(); me.update()
for p in me.polygons: p.use_smooth = True
me.set_sharp_from_angle(angle=math.radians(35.0)); cn = me.corner_normals
T, NC, LAB, KIND = [], [], [], []
for p in me.polygons:
    P = [tuple(me.vertices[me.loops[li].vertex_index].co) for li in p.loop_indices]; T.append(P); NC.append([tuple(cn[li].vector) for li in p.loop_indices])
    c = np.mean(P, 0); n = np.array(p.normal)
    LAB.append(0 if c[2] < -0.05 else (1 if c[0] > 0 else 2))
    rb = math.hypot(c[1], c[2] - 7.5)
    KIND.append(2 if (rb < 1.85 and abs(n[0]) < 0.2) else (0 if abs(n[0]) > 0.9 else 1))
np.savez(os.path.join(OUT, "clevis_local.npz"), T=np.array(T), Nc=np.array(NC), lab=np.array(LAB), kind=np.array(KIND))
print("K3_OK", len(T), "nonmanifold", nm, flush=True)
