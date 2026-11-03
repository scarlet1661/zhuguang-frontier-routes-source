# ART-GP-011 (Claude, MAIN329): the ship's 抢修包 (field repair kit) and a two-place kit locker for the K-01 cabin, as ART-UI-10 counts it
# (柜内 2 / 2 → 领用 → 1 / 2). Scale is read against the engineering bench reference Codex exported for MAIN325
# (Automation/Evidence/RobotBench325/K01-maintenance-bench.blend, author cm about RobotRoot_work: +X forward, +Y left, +Z up), linked, not copied.
#   existing    the installed cabin has one spare prop - the pump core canister part_02651 (24 x 24 x 38 cm) on the open shelf part_02652 at the
#               equipment station, UE (-145, 255, 120) - shown while !spare_issued; no case, rack or slot exists to reuse. The shelf leaves
#               ~20 cm beside the canister, too little for two kits, so the kit gets its own locker.
#   SM_RepairKit    42 x 30 x 14 cm hard case (+X = handle end, origin = bottom centre): lower tray and lid with a seam, corner bumpers, two
#                   side latches, a front U-handle, teal ID band on the front and across the lid. No lettering.
#   SM_KitLocker2   48 x 38 x 116 cm floor locker (+X = the open front / pick-out direction, origin = floor centre): closed base, two open
#                   slots (clear 19.9 cm) with rails under the kit's corner bumpers, back stops, a 1.5 cm front retaining lip and a pale floor
#                   pad that only shows when the slot is empty. Stacked parts are embedded (no coplanar contact); a stored kit rests 0.1 cm
#                   above its rails.
# Units: Blender units = cm; UE ship frame (x fwd, y right, z up) is Blender with y negated. Exports follow the P1 robot convention.
# Usage: blender -b --python sp_build.py -- <bench blend> <work dir> [render]
import bpy, bmesh, sys, os, json, math, hashlib
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; BENCH, WORK = argv[:2]; RENDER = 'render' in argv[2:]
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
REP = {'generator': 'sp_build.py', 'bench': BENCH, 'benchSha256': hashlib.sha256(open(BENCH, 'rb').read()).hexdigest()}
assert REP['benchSha256'] == 'f931528dd9001a4731cadbc15bc83116c35db6ccbf3d28b8bb6876858b23d55c', 'MAIN325 reference moved'
B = lambda p: Vector((p[0], -p[1], p[2]))                                   # UE / author-right local -> Blender
# ------------------------------------------------------------------ materials (flat, P0 candidate)
def mat(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m
# the ID colour is ART-UI-10's "filled place" teal (#5ED3C5, linear 0.112 / 0.651 / 0.558): a kit in a slot reads like a filled place on the
# workbench; amber stays the UI's "bought / incoming" colour and is not used on the model. The empty-slot pad is a pale floor marking.
M = {'kit': mat('M_Kit_Shell', (0.42, 0.45, 0.44), 0.55), 'kitdark': mat('M_Kit_Bumper', (0.05, 0.05, 0.055), 0.85), 'metal': mat('M_Bare_Metal', (0.55, 0.56, 0.58), 0.35, 1.0),
     'teal': mat('M_ID_Teal', (0.112, 0.651, 0.558), 0.5), 'locker': mat('M_Locker_Coated', (0.20, 0.25, 0.28), 0.6), 'lockdark': mat('M_Locker_Dark', (0.06, 0.07, 0.08), 0.8),
     'pad': mat('M_Slot_Pad', (0.78, 0.76, 0.70), 0.7)}


def box(bm, x0, x1, y0, y1, z0, z1, mi, bev=0.0):
    """axis box in UE-local cm (y right) into bm with material index mi; optional bevel of the four vertical edges"""
    vs = [bm.verts.new(B((x, y, z))) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; fs = []
    for f in F:
        q = [vs[i] for i in f]; fa = bm.faces.new(q); fa.material_index = mi; fs.append(fa)
    bm.normal_update()
    for fa in fs:                                                            # outward normals (Blender y is mirrored)
        c = sum((v.co for v in fa.verts), Vector()) / 4; cc = sum((v.co for v in vs), Vector()) / 8
        if fa.normal.dot(c - cc) < 0: fa.normal_flip()
    if bev > 0:
        ed = [e for e in {e for v in vs for e in v.link_edges} if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6]
        bmesh.ops.bevel(bm, geom=ed, offset=bev, segments=2, affect='EDGES', profile=0.5)
    return fs


def piece(name, parts, mats):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for _, b6, mi, bev in parts: box(bm, *b6, mi, bev)
    bm.normal_update()
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:                                                       # box projection, 1 UV = 100 cm
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); a, b_ = [(1, 2), (0, 2), (0, 1)][ax]
        for l in f.loops: l[uv].uv = (l.vert.co[a] / 100.0, l.vert.co[b_] / 100.0)
    bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob


# ------------------------------------------------------------------ SM_RepairKit (UE local, origin bottom centre, +X handle end)
KL, KW, KH = 42.0, 30.0, 14.0; hl, hw = KL / 2, KW / 2; BUMP = 0.3          # corner bumpers stand 0.3 cm proud below and above: the kit rests on them
# (name, (x0, x1, y0, y1, z0, z1), material index, vertical-edge bevel); no two faces of different boxes share a plane with > 1 mm2 overlap
K = [('tray', (-hl, hl, -hw, hw, 0.0, 8.4), 0, 1.2), ('lid', (-hl, hl, -hw, hw, 8.6, KH), 0, 1.2),
     ('seam core', (-hl + 0.6, hl - 0.6, -hw + 0.6, hw - 0.6, 8.2, 8.8), 1, 0.0),
     ('front ID band', (hl - 0.2, hl + 0.15, -9.0, 9.0, 3.0, 5.5), 3, 0.0), ('lid ID band', (5.0, 8.0, -hw + 1.0, hw - 1.0, KH - 0.2, KH + 0.15), 3, 0.0),
     ('handle post L', (hl - 0.2, hl + 3.0, -6.5, -5.0, 6.5, 10.5), 2, 0.0), ('handle post R', (hl - 0.2, hl + 3.0, 5.0, 6.5, 6.5, 10.5), 2, 0.0),
     ('handle grip', (hl + 2.0, hl + 2.9, -5.5, 5.5, 6.8, 10.2), 2, 0.0),
     ('latch L', (-3.0, 3.0, -hw - 1.2, -hw + 0.2, 6.0, 11.0), 2, 0.0), ('latch R', (-3.0, 3.0, hw - 0.2, hw + 1.2, 6.0, 11.0), 2, 0.0)]
for sx in (-1, 1):
    for sy in (-1, 1):
        for lvl, (z0, z1) in (('low', (-BUMP, 4.0)), ('high', (KH - 4.0, KH + BUMP))):
            x0, x1 = (hl - 3.6, hl + 0.4) if sx > 0 else (-hl - 0.4, -hl + 3.6); y0, y1 = (hw - 3.6, hw + 0.4) if sy > 0 else (-hw - 0.4, -hw + 3.6)
            K.append(('bumper %s%s %s' % ('F' if sx > 0 else 'B', 'R' if sy > 0 else 'L', lvl), (x0, x1, y0, y1, z0, z1), 1, 0.0))
KIT = piece('SM_RepairKit', K, [M['kit'], M['kitdark'], M['metal'], M['teal']])
# ------------------------------------------------------------------ SM_KitLocker2 (UE local, origin floor centre, +X open front)
LD, LWh, LH = 48.0, 19.0, 116.0; fx0, fx1 = -LD / 2, LD / 2
FLOOR = [72.0, 94.0]                                                         # slot floor tops; each slot clear 19.9 cm
# the cap overhangs the walls and the walls the base by 1 mm, so no outer faces share a plane
L = [('base', (fx0 + 0.2, fx1 - 2.0, -LWh + 0.2, LWh - 0.2, 0.1, 70.0), 0, 0.0), ('base front panel', (fx1 - 2.4, fx1 - 1.6, -LWh + 2.0, LWh - 2.0, 3.0, 66.0), 1, 0.0),
     ('wall L', (fx0 + 0.1, fx1 - 0.1, -LWh + 0.1, -17.5, 69.7, LH - 1.8), 0, 0.0), ('wall R', (fx0 + 0.1, fx1 - 0.1, 17.5, LWh - 0.1, 69.7, LH - 1.8), 0, 0.0),
     ('back panel', (fx0 + 0.15, fx0 + 1.6, -17.6, 17.6, 69.75, LH - 1.85), 1, 0.0), ('top cap', (fx0, fx1, -LWh, LWh, LH - 2.0, LH), 0, 0.0)]
RAIL_Y = (11.8, 15.2)                                                        # rails run under the corner bumpers
for i, f in enumerate(FLOOR):
    L += [('slot%d floor' % i, (fx0 + 1.3, fx1, -17.65, 17.65, f - 2.1, f), 0, 0.0),
          ('slot%d rail L' % i, (fx0 + 1.4, fx1 - 1.0, -RAIL_Y[1], -RAIL_Y[0], f - 0.2, f + 1.0), 1, 0.0),
          ('slot%d rail R' % i, (fx0 + 1.4, fx1 - 1.0, RAIL_Y[0], RAIL_Y[1], f - 0.2, f + 1.0), 1, 0.0),
          ('slot%d back stop' % i, (fx0 + 1.35, -21.5, -15.6, 15.6, f - 0.3, f + 6.0), 1, 0.0),
          ('slot%d front lip' % i, (fx1 - 2.0, fx1 - 0.1, -15.6, 15.6, f - 0.25, f + 1.5), 0, 0.0),
          ('slot%d empty pad' % i, (-20.0, 20.0, -6.5, 6.5, f - 0.1, f + 0.2), 2, 0.0)]   # pale, hidden under a stored kit and behind the lip
LOCKER = piece('SM_KitLocker2', L, [M['locker'], M['lockdark'], M['pad']])
RAIL_TOP, GAP, KX = 1.0, 0.1, 0.2                                            # kit x offset: 0.2 cm off the back stop, 0.4 cm behind the lip
SLOTS = [{'index': i, 'floorTopCm': f, 'kitOriginLocal': [KX, 0.0, f + RAIL_TOP + GAP + BUMP], 'kitForward': [1, 0, 0]} for i, f in enumerate(FLOOR)]
PICK = {'liftCm': 1.0, 'pullCm': 48.0, 'direction': [1, 0, 0], 'note': 'the kit rests on its corner bumpers 0.1 cm above the rails (bumper underside = floor + 1.1); '
        'lift 1.0 cm to clear the 1.5 cm lip by 0.6 cm, then pull +X 48 cm (its back bumpers then stand 2.8 cm in front of the locker)'}
KXMAX = hl + 3.0                                                             # handle front
for s in SLOTS:
    o = s['kitOriginLocal']; i = s['index']; ceil = FLOOR[i + 1] - 2.1 if i + 1 < len(FLOOR) else LH - 2.0
    s['clearanceLocal'] = {'min': [fx1, -hw - 3.0, o[2] - BUMP - 0.5], 'max': [round(KX + KXMAX + PICK['pullCm'], 3), hw + 3.0, round(o[2] + KH + BUMP + PICK['liftCm'] + 3.0, 3)]}
    s['restGaps'] = {'toBackStopCm': round((KX - hl - 0.4) - (-21.5), 3), 'toLipCm': round((fx1 - 2.0) - (KX + hl + 0.4), 3), 'toRailsCm': GAP,
                     'toWallCm': round(17.5 - (hw + 1.2), 3), 'overLipAfterLiftCm': round(RAIL_TOP + GAP + PICK['liftCm'] - 1.5, 3), 'aboveKitCm': round(ceil - (o[2] + KH + BUMP), 3)}
REP['kit'] = {'sizeCm': [KL, KW, KH], 'overallCm': [KXMAX + hl + 0.4, KW + 2.4, KH + 2 * BUMP], 'handleProtrusionCm': 3.0, 'parts': [{'name': n, 'boxCm': b6, 'material': ['M_Kit_Shell', 'M_Kit_Bumper', 'M_Bare_Metal', 'M_ID_Teal'][mi]} for n, b6, mi, _ in K]}
REP['locker'] = {'sizeCm': [LD, 2 * LWh, LH], 'slots': SLOTS, 'pick': PICK, 'parts': [{'name': n, 'boxCm': b6, 'material': ['M_Locker_Coated', 'M_Locker_Dark', 'M_Slot_Pad'][mi]} for n, b6, mi, _ in L]}
def faces6(b):                                                               # the six faces of an axis box: (axis, plane, rect lo, rect hi)
    lo, hi = (b[0], b[2], b[4]), (b[1], b[3], b[5]); o = lambda ax: [i for i in range(3) if i != ax]
    return [(ax, c, [lo[i] for i in o(ax)], [hi[i] for i in o(ax)]) for ax in range(3) for c in (lo[ax], hi[ax])]
def coplanar_boxes(boxes, min_cm2=0.01):                                     # all axes, any facing; 0.01 cm2 = 1 mm2
    F = [(k, n, f) for k, (n, b) in enumerate(boxes) for f in faces6(b)]; hits = []
    for i in range(len(F)):
        for j in range(i + 1, len(F)):
            (ka, na, a), (kb, nb, b) = F[i], F[j]
            if ka == kb or a[0] != b[0] or abs(a[1] - b[1]) > 1e-6: continue
            w = min(a[3][0], b[3][0]) - max(a[2][0], b[2][0]); h = min(a[3][1], b[3][1]) - max(a[2][1], b[2][1])
            if w > 0 and h > 0 and w * h > min_cm2: hits.append({'a': na, 'b': nb, 'axis': 'xyz'[a[0]], 'plane': a[1], 'areaCm2': round(w * h, 4)})
    return hits
shift = lambda b, o: (b[0] + o[0], b[1] + o[0], b[2] + o[1], b[3] + o[1], b[4] + o[2], b[5] + o[2])
REP['boxFaceCoplanar'] = {'note': 'analytic, every axis: faces of different boxes on one plane overlapping > 1 mm2 (bevels ignored, i.e. conservative)',
                          'kit': coplanar_boxes([(n, b) for n, b, _, _ in K]), 'locker': coplanar_boxes([(n, b) for n, b, _, _ in L]),
                          'stored': coplanar_boxes([(n, b) for n, b, _, _ in L] + [('kit%d %s' % (s['index'], n), shift(b, s['kitOriginLocal'])) for s in SLOTS for n, b, _, _ in K])}
# ------------------------------------------------------------------ export (each piece at its own origin)
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0                  # native-cm scene: UnitScaleFactor exactly 1, file values cm (as K-01 P1 / GP007-P1)
KWX = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
           use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False)
for ob in (KIT, LOCKER):
    for o2 in bpy.data.objects: o2.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', ob.name + '.fbx'), **KWX)
tri = lambda ob: sum(len(p.vertices) - 2 for p in ob.data.polygons)
REP['pieces'] = {ob.name: {'triangles': tri(ob), 'materials': [m.name for m in ob.data.materials], 'boundsCm': [[min((ob.matrix_world @ v.co)[i] * (-1 if i == 1 else 1) for v in ob.data.vertices) for i in range(3)],
                 [max((ob.matrix_world @ v.co)[i] * (-1 if i == 1 else 1) for v in ob.data.vertices) for i in range(3)]]} for ob in (KIT, LOCKER)}
# ------------------------------------------------------------------ place beside the bench (author frame) and check
COL = bpy.data.collections.new('BENCH325_linked'); SC.collection.children.link(COL)
with bpy.data.libraries.load(BENCH, link=True) as (src, dst): dst.objects = list(src.objects)
for o in bpy.data.objects:
    if o.library: COL.objects.link(o)
bpy.context.view_layer.update(); LIB = {o.name: o for o in bpy.data.objects if o.library}
# locker back 0.3 cm off the bench back panel (part_00241, x 61.24), past the right-hand module (part_01626..01630 end at y -87.9) and inside the
# end of the wall part_00240 (y -130.7); front facing the robot side (author -X); base 2 mm above the floor top (z -0.08)
PLACE = {'frame': 'author cm about RobotRoot_work (+X fwd, +Y left)', 'origin': [61.24 - 0.3 - LD / 2, -111.0, -0.08 + 0.1], 'yawDeg': 180.0}
W_L = Matrix.Translation(Vector(PLACE['origin'])) @ Matrix.Rotation(math.radians(PLACE['yawDeg']), 4, 'Z')
def local_to_author(p):                                                      # locker UE-local -> author (Blender) coordinates
    return W_L @ B(p)
def inst(ob, name, world):
    o = bpy.data.objects.new(name, ob.data); SC.collection.objects.link(o); o.matrix_world = world; return o
LK = inst(LOCKER, 'P_Locker', W_L); KITS = [inst(KIT, 'P_Kit%d' % s['index'], W_L @ Matrix.Translation(B(s['kitOriginLocal']))) for s in SLOTS]
for ob in (KIT, LOCKER): ob.hide_render = True; ob.hide_viewport = True
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
def world_tris(o):                                                           # BVHTree.FromObject is object-local; every check here is in the author frame
    ev = o.evaluated_get(dg); me = ev.to_mesh(); M_ = ev.matrix_world; me.calc_loop_triangles()
    V = [tuple(M_ @ v.co) for v in me.vertices]; P = [tuple(t.vertices) for t in me.loop_triangles]; ev.to_mesh_clear(); return V, P
def bvh(ob): return BVHTree.FromPolygons(*world_tris(ob))
meshes = [o for o in LIB.values() if o.type == 'MESH']
FLOORS = [o.name for o in meshes if max((o.matrix_world @ v.co).z for v in o.data.vertices) <= 0.0]
BENCHV = {o.name: bvh(o) for o in meshes}
def overlaps(ob):
    t = bvh(ob); return {n: len(t.overlap(b)) for n, b in BENCHV.items() if len(t.overlap(b))}
BENCHPTS = {o.name: [Vector(p) for p in world_tris(o)[0]] for o in meshes}
def mindist(ob, skip=()):                                                    # two-way vertex-to-surface gap between ob and each bench part (within 30 cm)
    pts = [Vector(p) for p in world_tris(ob)[0]]; t = bvh(ob); best = (1e9, None)
    for n, b in BENCHV.items():
        if n in skip: continue
        for d in [b.find_nearest(p, 30.0)[3] for p in pts] + [t.find_nearest(p, 30.0)[3] for p in BENCHPTS[n]]:
            if d is not None and d < best[0]: best = (d, n)
    return best
def zone(s):                                                                 # clearance box of one slot in the author frame
    c = s['clearanceLocal']; V = [local_to_author((x, y, z)) for z in (c['min'][2], c['max'][2]) for y in (c['min'][1], c['max'][1]) for x in (c['min'][0], c['max'][0])]
    return V
CHK = {}
CHK['lockerOverlaps'] = overlaps(LK); CHK['kitOverlaps'] = {k.name: overlaps(k) for k in KITS}
CHK['lockerMinDistCm'] = mindist(LK, FLOORS); CHK['kitMinDistCm'] = {k.name: mindist(k, FLOORS) for k in KITS}
LKB = bvh(LK)
def kit_to_locker(k):                                                        # stored kit against its own locker: triangle overlaps and nearest vertex gap
    d = [LKB.find_nearest(Vector(p), 30.0)[3] for p in world_tris(k)[0]]
    return {'triangleOverlaps': len(bvh(k).overlap(LKB)), 'minGapCm': round(min(x for x in d if x is not None), 4)}
CHK['kitInLocker'] = {k.name: kit_to_locker(k) for k in KITS}
ZONES = []
for s in SLOTS:
    V = zone(s); me = bpy.data.meshes.new('Z%d' % s['index']); F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata([tuple(v) for v in V], [], F); me.update(); zo = bpy.data.objects.new('Zone%d' % s['index'], me); SC.collection.objects.link(zo); zo.hide_render = True
    bz = BVHTree.FromPolygons([tuple(v) for v in V], F); hit = {n: len(bz.overlap(b)) for n, b in BENCHV.items() if len(bz.overlap(b))}
    lo = [min(v[i] for v in V) for i in range(3)]; hi = [max(v[i] for v in V) for i in range(3)]
    inside = [n for n, o in LIB.items() if o.type == 'MESH' and any(all(lo[i] < (o.matrix_world @ v.co)[i] < hi[i] for i in range(3)) for v in o.data.vertices)]
    ZONES.append({'slot': s['index'], 'authorMin': lo, 'authorMax': hi, 'benchTriangleOverlaps': hit, 'benchVerticesInside': inside})
CHK['pickZones'] = ZONES
# robot capsule (r 32 cm about its root axis) at RobotRoot_work and along the MAIN324 wait -> root approach
WAIT = LIB['MAIN324_wait_xy'].matrix_world.translation
foot = [local_to_author(p) for p in ((fx0, -LWh, 0), (fx1, -LWh, 0), (fx1, LWh, 0), (fx0, LWh, 0))]
def seg_point(p, a, b):
    ab = b - a; t = 0 if ab.length < 1e-9 else max(0, min(1, (p - a).dot(ab) / ab.length_squared)); return (a + ab * t - p).length
def rect_dist(p, R):                                                         # 2D distance from p to the polygon R (convex, CCW or CW)
    xs = [v.x for v in R]; ys = [v.y for v in R]
    if min(xs) <= p.x <= max(xs) and min(ys) <= p.y <= max(ys): return 0.0
    return min(seg_point(p.to_2d().to_3d(), R[i].to_2d().to_3d(), R[(i + 1) % 4].to_2d().to_3d()) for i in range(4))
path = [Vector((WAIT.x + (0 - WAIT.x) * t, WAIT.y + (0 - WAIT.y) * t, 0)) for t in np.linspace(0, 1, 41)]
zrects = [[Vector((z['authorMin'][0], z['authorMin'][1], 0)), Vector((z['authorMax'][0], z['authorMin'][1], 0)), Vector((z['authorMax'][0], z['authorMax'][1], 0)), Vector((z['authorMin'][0], z['authorMax'][1], 0))] for z in ZONES]
CHK['robotRootToLockerCm'] = rect_dist(Vector((0, 0, 0)), foot) - 32.0
CHK['robotPathToLockerCm'] = min(rect_dist(p, foot) for p in path) - 32.0
CHK['robotRootToPickZonesCm'] = min(rect_dist(Vector((0, 0, 0)), r) for r in zrects) - 32.0
CHK['robotPathToPickZonesCm'] = min(rect_dist(p, r) for p in path for r in zrects) - 32.0
CHK['note'] = 'robot margins = 2D distance from the capsule axis to the locker footprint / pick zones minus the 32 cm capsule radius'
REP['placement'] = PLACE; REP['checks'] = CHK; REP['floorParts'] = FLOORS
# UE ship coordinates of the candidate (RobotRoot_work UE (-813.482, 141.669, 1.730) cm, yaw +95.625 deg; author +Y = UE body left)
RW = {'origin': [-813.482, 141.669, 1.730], 'yawDeg': 95.625}
def author_to_ue(p):
    yw = math.radians(RW['yawDeg']); fx, fy = math.cos(yw), math.sin(yw); rx, ry = math.cos(yw + math.pi / 2), math.sin(yw + math.pi / 2)
    x, yl, z = p; r = -yl; return [RW['origin'][0] + fx * x + rx * r, RW['origin'][1] + fy * x + ry * r, RW['origin'][2] + z]
REP['placement']['ueOrigin'] = author_to_ue(PLACE['origin']); REP['placement']['ueYawDeg'] = (RW['yawDeg'] + 180.0) % 360.0
REP['placement']['slotsUe'] = [author_to_ue(list(local_to_author(s['kitOriginLocal']))) for s in SLOTS]
REP['placement']['slotsAuthor'] = [list(local_to_author(s['kitOriginLocal'])) for s in SLOTS]
REP['placement']['pickDirectionAuthor'] = [round(v, 6) for v in (W_L.to_3x3() @ B((1, 0, 0))).normalized()]
o_ue = author_to_ue((0, 0, 0)); REP['placement']['pickDirectionUe'] = [round(a - b, 6) for a, b in zip(author_to_ue(REP['placement']['pickDirectionAuthor']), o_ue)]
REP['placement']['clearanceUeCorners'] = [[author_to_ue(list(local_to_author((x, y, z)))) for z in (c['min'][2], c['max'][2]) for y in (c['min'][1], c['max'][1]) for x in (c['min'][0], c['max'][0])]
                                          for c in (s['clearanceLocal'] for s in SLOTS)]
REP['benchFootprints'] = [{'name': o.name, 'min': [round(min((o.matrix_world @ v.co)[i] for v in o.data.vertices), 2) for i in range(3)],
                           'max': [round(max((o.matrix_world @ v.co)[i] for v in o.data.vertices), 2) for i in range(3)]} for o in meshes if o.name not in FLOORS]
REP['robot'] = {'root': [0.0, 0.0], 'wait': [round(WAIT.x, 3), round(WAIT.y, 3)], 'capsuleRadiusCm': 32.0}
REP['alternative'] = {'station': 'equipment', 'existingSpare': 'part_02651 pump core 24 x 24 x 38 cm on shelf part_02652 (top z 96, 45 x 65 cm) at UE (-145, 255, 120)',
                      'note': 'the shelf leaves ~20 cm on each side of the canister: two kits do not fit there; the locker would stand on the floor beside it'}
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
json.dump(REP, open(os.path.join(WORK, 'data', 'kit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
# build.json for the raw-FBX coplanar check: the pieces at their own origins, and the stored arrangement (locker + two kits at the slots)
json.dump({'pieces': [{'name': 'SM_RepairKit', 'fbx': 'fbx/SM_RepairKit.fbx', 'pivot_ue_cm': [0, 0, 0]}, {'name': 'SM_KitLocker2', 'fbx': 'fbx/SM_KitLocker2.fbx', 'pivot_ue_cm': [0, 0, 0]}]},
          open(os.path.join(WORK, 'data', 'build.json'), 'w', encoding='utf-8'), indent=1)
os.makedirs(os.path.join(WORK, 'stored', 'data'), exist_ok=True)                 # the stored arrangement: locker + a kit in each slot (same FBX files)
json.dump({'pieces': [{'name': 'SM_KitLocker2', 'fbx': '../fbx/SM_KitLocker2.fbx', 'pivot_ue_cm': [0, 0, 0]}] +
                     [{'name': 'SM_RepairKit_slot%d' % s['index'], 'fbx': '../fbx/SM_RepairKit.fbx', 'pivot_ue_cm': s['kitOriginLocal']} for s in SLOTS]},
          open(os.path.join(WORK, 'stored', 'data', 'build.json'), 'w', encoding='utf-8'), indent=1)
print('SP_BUILD', json.dumps({k: REP['pieces'][k]['triangles'] for k in REP['pieces']}), json.dumps({k: len(v) for k, v in REP['boxFaceCoplanar'].items() if k != 'note'}),
      json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in CHK.items()}, default=str)[:1200], flush=True)
SC.frame_set(0); os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True); BLEND = os.path.join(WORK, 'blend', 'RepairKit_locker.blend')
for lib in bpy.data.libraries: lib.filepath = '//' + os.path.relpath(BENCH, os.path.dirname(BLEND)).replace('\\', '/')   # relative: work/ and staging-p0/ sit at the same depth
bpy.ops.wm.save_as_mainfile(filepath=BLEND, copy=True, relative_remap=False)
for lib in bpy.data.libraries: lib.filepath = BENCH
if RENDER: exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sp_render.py'), encoding='utf-8').read())
