# Clevis pose selection (Claude): posed EXISTING clevis + its support, per design variant, in station UE cm.
#   riser  (option 1): solid block on the cassette floor behind the lip fold (x +-5.6, y 11186.3..11196.3) + a square bearing plate 3 cm thick on top,
#                      larger than the yawed base footprint; the clevis base sits flat on the plate (0.1 cm embedded). Plate patch (warm grey).
#   wedge  (option 2): inclined cradle = convex hull of the tilted base footprint (+0.3 cm margin, 0.1 cm embedded) and its drop to the floor, kept
#                      behind the lip fold below z -16.6; a 1.5 cm stop ledge at the low (front) end holds the tilted clevis. Plate patch.
#   flat   (diagnostic only): no support change, the clevis lifted on a plain block (to separate the tilt effect from the height effect).
# Clevis local frame as k3 (a pin axis, b across, u up, origin base-top centre); world a/b/u from yaw psi (from -Y towards +X) and forward tilt phi.
# Output per variant: npz T (n,3,3), zone (0 dark 1 trim 2 metal 3 plate), part, Nc; plus intersection counts against the installed rack minus clevis/pad.
# Usage: run_bl.ps1 -Script k5_build_bl.py -ScriptArgs "<out dir>|<installed rack_render.npz>|<variants json>"
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index("--") + 1:]; OUT, RACK, VJ = argv[:3]; os.makedirs(OUT, exist_ok=True)
VARS = json.load(open(VJ))
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; ZONES = ["dark", "trim", "metal", "plate"]
ZM = [bpy.data.materials.get("Z_" + z) or bpy.data.materials.new("Z_" + z) for z in ZONES]
BOXF = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
def mk(V, F, zone, name="p"):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], F); me.update(); me.materials.append(ZM[ZONES.index(zone)])
    o = bpy.data.objects.new(name, me); SC.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.update(); return o
def box(x0, x1, y0, y1, z0, z1, zone): return mk([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], BOXF, zone)
def hull(pts, zone):
    o = mk([tuple(map(float, p)) for p in pts], [], zone); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.convex_hull(bm, input=bm.verts)
    bm.to_mesh(o.data); bm.free(); o.data.update(); o.data.materials.clear(); o.data.materials.append(ZM[ZONES.index(zone)])
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
def boolean(a, b, op):
    m = a.modifiers.new("b", 'BOOLEAN'); m.operation = op; m.object = b; m.solver = 'MANIFOLD'
    for mt in b.data.materials:
        if mt.name not in [x.name for x in a.data.materials]: a.data.materials.append(mt)
    m.material_mode = 'TRANSFER'
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(a.evaluated_get(dg))
    a.modifiers.remove(m); old = a.data; a.data = me; bpy.data.meshes.remove(old); bpy.data.objects.remove(b, do_unlink=True); return a
def frame(psi, phi):
    ps, ph = math.radians(psi), math.radians(phi)
    a = np.array([math.sin(ps), -math.cos(ps), 0.0]); b = np.array([math.cos(ps), math.sin(ps), 0.0]); u = np.array([0, 0, 1.0])
    return a * math.cos(ph) - u * math.sin(ph), b, u * math.cos(ph) + a * math.sin(ph)
def W(P0, F, a, b, u): return np.asarray(P0) + a * F[0] + b * F[1] + u * F[2]
def clevis(P0, F):
    a, b, u = F; base = mk([W(P0, F, sa * 4.7, sb * 3.65, su) for sa in (-1, 1) for sb in (-1, 1) for su in (-2.0, 0.0)], BOXF, "metal")
    parts = [base]
    for s in (-3.4, 3.4):
        outline = [(-3.5, -0.1), (3.5, -0.1)] + [(3.5 * math.cos(math.pi * k / 12), 7.5 + 3.5 * math.sin(math.pi * k / 12)) for k in range(13)]
        n = len(outline); EV = [W(P0, F, s + sa, bb, uu) for sa in (-1.0, 1.0) for bb, uu in outline]
        parts.append(mk(EV, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], "metal"))
    c = parts[0]
    for p in parts[1:]: c = boolean(c, p, 'UNION')
    seg = 20; V = [W(P0, F, s, 1.8 * math.cos(2 * math.pi * k / seg), 7.5 + 1.8 * math.sin(2 * math.pi * k / seg)) for s in (-6, 6) for k in range(seg)]
    bore = mk(V, [tuple(range(seg))[::-1], tuple(range(seg, 2 * seg))] + [(k, (k + 1) % seg, seg + (k + 1) % seg, seg + k) for k in range(seg)], "metal")
    return boolean(c, bore, 'DIFFERENCE')
REP = {}
# installed rack minus clevis / pad for the intersection check
z = np.load(RACK); keep = ~np.isin(z['part'], ['clevis', 'pad']); RT = z['T'][keep]; RP = z['part'][keep]
for name, v in VARS.items():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    F = frame(v['psi'], v['phi']); P0 = np.array(v['P0']); objs = {"clevis": clevis(P0, F)}
    if v['support'] == 'riser':
        zt = P0[2] - 2.0; cap = v.get('cap', [12.4, 11.6])
        objs["riserPlate"] = box(P0[0] - cap[0] / 2, P0[0] + cap[0] / 2, P0[1] - cap[1] / 2, P0[1] + cap[1] / 2, zt - 3.0, zt + 0.1, "plate")
        bk = v.get('block', [5.6, 11186.3, 11196.3]); objs["riserBlock"] = box(P0[0] - bk[0], P0[0] + bk[0], bk[1], bk[2], -24.0, zt - 3.0 + 0.1, "plate")
    elif v['support'] == 'wedge':
        a, b, u = F; top = [W(P0, F, sa * 4.85, sb * 3.85, -1.9) for sa in (-1, 1) for sb in (-1, 1)]
        pts = list(top)
        for p in top:
            if p[2] > -16.5 and p[1] < 11186.15: pts.append(np.array([p[0], 11186.15, -16.55]))
            pts.append(np.array([p[0], max(p[1], 11186.3), -24.0]))
        objs["cradle"] = hull(pts, "plate")
        sg = 1.0 if v['phi'] > 0 else -1.0                                            # stop ledge at the low end of the incline
        objs["cradleStop"] = mk([W(P0, F, sg * sa, sb * 3.95, su) for sa in (4.6, 5.8) for sb in (-1, 1) for su in (-2.15, -0.6)], BOXF, "plate")
    elif v['support'] == 'flatblock':
        zt = P0[2] - 2.0; objs["riserBlock"] = box(P0[0] - 5.6, P0[0] + 5.6, 11186.3, 11196.3, -24.0, zt + 0.1, "plate")
    T, ZN, PART, NC = [], [], [], []; rep = {"parts": {}}
    rack_bvh = BVHTree.FromPolygons([Vector(p) for p in RT.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(RT))])
    for pn, o in objs.items():
        me = o.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.2), use_dissolve_boundaries=False, verts=bm.verts, edges=bm.edges, delimit={'MATERIAL'})
        bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); nm = sum(1 for e in bm.edges if not e.is_manifold); bm.to_mesh(me); bm.free(); me.update()
        for p in me.polygons: p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(35.0)); cn = me.corner_normals; zmap = [ZONES.index(m.name[2:]) for m in me.materials]
        bv = BVHTree.FromPolygons([v_.co.copy() for v_ in me.vertices], [tuple(p.vertices) for p in me.polygons]); hits = bv.overlap(rack_bvh)
        hitparts = sorted(set(str(RP[j]) for _, j in hits))
        for p in me.polygons:
            T.append([tuple(me.vertices[me.loops[li].vertex_index].co) for li in p.loop_indices]); NC.append([tuple(cn[li].vector) for li in p.loop_indices]); ZN.append(zmap[p.material_index]); PART.append(pn)
        co = np.array([tuple(v_.co) for v_ in me.vertices])
        rep["parts"][pn] = {"triangles": len(me.polygons), "nonManifold": nm, "rackIntersections": hitparts, "min": co.min(0).round(2).tolist(), "max": co.max(0).round(2).tolist()}
    np.savez(os.path.join(OUT, name + ".npz"), T=np.array(T), zone=np.array(ZN), part=np.array(PART), Nc=np.array(NC)); REP[name] = rep
    print("K5", name, json.dumps(rep), flush=True)
json.dump(REP, open(os.path.join(OUT, "build-report.json"), "w"), indent=1)
print("K5_OK", flush=True)
