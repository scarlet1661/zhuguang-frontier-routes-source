# ART-WORLD-06 candidate-sample-cassette-p1 (Claude): p0 of the removable sample cassettes (user choice B of IndustrialSampleSelection/claude-brief.md)
# with the user-picked clevis pose of selection-clevis-pose-p0 option 1: the existing clevis raised on a riser block. Everything else is p0 verbatim.
# Built in station-local UE cm (numbers only; Blender is used for the manifold booleans). Wall face y 11200.
# p1 change (clevis section only): dark pad removed; clevis unchanged in shape and yaw (45 deg), base top z -18.9 -> -4.0 (ear tops +7.0, bores at +3.5,
#   i.e. above the cassette back top z 0); riser in the warm-plate patch: bearing plate 12.4 x 12.0 x 3.1 (z -9.0..-5.9, base embedded 0.1) on a
#   7.2 x 7.5 block (x -373.6..-366.4, y 11187.5..11195.0, z -24.0..-8.9) standing on the cassette floor behind the lip fold.
# Layout (x = station X; screen-left in both reference views = +X):
#   wall feet      two 10 x 22 x 1 cm plates at x -405..-395 / -237..-227, y 11198.9..11199.9 (1 mm off the wall), z -40..-18, two anchor bolts each
#   wall rail      upward-open U channel x -403..-229, y 11190.5..11199.2, z -34..-25.2 (front lip 1 cm, back web 1.6 cm, floor 1.2 cm), end caps,
#                  one hex bolt on the lip in front of each foot
#   cassettes      long x -340..-240 (shaft), short x -392..-348 (clevis); bottom z -24.6, rear hook drops into the rail channel (y 11194.2..11194.9,
#                  down to z -31.6) and leaves a 0.6 cm dark gap over the rail lip; back wall to z 0; low front lip to z -17.0 with a 2.5 cm inward
#                  fold (z -17.4..-16.7); sloped side cheeks with an outward 1.2 cm fold along the slope; recessed pull = raised rim 10 x 4.6,
#                  2.3 cm deep pocket (dark) at the lip centre
#   shaft          axis along X at (y 11190.5, z -8), centre x -290, 76 cm: journals r 2.5, bearing seats r 3.5 on two dark V-blocks, collar r 5.8,
#                  body r 4.5 with a 14 x 1.6 x 0.8 keyway facing the hall, shoulder r 5.2; every shoulder above the lip
#   clevis         on the riser at x -370: base 9.4 x 7.3 x 2, two 2 cm ears 4.8 cm apart, bore r 1.8 at z +3.5, ear top +7.0,
#                  pin axis yawed 45 deg from -Y towards +X so both ears and both bores face the counter view
# Zones by material index: 0 dark (atlas structure), 1 trim (atlas trim steel), 2 metal (MI_mat_0003), 3 plate (atlas warm plate).
# Usage: run_bl.ps1 -Script r1_build_bl.py -ScriptArgs "<out dir>"
import bpy, bmesh, sys, os, json, math
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]; os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; ZONES = ["dark", "trim", "metal", "plate"]
ZM = [bpy.data.materials.get("Z_" + z) or bpy.data.materials.new("Z_" + z) for z in ZONES]
def mk(V, F, zone, name="p"):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], F); me.update(); me.materials.append(ZM[ZONES.index(zone)])
    o = bpy.data.objects.new(name, me); SC.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.update(); return o
BOXF = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
def box(x0, x1, y0, y1, z0, z1, zone): return mk([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], BOXF, zone)
def obox(c, h, ax, zone):
    c = np.array(c, float); return mk([c + sx * h[0] * ax[0] + sy * h[1] * ax[1] + sz * h[2] * ax[2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], BOXF, zone)
def prism(poly_yz, x0, x1, zone):                       # polygon in (y, z), extruded along x
    n = len(poly_yz); V = [(x0, y, z) for y, z in poly_yz] + [(x1, y, z) for y, z in poly_yz]
    F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]; return mk(V, F, zone)
def rev(profile, origin, axis, seg, zone, phase=0.0):     # (s, r) profile along axis; r = 0 -> apex
    axis = np.array(axis, float); axis /= np.linalg.norm(axis); u = np.cross(axis, [0, 0, 1.0]); u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([1.0, 0, 0]); v = np.cross(axis, u)
    V, F, rings = [], [], []
    for s, r in profile:
        c = np.array(origin) + axis * s
        if r <= 0: rings.append([len(V)]); V.append(c); continue
        ring = []
        for k in range(seg):
            a = phase + 2 * math.pi * k / seg; ring.append(len(V)); V.append(c + r * (math.cos(a) * u + math.sin(a) * v))
        rings.append(ring)
    for A, Bq in zip(rings, rings[1:]):
        if len(A) == 1: n = len(Bq); F += [(A[0], Bq[(k + 1) % n], Bq[k]) for k in range(n)]
        elif len(Bq) == 1: n = len(A); F += [(A[k], A[(k + 1) % n], Bq[0]) for k in range(n)]
        else: n = len(A); F += [(A[k], A[(k + 1) % n], Bq[(k + 1) % n], Bq[k]) for k in range(n)]
    return mk(V, F, zone)
def boolean(a, b, op):
    m = a.modifiers.new("b", 'BOOLEAN'); m.operation = op; m.object = b; m.solver = 'MANIFOLD'
    for mt in b.data.materials:
        if mt.name not in [x.name for x in a.data.materials]: a.data.materials.append(mt)
    m.material_mode = 'TRANSFER'
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(a.evaluated_get(dg))
    a.modifiers.remove(m); old = a.data; a.data = me; bpy.data.meshes.remove(old); bpy.data.objects.remove(b, do_unlink=True); return a
def union(objs):
    a = objs[0]
    for b in objs[1:]: a = boolean(a, b, 'UNION')
    return a
PARTS = {}
# ---------------------------------------------------------------- wall feet + anchor bolts
WY = 11200.0
for i, (x0, x1) in enumerate(((-405.0, -395.0), (-237.0, -227.0))):
    xc = (x0 + x1) / 2; f = box(x0, x1, 11198.9, WY - 0.1, -40.0, -18.0, "dark")
    for zb in (-37.0, -21.0): f = boolean(f, rev([(0, 0), (0, 1.1), (0.8, 1.1), (0.8, 0)], (xc, 11199.1, zb), (0, -1, 0), 6, "trim", phase=math.pi / 6), 'UNION')
    PARTS["foot%d" % i] = f
# ---------------------------------------------------------------- rail: U channel open upwards + end caps + lip bolts at the feet
rail = union([box(-403, -229, 11190.5, 11191.5, -34.0, -25.2, "dark"), box(-403, -229, 11197.6, 11199.2, -34.0, -25.2, "dark"), box(-403, -229, 11191.3, 11197.8, -33.9, -32.8, "dark"),
              box(-403, -402, 11191.3, 11197.8, -33.9, -25.3, "dark"), box(-230, -229, 11191.3, 11197.8, -33.9, -25.3, "dark")])
for xc in (-400.0, -232.0): rail = boolean(rail, rev([(0, 0), (0, 0.9), (0.8, 0.9), (0.8, 0)], (xc, 11190.7, -29.6), (0, -1, 0), 6, "trim", phase=math.pi / 6), 'UNION')
PARTS["rail"] = rail
# ---------------------------------------------------------------- cassettes
Y0, Y1 = 11183.4, 11197.3; ZB, ZT, ZL = -24.6, 0.0, -17.0; FL = 3.0                     # FL = outward flare of the side cheeks at the top
def hull(pts, zone):
    o = mk([tuple(map(float, p)) for p in pts], [], zone); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.convex_hull(bm, input=bm.verts)
    bm.to_mesh(o.data); bm.free(); o.data.update(); o.data.materials.clear(); o.data.materials.append(ZM[ZONES.index(zone)])
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
fx = lambda z: FL * (z - ZB) / (ZT - ZB)                                                   # flare at height z
def cassette(xa, xb):
    xc = (xa + xb) / 2
    parts = [box(xa + 0.3, xb - 0.3, 11183.6, 11197.1, ZB, -24.1, "plate"),                # floor sheet
             box(xa + 0.4, xb - 0.4, 11183.7, 11197.0, -24.2, -23.9, "trim"),              # floor inside face (darker interior)
             hull([(x, y, z) for y in (11196.8, 11197.2) for x, z in ((xa + 0.3, ZB - 0.1), (xb - 0.3, ZB - 0.1), (xa + 0.3 - fx(ZT), ZT), (xb - 0.3 + fx(ZT), ZT))], "plate"),           # back wall
             hull([(x, y, z) for y in (11196.5, 11196.9) for x, z in ((xa + 0.4, -24.0), (xb - 0.4, -24.0), (xa + 0.4 - fx(-0.1), -0.1), (xb - 0.4 + fx(-0.1), -0.1))], "trim"),      # back inside face
             hull([(x, y, z) for y in (11183.5, 11184.2) for x, z in ((xa + 0.3, ZB - 0.1), (xb - 0.3, ZB - 0.1), (xa + 0.3 - fx(ZL), ZL), (xb - 0.3 + fx(ZL), ZL))], "plate"),          # low front lip
             box(xa + 0.3 - fx(ZL) + 0.3, xb - 0.3 + fx(ZL) - 0.3, 11183.5, 11186.0, -17.4, -16.7, "plate"),                                        # inward fold of the lip
             box(xa + 0.25 - fx(ZL), xb - 0.25 + fx(ZL), 11182.9, 11183.55, -18.3, -16.75, "trim"),                                                  # folded hem on the lip top (dark band)
             box(xa + 3.0, xb - 3.0, 11194.2, 11194.9, -31.6, -24.2, "plate")]                                                                     # rear hook into the rail channel
    for xs, sg in ((xa, 1), (xb, -1)):                                                     # flared, sloped side cheeks (0.7 thick)
        o = [(xs, Y0, ZB - 0.2), (xs, Y1, ZB - 0.2), (xs - sg * fx(ZT + 0.1), Y1, ZT + 0.1), (xs - sg * fx(-16.6), Y0, -16.6)]
        parts.append(hull(o + [(p[0] + sg * 0.7, p[1], p[2]) for p in o], "plate"))
    for xt in (xa + 8.0, xb - 8.0):                                                        # hanger tabs over the rail lip front
        parts.append(box(xt - 1.5, xt + 1.5, 11189.6, 11190.3, -30.5, -24.4, "plate"))
    parts.append(box(xc - 5.0, xc + 5.0, 11182.9, 11183.6, -23.6, -19.0, "plate"))                         # pull rim
    parts.append(box(xc - 4.4, xc + 4.4, 11184.0, 11186.0, -23.2, -19.4, "dark"))                         # pull pocket (behind the lip)
    t = union(parts)
    return boolean(t, box(xc - 3.8, xc + 3.8, 11182.5, 11185.2, -22.6, -20.0, "dark"), 'DIFFERENCE')     # pull opening into the pocket
PARTS["cassetteLong"] = cassette(-340.0, -240.0); PARTS["cassetteShort"] = cassette(-392.0, -348.0)
# ---------------------------------------------------------------- shaft on two V-blocks
SX, SY, SZ = -290.0, 11190.5, -8.0
prof = [(-38, 0), (-38, 2.2), (-37.7, 2.5), (-30, 2.5), (-30, 3.5), (-16, 3.5), (-16, 5.5), (-15.7, 5.8), (-12.3, 5.8), (-12, 5.5), (-12, 4.5),
        (18, 4.5), (18, 5.2), (21, 5.2), (21, 3.5), (33, 3.5), (33, 2.5), (37.7, 2.5), (38, 2.2), (38, 0)]
shaft = rev(prof, (SX, SY, SZ), (1, 0, 0), 24, "metal")
shaft = boolean(shaft, box(SX - 4.0, SX + 10.0, SY - 4.5 - 0.5, SY - 4.5 + 0.8, SZ - 0.8, SZ + 0.8, "metal"), 'DIFFERENCE')   # keyway facing the hall (-Y)
PARTS["shaft"] = shaft
for xv in (SX - 23.0, SX + 27.0):
    vb = box(xv - 3.0, xv + 3.0, 11186.5, 11194.5, -24.0, -9.8, "dark")
    cut = obox((xv, SY, SZ - 3.5 * math.sqrt(2)), (3.2, 6.0, 6.0), (np.array([1.0, 0, 0]), np.array([0, 1, 1.0]) / math.sqrt(2), np.array([0, -1, 1.0]) / math.sqrt(2)), "dark")
    cut.location = (0, 0, 0)
    # the box above is centred on the V apex and rotated 45 deg; shift it up so its lower edge is the V
    cut.data.transform(__import__("mathutils").Matrix.Translation((0, 0, 6.0 * math.sqrt(2))))
    PARTS["vblock%d" % len([k for k in PARTS if k.startswith("vblock")])] = boolean(vb, cut, 'DIFFERENCE')
# ---------------------------------------------------------------- clevis on a riser (p1; p0 had a dark pad z -24.0..-20.8 and the base top at z -18.9)
CX, CY = -370.0, 11190.35; YAW = math.radians(45.0); A = np.array([math.sin(YAW), -math.cos(YAW), 0.0]); Bv = np.array([math.cos(YAW), math.sin(YAW), 0.0]); Z = np.array([0, 0, 1.0])
BT = -4.0                                                                                   # base top (p0: -18.9)
PARTS["riserPlate"] = box(CX - 6.2, CX + 6.2, CY - 6.0, CY + 6.0, BT - 5.0, BT - 1.9, "plate")    # bearing plate z -9.0..-5.9 (base bottom -6.0 sits 0.1 in)
PARTS["riserBlock"] = box(CX - 3.6, CX + 3.6, 11187.5, 11195.0, -24.0, BT - 4.9, "plate")         # block z -24.0..-8.9 (0.1 into the plate and the floor)
base = obox((CX, CY, BT - 1.0), (4.7, 3.65, 1.0), (A, Bv, Z), "metal"); bz = BT; zc = bz + 7.5   # base 0.15 wider than the ears: no coplanar side faces
ears = [base]
for s in (-3.4, 3.4):
    c = np.array([CX, CY, 0]) + A * s
    outline = [(-3.5, bz - 0.1), (3.5, bz - 0.1)] + [(3.5 * math.cos(math.pi * k / 12), zc + 3.5 * math.sin(math.pi * k / 12)) for k in range(13)]   # one extruded ear outline
    n = len(outline); EV = [c + b * Bv + z * Z + A * s for s in (-1.0, 1.0) for b, z in outline]
    ears.append(mk(EV, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], "metal"))
clev = union(ears)
clev = boolean(clev, rev([(-6, 0), (-6, 1.8), (6, 1.8), (6, 0)], (CX, CY, zc), tuple(A), 20, "metal"), 'DIFFERENCE')
PARTS["clevis"] = clev
# ---------------------------------------------------------------- export arrays: triangles, corner normals (35 deg auto smooth), zone per face
V, F, Z_, N_, PART = [], [], [], [], []
REP = {"parts": {}}
for name, o in PARTS.items():
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.2), use_dissolve_boundaries=False, verts=bm.verts, edges=bm.edges, delimit={'MATERIAL'})
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold); vol = bm.calc_volume(); bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(35.0)); cn = me.corner_normals
    zmap = [ZONES.index(m.name[2:]) for m in me.materials]; off = len(V)
    V += [tuple(v.co) for v in me.vertices]
    for p in me.polygons:
        F.append(tuple(off + me.loops[li].vertex_index for li in p.loop_indices)); Z_.append(zmap[p.material_index]); N_.append([tuple(cn[li].vector) for li in p.loop_indices]); PART.append(name)
    co = np.array([tuple(v.co) for v in me.vertices])
    REP["parts"][name] = {"triangles": len(me.polygons), "nonManifoldEdges": nm, "volumeCm3": round(vol, 2), "min": co.min(0).round(3).tolist(), "max": co.max(0).round(3).tolist()}
np.savez(os.path.join(OUT, "rack_ue.npz"), V=np.array(V), F=np.array(F, np.int64), zone=np.array(Z_), N=np.array(N_), part=np.array(PART))
REP["triangles"] = len(F); json.dump(REP, open(os.path.join(OUT, "build-report.json"), "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "W06I_SampleCassetteRack.blend"), compress=True)
print("R1_BUILD_OK", len(F), json.dumps({k: (v["triangles"], v["nonManifoldEdges"]) for k, v in REP["parts"].items()}), flush=True)
