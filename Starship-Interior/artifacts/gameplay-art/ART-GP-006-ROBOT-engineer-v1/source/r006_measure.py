# ART-GP-006-ROBOT P0 (Claude): three-state envelopes (stowed / moving / working, plus waiting) and rigid-mechanism checks for the three
# proposals, from their own demonstration actions.
# Every part is rigid on one bone, so a frame is exact as rest vertices x (pose matrix @ bind inverse) of that bone (cross-checked against
# Blender's evaluated armature modifier). Per action and frame: height, lowest point, width (UE y), depth (UE x), max horizontal radial from
# the origin (= turning sweep about the support centre), x / y ranges. Rigid check: parts on bones that are neither the same nor parent /
# child must not intersect (AABB pre-test, then BVH triangle overlap) on every frame of the moving actions and every 2nd frame otherwise;
# joint housings between parent and child are by design. Proposal A additionally: wheel contact (lowest tyre point per wheel and frame),
# support polygon and contact radius. Reports in UE cm (Blender y negated).
# Usage: blender -b Robot_source.blend --python r006_measure.py -- <reports dir> <npz out>
import bpy, sys, os, json, math
import numpy as np
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:]
REP, NPZ = argv[0], argv[1]; os.makedirs(REP, exist_ok=True)
SC = bpy.context.scene
META = json.loads(bpy.data.texts['r006_parts.json'].as_string())
REF = {'playerCapsuleRadiusCm': 32.0, 'playerCapsuleTopCm': 180.0, 'interiorOpeningWidthCm': 180.0, 'boardingDoorWidthCm': 178.0, 'headerCm': 250.0,
       'maintenanceLintelVisualCm': 240.0, 'pipeClampsOverStationsCm': 229.3, 'narrowestAisleCm': 274.0, 'decoPlateMaxCm': 4.0,
       'humanR3': {'radialCm': [27.08, 29.69, 28.27], 'widthCm': 53.64, 'heightCm': 174.0}}
NPZ_FRAMES = {'A_move': [0, 12, 24, 36], 'A_crab': [0, 12, 24, 36], 'A_turn': [0, 8, 20, 32, 48], 'A_wait': [0, 60, 125], 'A_work': [0, 25, 45, 70, 110, 180, 210],
              'B_stow': [0], 'B_move': [0], 'B_climb': [0], 'B_work': [0], 'C_stow': [0], 'C_gait': list(range(0, 31, 3)), 'C_work': [0]}


def ue(p):
    return [round(float(p[0]), 3), round(float(-p[1]), 3), round(float(p[2]), 3)]


def set_action(arm, name):
    act = bpy.data.actions[name]; arm.animation_data_create(); arm.animation_data.action = act
    if hasattr(arm.animation_data, 'action_slot') and act.slots:
        arm.animation_data.action_slot = act.slots[0]
    return int(round(act.frame_range[0])), int(round(act.frame_range[1]))


rep = {'units': 'UE cm (x forward, y right, z up); origin = centre of the support area on the floor', 'references': REF, 'objects': {}}
joints = {'rule': 'parts on the same bone or on parent / child bones meet at a joint housing by design; every other pair must not intersect', 'objects': {}}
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
    oe = {'triangles': int(sum(len(f) - 2 for f in polys)), 'vertices': int(len(co)), 'parts': len(parts), 'bones': len(BN), 'states': {}}
    jo = {'pairsPerFrame': len(pair_list), 'framesChecked': 0, 'overlaps': []}
    wheel_parts = [k for k, p in enumerate(parts) if p['name'].startswith('tyre_')]
    contact = {}
    for state in ('stowed', 'moving', 'waiting', 'working'):
        se = {'actions': {}}
        for an in st[state]:
            if an in se['actions']:
                continue
            f0, f1 = set_action(arm, an)
            step = 1 if state in ('moving', 'working') else 2
            rows = []
            for f in range(f0, f1 + 1):
                SC.frame_set(f); P = posed()
                r = np.hypot(P[:, 0], P[:, 1])
                rows.append([r.max(), np.ptp(P[:, 1]), np.ptp(P[:, 0]), P[:, 2].max(), P[:, 2].min(), P[:, 0].min(), P[:, 0].max(), -P[:, 1].max(), -P[:, 1].min()])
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
            a = np.array(rows)
            se['actions'][an] = {'frames': f1 - f0 + 1, 'maxRadialCm': round(float(a[:, 0].max()), 3), 'maxRadialFrame': int(f0 + a[:, 0].argmax()),
                                 'maxWidthCm': round(float(a[:, 1].max()), 3), 'maxDepthCm': round(float(a[:, 2].max()), 3), 'maxHeightCm': round(float(a[:, 3].max()), 3),
                                 'lowestCm': round(float(a[:, 4].min()), 3), 'xRangeCm': [round(float(a[:, 5].min()), 3), round(float(a[:, 6].max()), 3)],
                                 'yRangeCm': [round(float(a[:, 7].min()), 3), round(float(a[:, 8].max()), 3)]}
        acts = se['actions'].values()
        se.update({k: round(max(x[k] for x in acts), 3) for k in ('maxRadialCm', 'maxWidthCm', 'maxDepthCm', 'maxHeightCm')})
        se['lowestCm'] = round(min(x['lowestCm'] for x in acts), 3)
        oe['states'][state] = se
    if contact:
        oe['wheelContact'] = {k: {'minCm': round(min(v), 3), 'maxCm': round(max(v), 3)} for k, v in contact.items()}
    # cross-check rigid skinning against Blender's evaluated armature modifier
    errs = []
    for an in st['moving'][:1] + st['working'][:1]:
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
# proposal A: support polygon, contact radius, plate ratio
A = META['A']; rc = A['contactRadiusCm']; wr = A['wheelRadiusCm']
rep['objects']['SK_RobotA_Greybox']['drive'] = {
    'supportPolygonCm': A['steerAxesCm'], 'supportSquareSideCm': round(2 * abs(A['steerAxesCm'][0][0]), 3), 'contactRadiusCm': rc, 'wheelRadiusCm': wr,
    'wheelRevolutionS': A['wheelRevolutionS'], 'plateHeightOverWheelRadius': round(REF['decoPlateMaxCm'] / wr, 3),
    'note': 'four steered + driven wheels; in-place turn steers the wheels tangent to the contact circle (no scrubbing); sideways steps steer all four 90 deg'}
json.dump(rep, open(os.path.join(REP, 'envelope.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(joints, open(os.path.join(REP, 'joints.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
np.savez_compressed(NPZ, **npz)
print('R006_MEASURE', json.dumps({k: {s: (v['maxRadialCm'], v['maxWidthCm'], v['maxDepthCm'], v['maxHeightCm'], v['lowestCm']) for s, v in o['states'].items()}
                                  for k, o in rep['objects'].items()}), flush=True)
print('R006_JOINTS', json.dumps({k: (v['pass'], v['framesChecked'], v['overlapPairs'][:20]) for k, v in joints['objects'].items()}), flush=True)
print('R006_CONTACT', json.dumps(rep['objects']['SK_RobotA_Greybox'].get('wheelContact')), 'err', {k: v['rigidVsBlenderMaxErrCm'] for k, v in rep['objects'].items()}, flush=True)
