# ART-GP-006-ROBOT P1 (Claude): full-frame measurements of the P1 LODs against the frozen greybox mechanism, from the demonstration actions.
# Every part is rigid on one bone, so a frame is exact as rest vertices x (pose matrix @ bind inverse) (cross-checked against Blender's
# evaluated armature modifier). Reports in UE cm (x forward, y right, z up; Blender y negated).
#   envelope.json   per LOD and for the greybox reference (same frames): per action height / lowest / radial / width / depth, per-frame series
#   capsule.json    real distance to the existing crew capsule (r 32, half height 89, axis z 32..146), split into lower cap / side / upper cap
#   joints.json     bind contacts between bones (designed housings), intersections of every other part pair in every frame (parent / child
#                   pairs included, unlike P0-fold), and the smallest clearances per part pair (vertex-to-surface, every frame)
#   rig-signed.json measured +30 deg / +5 cm endpoints per joint, E236-01 pseudo-vector check, wheel no-slip tests with a wrong-sign counter-example
#   motion-check.json  the keyed actions against the procedural contract: F mapping, scan, wheel angle = displacement / R, root at rest
# Usage: blender -b Robot_P1_source.blend --python r006p1_measure.py -- <reports dir> <npz> <meta json>
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:]
REP, NPZ, META_JSON = argv[0], argv[1], argv[2]; os.makedirs(REP, exist_ok=True)
SC = bpy.context.scene; ARM = bpy.data.objects['Armature']
META = json.load(open(META_JSON, encoding='utf-8'))
CAP = {'radiusCm': 32.0, 'halfHeightCm': 89.0, 'segmentZCm': [32.0, 146.0], 'note': 'robot origin = capsule bottom (crew capsule foot); EngineerPawn.cpp:17,90'}
OBJS = ['SK_RobotA_LOD0', 'SK_RobotA_LOD1', 'SK_RobotA_LOD2', 'SK_RobotA_GreyRef']
ACTIONS = [a for st in META['states'].values() for a in st]
BN = [b.name for b in ARM.data.bones]; PARENT = {b.name: (b.parent.name if b.parent else None) for b in ARM.data.bones}
BIND_INV = {b.name: np.array(b.matrix_local.inverted()) for b in ARM.data.bones}
WR = META['A']['wheelRadiusCm']


def set_action(name):
    act = bpy.data.actions[name]; ARM.animation_data_create(); ARM.animation_data.action = act
    if hasattr(ARM.animation_data, 'action_slot') and act.slots:
        ARM.animation_data.action_slot = act.slots[0]
    return int(round(act.frame_range[0])), int(round(act.frame_range[1]))


def bone_mats():
    return {pb.name: np.array(pb.matrix) @ BIND_INV[pb.name] for pb in ARM.pose.bones}


def capsule_dist(P):
    z = np.clip(P[:, 2], 32.0, 146.0); d = np.sqrt(P[:, 0] ** 2 + P[:, 1] ** 2 + (P[:, 2] - z) ** 2) - 32.0
    return d, np.where(P[:, 2] < 32.0, 0, np.where(P[:, 2] > 146.0, 2, 1))


class Obj:
    def __init__(self, name):
        ob = bpy.data.objects[name]; me = ob.data; vg = {g.index: g.name for g in ob.vertex_groups}
        self.name, self.ob = name, ob
        self.co = np.array([v.co[:] for v in me.vertices]); self.vb = np.array([BN.index(vg[v.groups[0].group]) for v in me.vertices])
        self.polys = [list(p.vertices) for p in me.polygons]
        self.tris = int(sum(len(p) - 2 for p in self.polys))
        if 'part' in me.attributes:
            pa = [a.value for a in me.attributes['part'].data]
            names = [p['name'] for p in META['parts'][int(name[-1])]]
            groups = {}
            for fi, p in enumerate(self.polys):
                groups.setdefault(pa[fi], []).append(p)
            self.parts = []
            for pi, fs in sorted(groups.items()):
                vids = sorted({v for f in fs for v in f}); remap = {v: i for i, v in enumerate(vids)}
                tri = [[remap[f[0]], remap[f[i]], remap[f[i + 1]]] for f in fs for i in range(1, len(f) - 1)]
                self.parts.append({'name': names[pi], 'bone': BN[self.vb[vids[0]]], 'vids': np.array(vids), 'tris': tri})
        else:
            self.parts = None

    def posed(self, M):
        out = np.empty_like(self.co)
        for bi, n in enumerate(BN):
            m = self.vb == bi
            if m.any():
                out[m] = self.co[m] @ M[n][:3, :3].T + M[n][:3, 3]
        return out


objs = [Obj(n) for n in OBJS]
for o in objs:
    o.ob.hide_viewport = False
env = {'units': 'UE cm (x forward, y right, z up); origin = centre of the support area on the floor', 'objects': {}}
cap = {'capsule': CAP, 'rule': 'distance to the axis segment minus radius; > 0 = outside. A horizontal radial <= 32 only proves the side band, not containment',
       'objects': {}}
joints = {'rule': 'bind contacts between bones are designed housings (listed); every other part pair on different bones, parent / child included, must not '
                  'intersect in any frame; clearances are vertex-to-surface minima over all frames', 'objects': {}}
mcheck = {'actions': {}}
ADJ = lambda a, b: PARENT[a] == b or PARENT[b] == a


def tri_tree(P, part):
    return BVHTree.FromPolygons([tuple(v) for v in P[part['vids']]], part['tris'])


for o in objs:
    rv = np.round(o.co.astype(np.float32).astype(np.float64), 3) + 0.0; rv = rv[np.lexsort(rv.T[::-1])]
    oe = {'triangles': o.tris, 'vertices': int(len(o.co)), 'restVertexHash': __import__('hashlib').sha256(rv.tobytes()).hexdigest(),
          'actions': {}, 'series': {}}; oc = {'actions': {}}
    jo = None; cache = {}
    if o.parts:
        for pb in ARM.pose.bones:
            pb.matrix_basis.identity()
        ARM.animation_data.action = None; SC.frame_set(0)
        P0 = o.posed(bone_mats()); trees = [tri_tree(P0, p) for p in o.parts]
        housings = []
        for i in range(len(o.parts)):
            for j in range(i + 1, len(o.parts)):
                a, b = o.parts[i], o.parts[j]
                if a['bone'] != b['bone'] and trees[i].overlap(trees[j]):
                    housings.append([a['name'], b['name'], a['bone'], b['bone'], ADJ(a['bone'], b['bone'])])
        hset = {(h[0], h[1]) for h in housings}
        pairs = [(i, j) for i in range(len(o.parts)) for j in range(i + 1, len(o.parts)) if o.parts[i]['bone'] != o.parts[j]['bone']
                 and (o.parts[i]['name'], o.parts[j]['name']) not in hset]
        jo = {'bindContacts': housings, 'pairsMonitored': len(pairs), 'framesChecked': 0, 'intersections': {}, 'clearance': {}}
    for an in ACTIONS:
        f0, f1 = set_action(an); rows, crow, ser = [], [], []
        for f in range(f0, f1 + 1):
            SC.frame_set(f); M = bone_mats(); P = o.posed(M)
            r = np.hypot(P[:, 0], P[:, 1])
            rows.append([r.max(), np.ptp(P[:, 1]), np.ptp(P[:, 0]), P[:, 2].max(), P[:, 2].min()])
            ser.append([f, round(float(P[:, 2].max()), 3), round(float(r.max()), 3), round(float(P[:, 2].min()), 3)])
            d, reg = capsule_dist(P); out = d > 1e-3
            crow.append([int(out.sum()), float(d.max()), int((out & (reg == 0)).sum()), int((out & (reg == 1)).sum()), int((out & (reg == 2)).sum()),
                         float(d[reg == 1].max()) if (reg == 1).any() else 0.0, float(d[reg == 2].max()) if (reg == 2).any() else 0.0])
            if jo is not None:
                jo['framesChecked'] += 1
                lo = [P[p['vids']].min(0) for p in o.parts]; hi = [P[p['vids']].max(0) for p in o.parts]
                near = [(i, j) for i, j in pairs if np.all(lo[i] <= hi[j] + 2.0) and np.all(lo[j] <= hi[i] + 2.0)]
                tr = {}
                for i, j in near:
                    a, b = o.parts[i], o.parts[j]; key = a['name'] + ' | ' + b['name']
                    rel = np.round(np.linalg.solve(M[a['bone']], M[b['bone']]), 4).tobytes()   # same relative pose -> same answer
                    ck = (i, j, rel)
                    if ck not in cache:
                        for k in (i, j):
                            if k not in tr:
                                tr[k] = tri_tree(P, o.parts[k])
                        if tr[i].overlap(tr[j]):
                            cache[ck] = (True, 0.0)
                        else:
                            dmin = 2.0
                            for a_, b_ in ((i, j), (j, i)):
                                for v in P[o.parts[a_]['vids']]:
                                    hit = tr[b_].find_nearest(Vector(v), dmin)
                                    if hit[0] is not None and hit[3] < dmin:
                                        dmin = hit[3]
                            cache[ck] = (False, dmin)
                    hit_, dmin = cache[ck]
                    if hit_:
                        e = jo['intersections'].setdefault(key, {'first': [an, f], 'frames': 0}); e['frames'] += 1
                    elif dmin < jo['clearance'].get(key, {'cm': 1e9})['cm']:
                        jo['clearance'][key] = {'cm': round(float(dmin), 4), 'action': an, 'frame': f, 'bones': [a['bone'], b['bone']]}
        a = np.array(rows); c = np.array(crow)
        oe['actions'][an] = {'frames': f1 - f0 + 1, 'maxRadialCm': round(float(a[:, 0].max()), 3), 'maxWidthCm': round(float(a[:, 1].max()), 3),
                             'maxDepthCm': round(float(a[:, 2].max()), 3), 'maxHeightCm': round(float(a[:, 3].max()), 3), 'minHeightCm': round(float(a[:, 3].min()), 3),
                             'lowestCm': round(float(a[:, 4].min()), 3)}
        oe['series'][an] = ser
        oc['actions'][an] = {'maxOutsideVertices': int(c[:, 0].max()), 'maxOutsideCm': round(float(c[:, 1].max()), 4), 'lowerCapMaxVertices': int(c[:, 2].max()),
                             'sideMaxVertices': int(c[:, 3].max()), 'sideMaxOutsideCm': round(float(c[:, 5].max()), 4), 'upperCapMaxVertices': int(c[:, 4].max()),
                             'upperCapMaxOutsideCm': round(float(c[:, 6].max()), 4)}
        print('R006P1_MEASURE', o.name, an, oe['actions'][an]['maxHeightCm'], oe['actions'][an]['maxRadialCm'], flush=True)
    oe['states'] = {}
    for st, acts in META['states'].items():
        xs = [oe['actions'][x] for x in acts]
        oe['states'][st] = {k: round(max(x[k] for x in xs), 3) for k in ('maxRadialCm', 'maxWidthCm', 'maxDepthCm', 'maxHeightCm')}
        oe['states'][st]['lowestCm'] = round(min(x['lowestCm'] for x in xs), 3)
    ARM.animation_data.action = None
    for pb in ARM.pose.bones:
        pb.matrix_basis.identity()
    SC.frame_set(0)
    d, reg = capsule_dist(o.co); out = d > 1e-3
    oc['bindPose'] = {'outsideVertices': int(out.sum()), 'maxOutsideCm': round(float(d.max()), 4), 'lowerCapVertices': int((out & (reg == 0)).sum()),
                      'sideVertices': int((out & (reg == 1)).sum()), 'upperCapVertices': int((out & (reg == 2)).sum())}
    errs = []
    for an in ('A_P1_sequence', 'A_work'):
        f0, f1 = set_action(an); SC.frame_set((f0 + f1) // 2); P = o.posed(bone_mats())
        dg = bpy.context.evaluated_depsgraph_get(); ev = o.ob.evaluated_get(dg).to_mesh()
        E = np.array([v.co[:] for v in ev.vertices]); o.ob.evaluated_get(dg).to_mesh_clear()
        errs.append(float(np.abs(E - P).max()))
    oe['rigidVsBlenderMaxErrCm'] = max(errs)
    env['objects'][o.name] = oe; cap['objects'][o.name] = oc
    if jo is not None:
        jo['clearanceSmallest'] = sorted(({'pair': k, **v} for k, v in jo['clearance'].items()), key=lambda e: e['cm'])[:40]
        del jo['clearance']
        jo['pass'] = not jo['intersections']
        joints['objects'][o.name] = jo
        print('R006P1_JOINTS', o.name, jo['pass'], jo['framesChecked'], list(jo['intersections'])[:6], [(e['pair'], e['cm']) for e in jo['clearanceSmallest'][:5]], flush=True)
ARM.animation_data.action = None
for pb in ARM.pose.bones:
    pb.matrix_basis.identity()

# ------------------------------------------------------------------ signed joints (E234-02 evidence, E236-01 pseudo-vector check) and wheels
J = {b['bone']: b for b in META['rig']}
R = {b.name: b.matrix_local.copy() for b in ARM.data.bones}


def ue(p):
    return [round(float(p[0]), 4), round(float(-p[1]), 4), round(float(p[2]), 4)]


def axis_bl(name):
    a = J[name]['axisUE']
    return Vector((a[0], -a[1], a[2])).normalized()


def joint_T(name, v):
    b = ARM.data.bones[name]
    if J[name]['joint'] == 'rot':
        return Matrix.Translation(b.head_local) @ Matrix.Rotation(math.radians(v), 4, axis_bl(name)) @ Matrix.Translation(-b.head_local)
    return Matrix.Translation(axis_bl(name) * v)


def pose(vals):
    for pb in ARM.pose.bones:
        moving = J[pb.name]['joint'] != 'fixed'
        pb.matrix_basis = (R[pb.name].inverted() @ joint_T(pb.name, vals.get(pb.name, 0.0)) @ R[pb.name]) if moving else Matrix.Identity(4)
    bpy.context.view_layer.update()
    return {pb.name: pb.matrix.copy() for pb in ARM.pose.bones}


def rot_about(p, c, axis, deg):
    """right-hand rotation of point p about the line through c with direction axis (UE coordinates, plain lists)"""
    k = np.array(axis, float); k /= np.linalg.norm(k); v = np.array(p, float) - np.array(c, float); t = math.radians(deg)
    return list(np.array(c) + v * math.cos(t) + np.cross(k, v) * math.sin(t) + k * (k @ v) * (1 - math.cos(t)))


signed = {'convention': {'authoring': 'Blender right-handed, +X forward, +Y = robot LEFT, +Z up; joint value = right-hand rotation about the Blender axis',
                         'ue': 'UE point = (x, -y, z). A rotation axis is a pseudo-vector: the same physical rotation is about (-ax, ay, -az) by the same angle '
                               '(E236-01), or about the point-mapped axis (ax, -ay, az) by the opposite angle. Endpoints are measured on the posed rig.'},
          'joints': [], 'wheelTests': []}
pose({})
for b in ARM.data.bones:
    jt = J[b.name]['joint']
    ent = {'bone': b.name, 'parent': b.parent.name if b.parent else None, 'joint': jt, 'pivotUE': ue(b.head_local),
           'restLocalAxesUE': {k: ue(b.matrix_local.to_3x3().col[i]) for i, k in enumerate('XYZ')}}
    if jt != 'fixed':
        a_bl = axis_bl(b.name); a_loc = b.matrix_local.to_3x3().inverted() @ a_bl
        ent['axisBlenderWorld'] = [round(c, 4) for c in a_bl]; ent['axisBoneLocal'] = [round(c, 4) for c in a_loc]
        if jt == 'rot':
            ref = Vector((0, 0, 1)) if abs(a_bl.z) < 0.9 else Vector((1, 0, 0)); e = a_bl.cross(ref).normalized()
            p0 = b.head_local + e * 10.0
            M0 = pose({})[b.name]; M1 = pose({b.name: 30.0})[b.name]
            p1 = M1 @ M0.inverted() @ p0
            pv = [-a_bl.x + 0.0, a_bl.y + 0.0, -a_bl.z + 0.0]; old = [-a_bl.x + 0.0, -a_bl.y + 0.0, -a_bl.z + 0.0]
            pred = rot_about(ue(p0), ue(b.head_local), pv, 30.0); pred_old = rot_about(ue(p0), ue(b.head_local), old, 30.0)
            ent['test'] = {'valueDeg': 30.0, 'pointUE_at0': ue(p0), 'pointUE_atPlus': ue(p1), 'moveUE': ue(p1 - p0),
                           'ueRightHandAxisSameAngle': [round(c, 4) for c in pv],
                           'pseudoVectorPredictionErrCm': round(float(np.linalg.norm(np.array(pred) - np.array(ue(p1)))), 5),
                           'p0FoldFormulaPredictionErrCm': round(float(np.linalg.norm(np.array(pred_old) - np.array(ue(p1)))), 5)}
        else:
            M0 = pose({})[b.name]; M1 = pose({b.name: 5.0})[b.name]
            ent['test'] = {'valueCm': 5.0, 'headMoveUE': ue((M1 @ M0.inverted() @ b.head_local) - b.head_local)}
        ent['unit'] = J[b.name].get('unit')
    signed['joints'].append(ent)
pose({})
AX = {'fl': (1, 1), 'fr': (1, -1), 'bl': (-1, 1), 'br': (-1, -1)}; MODc = abs(META['A']['steerAxesCm'][0][0])
SCEN = [('forward', (47.89, 0.0), 0.0), ('backward', (-47.89, 0.0), 0.0), ('right', (0.0, 47.89), 0.0), ('left', (0.0, -47.89), 0.0),
        ('yawRight', (0.0, 0.0), 0.6), ('yawLeft', (0.0, 0.0), -0.6)]


def wheel_cmd(v_ue, w_ue, nm):
    sx, sy = AX[nm]; r_ue = (sx * MODc, -sy * MODc)
    vw = (v_ue[0] - w_ue * r_ue[1], v_ue[1] + w_ue * r_ue[0])
    vb = (vw[0], -vw[1]); spd = math.hypot(*vb)
    steer = math.degrees(math.atan2(vb[1], vb[0])) if spd > 1e-9 else 0.0
    if steer > 90:
        steer -= 180; spd = -spd
    elif steer < -90:
        steer += 180; spd = -spd
    return steer, math.degrees(spd / WR), r_ue


def residual(v_ue, w_ue, cmd, sign=1.0, dt=0.01):
    vals = {'steer_' + nm: c[0] for nm, c in cmd.items()}
    M0 = pose(vals)
    vals1 = dict(vals); vals1.update({'wheel_' + nm: sign * c[1] * dt for nm, c in cmd.items()})
    M1 = pose(vals1)
    v_bl = Vector((v_ue[0], -v_ue[1], 0.0)); w_bl = -w_ue; out = {}
    for nm in cmd:
        sa = M0['steer_' + nm].translation
        c = Vector((sa.x, sa.y, 0.0))
        c1 = M1['wheel_' + nm] @ M0['wheel_' + nm].inverted() @ c
        res = v_bl + Vector((-w_bl * c.y, w_bl * c.x, 0.0)) + (c1 - c) / dt; res.z = 0.0
        out[nm] = round(res.length, 4)
    pose({})
    return out


for name, v_ue, w_ue in SCEN:
    cmd = {nm: wheel_cmd(v_ue, w_ue, nm) for nm in AX}
    good = residual(v_ue, w_ue, cmd); bad = residual(v_ue, w_ue, cmd, sign=-1.0)
    signed['wheelTests'].append({'case': name, 'bodyVelocityUE': list(v_ue), 'yawRateUE': w_ue,
                                 'wheels': {nm: {'steerAuthoringDeg': round(c[0], 3), 'spinAuthoringDegS': round(c[1], 3), 'residualCmS': good[nm],
                                                 'wrongSignResidualCmS': bad[nm]} for nm, c in cmd.items()},
                                 'maxResidualCmS': max(good.values()), 'minWrongSignResidualCmS': min(bad.values())})

# ------------------------------------------------------------------ keyed actions against the procedural contract (motion-check.json)
s_ = lambda x: (lambda c: c * c * (3 - 2 * c))(min(1.0, max(0.0, x)))
PARK = META['fold']['parkedStanceDeg']


def basis_value(pb, name):
    """joint value of a pose bone from its matrix_basis: degrees about the joint axis or cm along the slide"""
    mb = pb.matrix_basis; Rr = R[name]; Tm = Rr @ mb @ Rr.inverted()            # joint motion in rest armature space
    jt = J[name]['joint']
    if jt == 'slide':
        return Tm.translation.dot(axis_bl(name))
    q = Tm.to_quaternion(); ax = axis_bl(name); s = Vector((q.x, q.y, q.z))
    ang = 2 * math.degrees(math.atan2(s.length, q.w))
    return ang if s.dot(ax) >= 0 else -ang


for an, rows in META['motion'].items():
    f0, f1 = set_action(an); err = {'mast_1': 0.0, 'steer': 0.0, 'scan': 0.0, 'wheel': 0.0, 'rootMotionCm': 0.0, 'rootDeg': 0.0, 'unchanged': 0.0}
    ent = None
    for f in range(f0, f1 + 1):
        SC.frame_set(f); r = rows[f - f0]
        PB = ARM.pose.bones
        rt = PB['root'].matrix_basis
        err['rootMotionCm'] = max(err['rootMotionCm'], rt.translation.length)
        err['rootDeg'] = max(err['rootDeg'], abs(math.degrees(rt.to_quaternion().angle)) if abs(rt.to_quaternion().w) < 1 else 0.0)
        if 'pan' in r:                                                     # F-driven clips (sequence / fold): exact contract mapping
            F = r['F']
            err['mast_1'] = max(err['mast_1'], abs(basis_value(PB['mast_1'], 'mast_1') - (-34.5 * s_((F - 0.15) / 0.70))))
            for nm, v in PARK.items():
                err['steer'] = max(err['steer'], abs(basis_value(PB['steer_' + nm], 'steer_' + nm) - v * s_((F - 0.8) / 0.2)))
            err['scan'] = max(err['scan'], abs(basis_value(PB['sensor_pan'], 'sensor_pan') - r['pan']), abs(basis_value(PB['sensor_tilt'], 'sensor_tilt') - r['tilt']))
            for nm in ('drawer_1', 'drawer_2', 'drawer_3', 'mast_2', 'arm_upper', 'arm_fore', 'arm_tool'):
                err['unchanged'] = max(err['unchanged'], abs(basis_value(PB[nm], nm)))
        if r.get('wheelDeg') is not None and an != 'A_work':
            for nm in AX:
                w = basis_value(PB['wheel_' + nm], 'wheel_' + nm); d = (w - r['wheelDeg'] + 180.0) % 360.0 - 180.0
                err['wheel'] = max(err['wheel'], abs(d))
    mcheck['actions'][an] = {k: round(v, 5) for k, v in err.items()}
ARM.animation_data.action = None
for pb in ARM.pose.bones:
    pb.matrix_basis.identity()
json.dump(env, open(os.path.join(REP, 'envelope.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(cap, open(os.path.join(REP, 'capsule.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(joints, open(os.path.join(REP, 'joints.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(signed, open(os.path.join(REP, 'rig-signed.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(mcheck, open(os.path.join(REP, 'motion-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('R006P1_SIGNED', [(j['bone'], j['test'].get('pseudoVectorPredictionErrCm'), j['test'].get('p0FoldFormulaPredictionErrCm')) for j in signed['joints'] if j['joint'] == 'rot'],
      flush=True)
print('R006P1_MOTION', json.dumps(mcheck['actions']), flush=True)
print('R006P1_STATES', json.dumps({o: env['objects'][o]['states'] for o in env['objects']}), flush=True)
