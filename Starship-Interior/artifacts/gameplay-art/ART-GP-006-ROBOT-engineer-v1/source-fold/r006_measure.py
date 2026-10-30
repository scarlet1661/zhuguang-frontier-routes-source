# ART-GP-006-ROBOT P0-fold (Claude): envelopes, rigid-mechanism check, capsule distance diagnostic (E234-01) and signed joint / wheel
# kinematics evidence (E234-02) for the fold greybox, from its own actions.
# Every part is rigid on one bone, so a frame is exact as rest vertices x (pose matrix @ bind inverse) of that bone (cross-checked against
# Blender's evaluated armature modifier).
#   envelope: per action and frame height, lowest point, width (UE y), depth (UE x), max horizontal radial; per-frame series for the fold clips
#   rigid:    parts on bones that are neither the same nor parent / child must not intersect (AABB, then BVH triangle overlap), every frame
#             of the fold, move and work actions, every 2nd frame otherwise
#   capsule:  real distance to the existing crew capsule (radius 32, half height 89, bottom at the robot origin: axis segment z 32..146);
#             outside vertices are split into lower cap / side / upper cap - a horizontal radial check is NOT capsule containment
#   signed:   per joint parent, rest local axes (UE), axis in bone-local terms, measured endpoint of a +30 deg / +5 cm test; wheel contact
#             velocity residuals for forward / back / right / left / yaw right / yaw left, plus a wrong-sign counter-example
# Reports in UE cm (x forward, y right, z up; Blender y negated). Usage: blender -b Robot_fold_source.blend --python r006_measure.py -- <reports dir> <npz>
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:]
REP, NPZ = argv[0], argv[1]; os.makedirs(REP, exist_ok=True)
SC = bpy.context.scene
META = json.loads(bpy.data.texts['r006_parts.json'].as_string())
CAP = {'radiusCm': 32.0, 'halfHeightCm': 89.0, 'segmentZCm': [32.0, 146.0], 'note': 'robot origin = capsule bottom (crew capsule foot); EngineerPawn.cpp:17,90'}
NPZ_FRAMES = {'A_ready': [0], 'A_folded': [0], 'A_fold_cycle': [0, 10, 20, 30, 40, 50, 60, 120, 135, 150, 165, 180, 200], 'A_fold_interrupt': list(range(0, 251, 5)),
              'A_move': [0, 24], 'A_crab': [0, 24], 'A_turn': [0, 8, 32, 48], 'A_wait': [0, 60], 'A_work': [0, 60, 110, 180]}
SERIES = ('A_fold_cycle', 'A_fold_interrupt')


def ue(p):
    return [round(float(p[0]), 4), round(float(-p[1]), 4), round(float(p[2]), 4)]


def set_action(arm, name):
    act = bpy.data.actions[name]; arm.animation_data_create(); arm.animation_data.action = act
    if hasattr(arm.animation_data, 'action_slot') and act.slots:
        arm.animation_data.action_slot = act.slots[0]
    return int(round(act.frame_range[0])), int(round(act.frame_range[1]))


def capsule_dist(P):
    z = np.clip(P[:, 2], CAP['segmentZCm'][0], CAP['segmentZCm'][1])
    d = np.sqrt(P[:, 0] ** 2 + P[:, 1] ** 2 + (P[:, 2] - z) ** 2) - CAP['radiusCm']
    region = np.where(P[:, 2] < CAP['segmentZCm'][0], 0, np.where(P[:, 2] > CAP['segmentZCm'][1], 2, 1))   # 0 lower cap, 1 side, 2 upper cap
    return d, region


rep = {'units': 'UE cm (x forward, y right, z up); origin = centre of the support area on the floor', 'capsule': CAP, 'objects': {}}
joints = {'rule': 'parts on the same bone or on parent / child bones meet at a joint housing by design; every other pair must not intersect', 'objects': {}}
capsule = {'capsule': CAP, 'rule': 'distance to the axis segment minus radius; > 0 = outside. Horizontal radial <= 32 only proves the side band, not containment',
           'states': {}}
npz = {}
for obname, st in META['states'].items():
    ob = bpy.data.objects[obname]; arm = bpy.data.objects[st['rig']]
    BN = [b.name for b in arm.data.bones]; PARENT = {b.name: (b.parent.name if b.parent else None) for b in arm.data.bones}
    BIND_INV = {b.name: np.array(b.matrix_local.inverted()) for b in arm.data.bones}
    me = ob.data; co = np.array([v.co[:] for v in me.vertices])
    vg = {g.index: g.name for g in ob.vertex_groups}
    vb = np.array([BN.index(vg[max(v.groups, key=lambda g: g.weight).group]) for v in me.vertices])
    polys = [list(p.vertices) for p in me.polygons]
    parts, fi = [], 0
    for p in META['parts'][obname]:
        fs = polys[fi:fi + p['faces']]; fi += p['faces']
        vids = sorted({v for f in fs for v in f}); remap = {v: i for i, v in enumerate(vids)}
        parts.append(dict(p, vids=np.array(vids), tris=[[remap[v] for v in f] for f in fs]))
    assert fi == len(polys)
    vpart = np.empty(len(co), dtype=object)
    for p in parts:
        vpart[p['vids']] = p['name']
    adj = lambda a, b: a == b or PARENT[a] == b or PARENT[b] == a
    pair_list = [(i, j) for i in range(len(parts)) for j in range(i + 1, len(parts)) if not adj(parts[i]['bone'], parts[j]['bone'])]

    def posed():
        M = {pb.name: np.array(pb.matrix) @ BIND_INV[pb.name] for pb in arm.pose.bones}
        out = np.empty_like(co)
        for bi, name in enumerate(BN):
            m = vb == bi
            if m.any():
                out[m] = co[m] @ M[name][:3, :3].T + M[name][:3, 3]
        return out
    oe = {'triangles': int(sum(len(f) - 2 for f in polys)), 'vertices': int(len(co)), 'parts': len(parts), 'bones': len(BN), 'states': {}, 'series': {}}
    jo = {'pairsPerFrame': len(pair_list), 'framesChecked': 0, 'overlaps': []}
    wheel_parts = [k for k, p in enumerate(parts) if p['name'].startswith('tyre_')]
    contact = {}
    for state, acts in st.items():
        if state == 'rig':
            continue
        se = {'actions': {}}; cs = {'actions': {}}
        for an in acts:
            f0, f1 = set_action(arm, an)
            step = 1 if state in ('deploying_stowing', 'moving', 'working') else 2
            rows, crow, ser = [], [], []
            out_parts = {}
            for f in range(f0, f1 + 1):
                SC.frame_set(f); P = posed()
                r = np.hypot(P[:, 0], P[:, 1])
                rows.append([r.max(), np.ptp(P[:, 1]), np.ptp(P[:, 0]), P[:, 2].max(), P[:, 2].min(), P[:, 0].min(), P[:, 0].max(), -P[:, 1].max(), -P[:, 1].min()])
                d, reg = capsule_dist(P); o = d > 1e-3
                crow.append([int(o.sum()), float(d.max()), int((o & (reg == 0)).sum()), int((o & (reg == 1)).sum()), int((o & (reg == 2)).sum()),
                             float(d[reg == 0].max()) if (reg == 0).any() else 0.0, float(d[reg == 1].max()) if (reg == 1).any() else 0.0,
                             float(d[reg == 2].max()) if (reg == 2).any() else 0.0])
                for pn in set(vpart[o]):
                    out_parts[pn] = max(out_parts.get(pn, 0.0), float(d[(vpart == pn) & o].max()))
                if an in SERIES:
                    ser.append([f, round(float(P[:, 2].max()), 3), round(float(r.max()), 3)])
                for k in wheel_parts:
                    contact.setdefault(parts[k]['name'], []).append(float(P[parts[k]['vids'], 2].min()))
                if f in NPZ_FRAMES.get(an, []):
                    npz['%s|%s|%d' % (obname, an, f)] = P.astype(np.float32)
                if (f - f0) % step == 0:
                    jo['framesChecked'] += 1
                    lo = [P[p['vids']].min(0) for p in parts]; hi = [P[p['vids']].max(0) for p in parts]
                    cand = [(i, j) for i, j in pair_list if np.all(lo[i] <= hi[j] + 0.05) and np.all(lo[j] <= hi[i] + 0.05)]
                    trees = {}
                    for i, j in cand:
                        for k in (i, j):
                            if k not in trees:
                                trees[k] = BVHTree.FromPolygons([tuple(v) for v in P[parts[k]['vids']]], parts[k]['tris'])
                        hit = trees[i].overlap(trees[j])
                        if hit:
                            jo['overlaps'].append({'action': an, 'frame': f, 'a': parts[i]['name'], 'b': parts[j]['name'], 'trianglePairs': len(hit)})
            a = np.array(rows); c = np.array(crow)
            se['actions'][an] = {'frames': f1 - f0 + 1, 'maxRadialCm': round(float(a[:, 0].max()), 3), 'maxWidthCm': round(float(a[:, 1].max()), 3),
                                 'maxDepthCm': round(float(a[:, 2].max()), 3), 'maxHeightCm': round(float(a[:, 3].max()), 3), 'minHeightCm': round(float(a[:, 3].min()), 3),
                                 'lowestCm': round(float(a[:, 4].min()), 3), 'xRangeCm': [round(float(a[:, 5].min()), 3), round(float(a[:, 6].max()), 3)],
                                 'yRangeCm': [round(float(a[:, 7].min()), 3), round(float(a[:, 8].max()), 3)]}
            cs['actions'][an] = {'maxOutsideVertices': int(c[:, 0].max()), 'maxOutsideCm': round(float(c[:, 1].max()), 4),
                                 'lowerCap': {'maxVertices': int(c[:, 2].max()), 'maxOutsideCm': round(float(c[:, 5].max()), 4)},
                                 'side': {'maxVertices': int(c[:, 3].max()), 'maxOutsideCm': round(float(c[:, 6].max()), 4)},
                                 'upperCap': {'maxVertices': int(c[:, 4].max()), 'maxOutsideCm': round(float(c[:, 7].max()), 4)},
                                 'partsOutside': {k: round(v, 3) for k, v in sorted(out_parts.items(), key=lambda t: -t[1])}}
            if ser:
                oe['series'][an] = ser
        acts_ = se['actions'].values()
        se.update({k: round(max(x[k] for x in acts_), 3) for k in ('maxRadialCm', 'maxWidthCm', 'maxDepthCm', 'maxHeightCm')})
        se['lowestCm'] = round(min(x['lowestCm'] for x in acts_), 3)
        oe['states'][state] = se; capsule['states'][state] = cs
    oe['wheelContact'] = {k: {'minCm': round(min(v), 3), 'maxCm': round(max(v), 3)} for k, v in contact.items()}
    errs = []
    for an in ('A_fold_cycle', 'A_work'):
        f0, f1 = set_action(arm, an); SC.frame_set((f0 + f1) // 2); P = posed()
        dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg).to_mesh()
        E = np.array([v.co[:] for v in ev.vertices]); ob.evaluated_get(dg).to_mesh_clear()
        errs.append(float(np.abs(E - P).max()))
    oe['rigidVsBlenderMaxErrCm'] = max(errs)
    rep['objects'][obname] = oe
    jo['overlapPairs'] = sorted({(o['a'], o['b']) for o in jo['overlaps']})
    first = {}
    for o in jo['overlaps']:
        first.setdefault((o['a'], o['b']), dict(o, framesHit=0))['framesHit'] += 1
    jo['pass'] = not jo['overlaps']; jo['overlaps'] = list(first.values())
    joints['objects'][obname] = {'parts': [{k: p[k] for k in ('name', 'bone', 'zone', 'faces')} for p in parts], **jo}
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
    npz['%s|rest' % obname] = co.astype(np.float32)
    npz['%s|faceidx' % obname] = np.array([v for f in polys for v in f], dtype=np.int32)
    npz['%s|facelen' % obname] = np.array([len(f) for f in polys], dtype=np.int32)
    npz['%s|zone' % obname] = np.array([a.value for a in me.attributes['zone'].data], dtype=np.int32)
    npz['%s|bone' % obname] = vb.astype(np.int32)
    d, reg = capsule_dist(co); o = d > 1e-3                              # bind (ready) numbers for the E234-01 comparison
    capsule['bindPose'] = {'outsideVertices': int(o.sum()), 'maxOutsideCm': round(float(d.max()), 4), 'lowerCapVertices': int((o & (reg == 0)).sum()),
                           'sideVertices': int((o & (reg == 1)).sum()), 'upperCapVertices': int((o & (reg == 2)).sum()),
                           'maxRadialCm': round(float(np.hypot(co[:, 0], co[:, 1]).max()), 3),
                           'codexP0': {'outsideVertices': 344, 'maxOutsideCm': 6.821096, 'note': 'MAIN234 E234-01 on the P0 bind pose'}}

# ------------------------------------------------------------------ E234-02 signed joints and wheel kinematics (measured on the posed rig)
arm = bpy.data.objects['Armature']; arm.animation_data.action = None
J = {b['bone']: b for b in META['rigs']['SK_RobotA_Greybox']}
R = {b.name: b.matrix_local.copy() for b in arm.data.bones}


def axis_bl(name):
    a = J[name]['axisUE']                                                  # the P0 table stored the point-mapped axis (x, -y, z)
    return Vector((a[0], -a[1], a[2])).normalized()


def joint_T(name, v):
    b = arm.data.bones[name]
    if J[name]['joint'] == 'rot':
        return Matrix.Translation(b.head_local) @ Matrix.Rotation(math.radians(v), 4, axis_bl(name)) @ Matrix.Translation(-b.head_local)
    return Matrix.Translation(axis_bl(name) * v)


def pose(vals):
    for pb in arm.pose.bones:
        moving = J[pb.name]['joint'] != 'fixed'
        pb.matrix_basis = (R[pb.name].inverted() @ joint_T(pb.name, vals.get(pb.name, 0.0)) @ R[pb.name]) if moving else Matrix.Identity(4)
    bpy.context.view_layer.update()
    return {pb.name: pb.matrix.copy() for pb in arm.pose.bones}


signed = {'convention': {'authoring': 'Blender right-handed, +X forward, +Y = robot LEFT, +Z up; joint value = right-hand rotation about the listed Blender axis',
                         'ue': 'UE cm, +X forward, +Y right, +Z up (UE point = (x, -y, z)). A rotation axis is a pseudo-vector: under this reflection the same '
                               'physical rotation is about UE axis (-ax, ay, -az) by the same angle, or equivalently about the point-mapped axis (ax, -ay, az) '
                               'by the opposite angle. Endpoints below are measured on the posed rig, so they need no convention to read.',
                         'yaw': 'authoring +theta about +Z turns +X toward Blender +Y = UE -Y, i.e. UE yaw -theta (UE positive yaw turns +X toward +Y)'},
          'joints': [], 'wheelTests': [], 'clipChecks': {}}
pose({})
for b in arm.data.bones:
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
            ent['test'] = {'valueDeg': 30.0, 'pointUE_at0': ue(p0), 'pointUE_atPlus': ue(p1), 'moveUE': ue(p1 - p0),
                           'ueRightHandAxisSameAngle': [round(-a_bl.x, 4), round(a_bl.y, 4), round(-a_bl.z, 4)]}
        else:
            M0 = pose({})[b.name]; M1 = pose({b.name: 5.0})[b.name]
            ent['test'] = {'valueCm': 5.0, 'headMoveUE': ue((M1 @ M0.inverted() @ b.head_local) - b.head_local)}
        ent['demoRange'] = J[b.name].get('demoRange'); ent['unit'] = J[b.name].get('unit')
    signed['joints'].append(ent)
pose({})
WRc = META['A']['wheelRadiusCm']; AX = {'fl': (1, 1), 'fr': (1, -1), 'bl': (-1, 1), 'br': (-1, -1)}; MODc = abs(META['A']['steerAxesCm'][0][0])
SCEN = [('forward', (47.89, 0.0), 0.0), ('backward', (-47.89, 0.0), 0.0), ('right', (0.0, 47.89), 0.0), ('left', (0.0, -47.89), 0.0),
        ('yawRight', (0.0, 0.0), 0.6), ('yawLeft', (0.0, 0.0), -0.6)]


def wheel_cmd(v_ue, w_ue, nm):
    sx, sy = AX[nm]; r_ue = (sx * MODc, -sy * MODc)                          # contact point under the steer axis (UE)
    vw = (v_ue[0] - w_ue * r_ue[1], v_ue[1] + w_ue * r_ue[0])                  # UE: v + yaw x r, positive yaw turns +X toward +Y
    vb = (vw[0], -vw[1]); spd = math.hypot(*vb)
    steer = math.degrees(math.atan2(vb[1], vb[0])) if spd > 1e-9 else 0.0
    if steer > 90:
        steer -= 180; spd = -spd
    elif steer < -90:
        steer += 180; spd = -spd
    return steer, math.degrees(spd / WRc), r_ue


def residual(v_ue, w_ue, cmd, sign=1.0, dt=0.01):
    """No-slip residual: body point velocity at each contact + contact velocity from the wheel spin (Blender world = body frame)."""
    vals = {'steer_' + nm: c[0] for nm, c in cmd.items()}
    M0 = pose(vals)
    vals1 = dict(vals); vals1.update({'wheel_' + nm: sign * c[1] * dt for nm, c in cmd.items()})
    M1 = pose(vals1)
    v_bl = Vector((v_ue[0], -v_ue[1], 0.0)); w_bl = -w_ue; out = {}
    for nm in cmd:
        sa = M0['steer_' + nm].translation                                    # steer axis passes through the wheel centre
        c = Vector((sa.x, sa.y, 0.0))                                          # material point at the bottom of the tyre at t0
        c1 = M1['wheel_' + nm] @ M0['wheel_' + nm].inverted() @ c
        res = v_bl + Vector((-w_bl * c.y, w_bl * c.x, 0.0)) + (c1 - c) / dt; res.z = 0.0
        out[nm] = round(res.length, 4)
    pose({})
    return out


for name, v_ue, w_ue in SCEN:
    cmd = {nm: wheel_cmd(v_ue, w_ue, nm) for nm in AX}
    good = residual(v_ue, w_ue, cmd); bad = residual(v_ue, w_ue, cmd, sign=-1.0)
    signed['wheelTests'].append({'case': name, 'bodyVelocityUE': list(v_ue), 'yawRateUE': w_ue,
                                 'wheels': {nm: {'steerAuthoringDeg': round(c[0], 3), 'headingUEDeg': round(-c[0], 3), 'spinAuthoringDegS': round(c[1], 3),
                                                 'contactUE': [round(c[2][0], 3), round(c[2][1], 3)], 'residualCmS': good[nm], 'wrongSignResidualCmS': bad[nm]}
                                            for nm, c in cmd.items()},
                                 'maxResidualCmS': max(good.values()), 'minWrongSignResidualCmS': min(bad.values())})
    print('R006F_WHEEL', name, max(good.values()), min(bad.values()), flush=True)
# the demonstration clips follow the same kinematics: their own steer values and spin rate against the body motion they stand for
for an, v_ue, nlo in (('A_move', (47.89, 0.0), 'forward'), ('A_crab', (0.0, -47.89), 'robot LEFT (UE -Y)')):
    set_action(arm, an); SC.frame_set(10)
    ax_ = {nm: arm.pose.bones['wheel_' + nm].matrix.to_3x3().col[1] for nm in AX}   # posed axle (rest -Y): steer phi gives (sin phi, -cos phi, 0)
    st_ = {nm: math.degrees(math.atan2(a.x, -a.y)) for nm, a in ax_.items()}
    arm.animation_data.action = None
    spin = 360.0 / META['A']['wheelRevolutionS']
    cmd = {nm: (st_[nm], spin, (AX[nm][0] * MODc, -AX[nm][1] * MODc)) for nm in AX}
    signed['clipChecks'][an] = {'impliedBodyUE': list(v_ue), 'meaning': nlo, 'steerAuthoringDeg': {k: round(v, 3) for k, v in st_.items()},
                                'spinAuthoringDegS': round(spin, 3), 'residualCmS': residual(v_ue, 0.0, cmd)}
signed['clipChecks']['A_turn'] = {'meaning': 'root +90 authoring = UE yaw -90 (turns LEFT); steer fl -45 fr +45 bl +45 br -45; fl / bl roll backward',
                                  'note': 'same command as the yawLeft wheel test'}
json.dump(rep, open(os.path.join(REP, 'envelope.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(joints, open(os.path.join(REP, 'joints.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(capsule, open(os.path.join(REP, 'capsule.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(signed, open(os.path.join(REP, 'rig-signed.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
np.savez_compressed(NPZ, **npz)
A = rep['objects']['SK_RobotA_Greybox']
print('R006F_MEASURE', json.dumps({s: (v['maxRadialCm'], v['maxWidthCm'], v['maxHeightCm'], v['lowestCm']) for s, v in A['states'].items()}), flush=True)
print('R006F_JOINTS', joints['objects']['SK_RobotA_Greybox']['pass'], joints['objects']['SK_RobotA_Greybox']['framesChecked'],
      joints['objects']['SK_RobotA_Greybox']['overlapPairs'][:12], flush=True)
print('R006F_CAPSULE', json.dumps(capsule['bindPose']), flush=True)
print('R006F_CLIPS', json.dumps(signed['clipChecks']['A_move']['residualCmS']), json.dumps(signed['clipChecks']['A_crab']['residualCmS']), flush=True)
