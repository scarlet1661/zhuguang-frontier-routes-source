# ART-GP-012 MAIN400 prep-mount (Claude): one placement candidate for the GP-012 service tool kit at the diagnostic station
# (供电 A / 供电 B service units, 系统诊断台 screen above A). Assembly only: no station, locker, tool, collision or gameplay change.
# Inputs, all read-only and referenced by path + SHA in the package:
#   - ART-GP-006-ROBOT-bench-work staging-p0 blend (opened as the -Blend file and NEVER saved): the three frozen robot clips
#   - MAIN325 station-triangles.json.gz (native map triangles, UE cm), station-fit.json (root / yaw), station-capsule.json (route)
#   - MAIN333 Inset333 build-geometry.json (locker pocket meshes that replaced the rack block / face frame)
#   - GP-012 staging-p0 source/ServiceTools.blend (LOD0 meshes appended in memory) + data/assembly.json
# Frames: UE as given (left-handed numbers) -> Blender build frame B = (x, -y, z), as GP-012. Robot author frame (bench blend, origin
# RobotRoot_work) -> UE by station-fit: UE_xy = root_xy + R(yaw) (x_a, -y_a), UE_z = root_z + z_a (checked on the probe contact point).
# Checks per candidate (UE cm): closed / lid sweep 0-105 deg (0.5 deg) / tools lifted 0-12 cm at 105 deg against the station; robot
# clips frame by frame against the kit's swept volume; route capsule; locker drawer pull-out zone; eye-to-screen / panel sight lines.
# Usage: blender -b <RobotA_bench_work.blend> --python pm_check.py -- <config.json>
import bpy, sys, os, json, math, gzip
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
C = json.load(open(sys.argv[sys.argv.index('--') + 1], encoding='utf-8')); OUT = C['out']; os.makedirs(OUT, exist_ok=True)
FIT = json.load(open(C['stationFit'], encoding='utf-8')); CAP = json.load(open(C['stationCapsule'], encoding='utf-8'))
ASM = json.load(open(C['gp012Assembly'], encoding='utf-8'))
ROOT = np.array(FIT['benchRoot'], np.float64); YAW = math.radians(FIT['yaw']); CY, SY = math.cos(YAW), math.sin(YAW)
SC = bpy.context.scene; REP = {'inputs': C, 'frames': {'UE': 'as given', 'B': 'Blender (x, -y, z)', 'robot': 'UE_xy = root + R(yaw)(x_a, -y_a); UE_z = root_z + z_a'}}


def a2u(P):                                              # robot author frame (N,3) -> UE
    P = np.asarray(P, np.float64); x, y = P[:, 0], -P[:, 1]
    return np.stack([ROOT[0] + CY * x - SY * y, ROOT[1] + SY * x + CY * y, ROOT[2] + P[:, 2]], 1)
def u2b(P): P = np.asarray(P, np.float64); return np.stack([P[:, 0], -P[:, 1], P[:, 2]], 1)
def b2u(P): return u2b(P)
REP['frameCheck'] = {'contactAuthor': [50.2, -21.2, 124.0], 'contactUE': [round(v, 3) for v in a2u([[50.2, -21.2, 124.0]])[0]], 'stationFitSurfacePoint': FIT['surfacePoint']}

# ------------------------------------------------------------------ station (UE triangles -> B meshes + BVH)
COLL = bpy.data.collections.new('PM400'); SC.collection.children.link(COLL)   # evaluated with the bench-work scene (robot clips)
PMS = bpy.data.scenes.new('PM400'); PMS.collection.children.link(COLL)         # renders see only the placement content
PMS.unit_settings.system = 'METRIC'; PMS.unit_settings.scale_length = 0.01
STN = [(c['label'], np.array(c['triangles'], np.float64)) for c in json.load(gzip.open(C['stationTriangles'], 'rt', encoding='utf-8'))]
INS = json.load(open(C['insetGeometry'], encoding='utf-8'))
STN += [('inset333:' + k, np.array(v, np.float64)) for k, v in INS.items() if k != 'SM_ServiceCollisionPocket']
REP['station'] = {'components': len(STN), 'triangles': int(sum(len(t) for _, t in STN)),
                  'note': 'MAIN325 native triangles plus the MAIN333 inset meshes; the replaced rack block / face frame (part_00240 / part_00241) are kept too (conservative union)'}
def mesh_from_tris(name, TB, mat=None):
    V = TB.reshape(-1, 3); F = [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(TB))]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.update()
    if mat: me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); COLL.objects.link(ob); return ob
def clay(name, rgb, rough=0.8, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1.0); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m
M_STN, M_TXT, M_FLOOR = clay('PM_Station', (0.42, 0.45, 0.47)), clay('PM_Label', (0.06, 0.07, 0.08)), clay('PM_Floor', (0.20, 0.21, 0.22))
M_ROBOT, M_KEEP = clay('PM_Robot', (0.62, 0.50, 0.30), 0.6), clay('PM_Keep', (0.85, 0.25, 0.20))
STN_OBJ = {}
for lab, T in STN:
    m = M_TXT if lab.startswith('text_') else (M_FLOOR if T.reshape(-1, 3)[:, 2].max() < 5 else M_STN)
    STN_OBJ[lab] = mesh_from_tris('stn_' + lab[:50], u2b(T.reshape(-1, 3)).reshape(-1, 3, 3), m)
ALLT = np.concatenate([u2b(T.reshape(-1, 3)).reshape(-1, 3, 3) for _, T in STN]); LABT = sum(([lab] * len(T) for lab, T in STN), [])
BV_STN = BVHTree.FromPolygons([tuple(v) for v in ALLT.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(ALLT))], epsilon=0.0)
floor = [T for lab, T in STN if lab.startswith('part_00760')][0]; FLOOR_Z = float(floor.reshape(-1, 3)[:, 2].max())
REP['floorTopZ'] = FLOOR_Z

# ------------------------------------------------------------------ GP-012 LOD0 meshes (appended in memory from the frozen blend)
names = ['SM_ServiceTools_CaseBase_LOD0', 'SM_ServiceTools_CaseLid_LOD0', 'SM_ServiceTools_Diagnostic_LOD0', 'SM_ServiceTools_InsulatedTool_LOD0']
with bpy.data.libraries.load(C['gp012Blend'], link=False) as (src, dst): dst.objects = [n for n in src.objects if n in names]
KIT = {o.name: o for o in dst.objects}
for o in KIT.values(): COLL.objects.link(o)
for im in bpy.data.images:
    if im.filepath and 'T_ServiceTools_' in im.filepath: im.filepath = os.path.join(C['gp012Textures'], os.path.basename(im.filepath.replace('\\', '/')))
BASE, LID, DIAG, PLI = (KIT[n] for n in names)
HINGE = ASM['parts']['case_lid']['packed']['translation']; PK = {k: ASM['parts'][k]['packed']['translation'] for k in ('diagnostic', 'insulated_tool')}
for o in (LID, DIAG, PLI): o.parent = BASE; o.matrix_parent_inverse = Matrix.Identity(4)
def pose(cand, lid=0.0, lift=0.0):
    BASE.location = (cand['x'], -cand['y'], FLOOR_Z + C['floorGap']); BASE.rotation_euler = (0.0, 0.0, math.radians(-cand['yaw']))
    LID.location = (HINGE[0], -HINGE[1], HINGE[2]); LID.rotation_euler = (math.radians(-lid), 0.0, 0.0)
    DIAG.location = (PK['diagnostic'][0], -PK['diagnostic'][1], PK['diagnostic'][2] + lift); PLI.location = (PK['insulated_tool'][0], -PK['insulated_tool'][1], PK['insulated_tool'][2] + lift)
    bpy.context.view_layer.update()
def world_tris(o):
    me = o.data; me.calc_loop_triangles(); M = o.matrix_world
    V = [tuple(M @ v.co) for v in me.vertices]; return V, [tuple(t.vertices) for t in me.loop_triangles]
def bvh_of(objs):
    V, T = [], []
    for o in objs:
        v, t = world_tris(o); off = len(V); V += v; T += [(a + off, b + off, c + off) for a, b, c in t]
    return BVHTree.FromPolygons(V, T, epsilon=0.0), V
SV = ALLT.reshape(-1, 3)
def clearance(objs):
    """overlapping triangle pairs with the station, nearest station component, min vertex-to-surface gap (both directions, cap 40 cm)"""
    bv, V = bvh_of(objs); ov = bv.overlap(BV_STN); best, lab = 40.0, None
    for p in V:
        r = BV_STN.find_nearest(Vector(p), best)
        if r[0] is not None and r[3] < best: best, lab = r[3], LABT[r[2]]
    lo, hi = np.min(V, 0) - 40, np.max(V, 0) + 40; near = SV[np.all((SV >= lo) & (SV <= hi), 1)]
    for p in near:
        r = bv.find_nearest(Vector(p), best)
        if r[0] is not None and r[3] < best: best = r[3]; rs = BV_STN.find_nearest(Vector(p), 1e-3); lab = LABT[rs[2]] if rs[0] is not None else lab
    return {'overlaps': len(ov), 'overlapComponents': sorted({LABT[j] for _, j in ov})[:8], 'minGapCm': round(best, 3), 'nearest': lab}
def kit_points_ue(objs):
    return b2u(np.concatenate([np.array(world_tris(o)[0]) for o in objs]))

# ------------------------------------------------------------------ robot clips (author frame, every frame) -> UE point clouds per frame
arm = bpy.data.objects['Armature']; rob = bpy.data.objects['SK_RobotA_LOD0']; CLIPS = {}
for an in C['robotClips']:
    a = bpy.data.actions[an]; arm.animation_data.action = a
    if a.slots: arm.animation_data.action_slot = a.slots[0]
    f0, f1 = int(math.floor(a.frame_range[0])), int(math.ceil(a.frame_range[1])); frames = []
    for f in range(f0, f1 + 1, C['robotFrameStep']):
        SC.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); ev = rob.evaluated_get(dg); me = ev.to_mesh()
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); M = np.array(ev.matrix_world)
        P = co.reshape(-1, 3).astype(np.float64) @ M[:3, :3].T + M[:3, 3]; ev.to_mesh_clear(); frames.append((f, a2u(P).astype(np.float32)))
    CLIPS[an] = frames
def bake_robot(an, f):
    a = bpy.data.actions[an]; arm.animation_data.action = a
    if a.slots: arm.animation_data.action_slot = a.slots[0]
    SC.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); ev = rob.evaluated_get(dg); me = ev.to_mesh(); M = ev.matrix_world
    V = u2b(a2u([tuple(M @ v.co) for v in me.vertices])); me.calc_loop_triangles(); T = [tuple(t.vertices) for t in me.loop_triangles]; ev.to_mesh_clear()
    nm = bpy.data.meshes.new('pm_robot_%s_%d' % (an, f)); nm.from_pydata([tuple(v) for v in V], [], T); nm.materials.append(M_ROBOT)
    o = bpy.data.objects.new(nm.name, nm); COLL.objects.link(o); return o
SC.frame_set(0)

# ------------------------------------------------------------------ per candidate
def hull2(P):
    P = sorted(set((round(float(x), 2), round(float(y), 2)) for x, y in P))
    if len(P) < 3: return P
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]
def seg_dist2(P, A, B):
    A, B = np.asarray(A, float), np.asarray(B, float); d = B - A; t = np.clip(((P - A) @ d) / (d @ d), 0, 1); Q = A + t[:, None] * d; return np.linalg.norm(P - Q, axis=1)
def box_dist(P, lo, hi): return np.linalg.norm(np.maximum(np.maximum(lo - P, 0), P - hi), axis=1)
REP['candidates'] = {}
for cand in C['candidates']:
    R = {'poseUE': {'x': cand['x'], 'y': cand['y'], 'z': round(FLOOR_Z + C['floorGap'], 4), 'yawDeg': cand['yaw']}, 'note': cand.get('note', '')}
    pose(cand); R['closed'] = clearance([BASE, LID, DIAG, PLI])
    sweep, worst = [], None
    for i in range(0, int(C['lidMax'] * 2) + 1):
        th = i * 0.5; pose(cand, lid=th); c = clearance([LID])
        if worst is None or c['minGapCm'] < worst['minGapCm'] or c['overlaps'] > worst['overlaps']: worst = dict(c, angleDeg=th)
        if i % 20 == 0 or c['overlaps']: sweep.append(dict(c, angleDeg=th))
    R['lidSweep'] = {'stepDeg': 0.5, 'maxDeg': C['lidMax'], 'worst': worst, 'samples': sweep}
    lift = []
    for i in range(0, int(C['liftCm'] * 2) + 1):
        pose(cand, lid=C['lidMax'], lift=i * 0.5); c = clearance([DIAG, PLI]); lift.append(dict(c, liftCm=i * 0.5))
    R['toolLift'] = {'lidDeg': C['lidMax'], 'stepCm': 0.5, 'worst': min(lift, key=lambda c: (-c['overlaps'], c['minGapCm'])), 'last': lift[-1]}
    # swept kit volume (UE points) and its case-local box
    pts = [kit_points_ue([BASE])]
    for th in np.arange(0, C['lidMax'] + 0.01, 2.5): pose(cand, lid=float(th)); pts.append(kit_points_ue([LID]))
    for lf in np.arange(0, C['liftCm'] + 0.01, 1.0): pose(cand, lid=C['lidMax'], lift=float(lf)); pts.append(kit_points_ue([DIAG, PLI]))
    KP = np.concatenate(pts); ya = math.radians(cand['yaw']); org = np.array([cand['x'], cand['y'], FLOOR_Z + C['floorGap']])
    def to_local(P): d = P - org; return np.stack([math.cos(ya) * d[:, 0] + math.sin(ya) * d[:, 1], -math.sin(ya) * d[:, 0] + math.cos(ya) * d[:, 1], d[:, 2]], 1)
    KL = to_local(KP); lo, hi = KL.min(0), KL.max(0); R['sweptBoxCaseLocal'] = [[round(v, 3) for v in lo], [round(v, 3) for v in hi]]
    R['sweptFootprintUE'] = hull2(KP[:, :2]); pose(cand); R['closedFootprintUE'] = hull2(kit_points_ue([BASE, LID])[:, :2])
    R['sweptBoundsUE'] = [[round(v, 3) for v in KP.min(0)], [round(v, 3) for v in KP.max(0)]]
    # robot clips: distance from every frame's robot vertices to the kit's swept box (case-local), then exact nearest at the closest frame
    rob_rep = {}
    for an, frames in CLIPS.items():
        dmin, fmin = 1e9, None
        for f, P in frames:
            d = float(box_dist(to_local(P), lo, hi).min())
            if d < dmin: dmin, fmin = d, f
        P = dict(frames)[fmin]; exact = 1e9
        for th, lf in ((0.0, 0.0), (C['lidMax'], C['liftCm'])):
            pose(cand, lid=th, lift=lf); bv, _ = bvh_of([BASE, LID, DIAG, PLI]); PB = u2b(P)
            for p in PB[np.argsort(box_dist(to_local(P), lo, hi))[:400]]:
                r = bv.find_nearest(Vector(p), 200.0)
                if r[0] is not None: exact = min(exact, r[3])
        rob_rep[an] = {'frames': len(frames), 'minToSweptBoxCm': round(dmin, 2), 'atFrame': fmin, 'exactMinToKitCm': round(exact, 2)}
    R['robotClips'] = rob_rep
    # route capsule (station-capsule: radius 32 along stop -> work root, z 1.73 .. 179.73) and its AABB
    A_, B_ = FIT['stage324StopsXY'][0], FIT['benchRoot'][:2]; hd = seg_dist2(KP[:, :2], A_, B_)
    cb = np.array(CAP['bounds']); inside = np.all((KP >= cb[0]) & (KP <= cb[1]), 1)
    R['routeCapsule'] = {'radiusCm': CAP['radiusCm'], 'minAxisDistanceCm': round(float(hd.min()), 2), 'clearanceCm': round(float(hd.min()) - CAP['radiusCm'], 2),
                         'kitPointsInsideCapsuleAABB': int(inside.sum())}
    # locker drawer pull-out zone (MAIN333 SM_KitDrawerInsert front y 205, 48 cm travel)
    dz = np.array(C['lockerZone']); R['lockerZone'] = {'box': C['lockerZone'], 'minDistanceCm': round(float(box_dist(KP, dz[0], dz[1]).min()), 2)}
    # sight lines: operator eyes -> screen and service-panel targets; blocked by the kit closed or fully open (lid 105 + tools up 12)
    sight = {}
    for state, (th, lf) in (('closed', (0.0, 0.0)), ('open', (C['lidMax'], C['liftCm']))):
        pose(cand, lid=th, lift=lf); bv, _ = bvh_of([BASE, LID, DIAG, PLI]); res = {}
        for tname, tgt in C['sightTargets'].items():
            n = blk = 0
            for e in C['eyes']:
                for t in tgt:
                    E, T = Vector(u2b([e])[0]), Vector(u2b([t])[0]); d = T - E; L = d.length; h = bv.ray_cast(E, d.normalized(), L)
                    n += 1; blk += h[0] is not None
            res[tname] = {'rays': n, 'blockedByKit': blk}
        sight[state] = res
    R['sightLines'] = sight
    REP['candidates'][cand['id']] = R
    print('PM_CHECK', cand['id'], json.dumps({'closed': R['closed']['overlaps'], 'lid': R['lidSweep']['worst'], 'robot': rob_rep, 'cap': R['routeCapsule'],
                                               'locker': R['lockerZone']['minDistanceCm'], 'sight': sight}, ensure_ascii=False), flush=True)

# ------------------------------------------------------------------ plan data for the top view
plan = {'station': [], 'robot': {}, 'capsule': {'stop': FIT['stage324StopsXY'][0], 'root': FIT['benchRoot'][:2], 'radius': CAP['radiusCm'], 'aabb': CAP['bounds']},
        'screen': FIT['screen'], 'contact': FIT['surfacePoint'], 'lockerZone': C['lockerZone'], 'eyes': C['eyes']}
for lab, T in STN:
    P = T.reshape(-1, 3); plan['station'].append({'label': lab, 'zmin': round(float(P[:, 2].min()), 2), 'zmax': round(float(P[:, 2].max()), 2), 'hull': hull2(P[:, :2])})
for an, frames in CLIPS.items(): plan['robot'][an] = [{'f': f, 'zmin': round(float(P[:, 2].min()), 1), 'zmax': round(float(P[:, 2].max()), 1), 'hull': hull2(P[:, :2])} for f, P in frames[::2]]
plan['candidates'] = {k: {'closed': v['closedFootprintUE'], 'swept': v['sweptFootprintUE'], 'pose': v['poseUE']} for k, v in REP['candidates'].items()}
json.dump(plan, open(os.path.join(OUT, 'plan-data.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False)

# ------------------------------------------------------------------ key renders (CPU Cycles) for the recommended candidate
if C.get('render'):
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'NONE'
    S2 = PMS
    S2.render.engine = 'CYCLES'; S2.cycles.device = 'CPU'; S2.cycles.samples = C['render']['samples']; S2.cycles.use_adaptive_sampling = True; S2.cycles.adaptive_threshold = 0.03
    S2.cycles.use_denoising = True; S2.cycles.denoiser = 'OPENIMAGEDENOISE'
    if hasattr(S2.cycles, 'denoising_use_gpu'): S2.cycles.denoising_use_gpu = False
    S2.render.threads_mode = 'FIXED'; S2.render.threads = 4; S2.render.film_transparent = False; S2.view_settings.view_transform = 'AgX'
    S2.render.image_settings.file_format = 'PNG'; S2.render.image_settings.color_mode = 'RGB'; S2.render.resolution_percentage = C['render'].get('percent', 100)
    w = bpy.data.worlds.new('PM_World'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.30, 0.31, 0.33, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.8
    S2.world = w
    for nm, az, el, e in (('pm_key', 250.0, 60.0, 2.4), ('pm_fill', 110.0, 35.0, 0.7)):
        ld = bpy.data.lights.new(nm, 'SUN'); ld.energy = e; ld.angle = math.radians(12); lo_ = bpy.data.objects.new(nm, ld); COLL.objects.link(lo_)
        dv = Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
        lo_.rotation_euler = (-Vector(u2b([tuple(dv)])[0])).to_track_quat('-Z', 'Y').to_euler()
    rb = {}
    for lab in C['render'].get('exclude', []):                              # superseded by the MAIN333 pocket meshes: checked, not drawn
        for o in COLL.objects:
            if o.name == ('stn_' + lab)[:63]: o.hide_render = True
    cand = [c for c in C['candidates'] if c['id'] == C['render']['candidate']][0]
    for shot in C['render']['shots']:
        for o in list(COLL.objects):
            if o.name.startswith('pm_robot_'): bpy.data.objects.remove(o, do_unlink=True)
        if shot.get('robot'): bake_robot(*shot['robot'])
        pose(cand, lid=shot['lid'], lift=shot['lift'])
        cd = bpy.data.cameras.new('pm_cam'); co = bpy.data.objects.new('pm_cam', cd); COLL.objects.link(co); S2.camera = co
        E, T = Vector(u2b([shot['eye']])[0]), Vector(u2b([shot['target']])[0]); co.location = E; co.rotation_euler = (T - E).to_track_quat('-Z', 'Y').to_euler()
        cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(shot['hfov']); cd.clip_start = 1.0; cd.clip_end = 20000.0
        S2.render.resolution_x, S2.render.resolution_y = shot['res']; f = os.path.join(OUT, shot['file']); S2.render.filepath = f
        bpy.ops.render.render(write_still=True, scene=S2.name); bpy.data.objects.remove(co, do_unlink=True); rb[shot['file']] = shot
        print('PM_RENDER', shot['file'], flush=True)
    REP['renders'] = rb
json.dump(REP, open(os.path.join(OUT, 'mount-check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('PM_CHECK done', flush=True)
