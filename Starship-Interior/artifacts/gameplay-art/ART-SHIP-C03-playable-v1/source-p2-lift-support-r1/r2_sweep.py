# ART-SHIP-C03 backup item of MAIN456 (Claude): can the EXISTING robot work action be reused at the two cooling cabinets, unchanged?
# Opens the frozen ART-GP-006-ROBOT-bench-work blend READ-ONLY (never saved), plays the frozen A_bench_normal clip from 'settled' to 'stowed'
# (mast up, arm out to the contact, hold with the sensor scan, arm in, mast down: the motion the installed WayfarerBenchKeys.inl was derived
# from), and puts the evaluated LOD0 mesh of every frame at a stand in front of each C-03 cabinet. No new action, no change to the robot.
# Measured per frame: triangle overlaps with the ship pieces around the stand, and the smallest distance of any robot vertex to them.
# Blender 5.2, background, CPU, no render. Usage: run_bl.ps1 -Script r2_sweep.py -ScriptArgs "<work dir>|<ART-SHIP-C03-playable-v1 dir>|<bench-work staging-p0 dir>"
import bpy, sys, os, json, math, hashlib
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SHIP, BW = ARGS[:3]; jl = lambda p: json.load(open(p, encoding='utf-8')); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
BLEND = os.path.join(BW, 'blend', 'RobotA_bench_work.blend'); BSHA = sha(BLEND); BJ = jl(os.path.join(BW, 'data', 'bench-work.json')); EV = BJ['clips']['normal']['events']
bpy.ops.wm.open_mainfile(filepath=BLEND, load_ui=False); SC = bpy.context.scene; ARM = bpy.data.objects['Armature']; LOD0 = bpy.data.objects['SK_RobotA_LOD0']; ACT = bpy.data.actions['A_bench_normal']; ARM.animation_data.action = ACT
if ACT.slots: ARM.animation_data.action_slot = ACT.slots[0]
for o in bpy.data.objects:
    if o.library: o.hide_viewport = True
L0 = jl(os.path.join(SHIP, 'staging-p0', 'data', 'layout.json')); M2 = jl(os.path.join(SHIP, 'candidate-p1-mechanisms-r1', 'data', 'm2.json')); MK = jl(os.path.join(SHIP, 'staging-p0', 'data', 'markers.json'))['markers']; DECK = -30.0; REACH = 50.2
PCS = [p for p in L0['pieces'] if p['file'] in ('SM_C03_Cooling_A', 'SM_C03_Cooling_B')] + [p for p in M2['interiorPieces']]
def verts(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices); co = np.empty(n * 3, np.float64); me.vertices.foreach_get('co', co); co = co.reshape(n, 3); M = np.array(e.matrix_world)
    me.calc_loop_triangles(); tri = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', tri); e.to_mesh_clear(); w = co @ M[:3, :3].T + M[:3, 3]; return np.stack([w[:, 0], -w[:, 1], w[:, 2]], 1), tri.reshape(-1, 3)      # author (+Y left) -> robot-local UE (+Y right)
F0, F1 = int(EV['settled']) if 'settled' in EV else 48, int(EV['stowed']) if 'stowed' in EV else 411; FR = list(range(F0, F1 + 1)); FRAMES = {}; root_move = 0.0
for f in FR:
    SC.frame_set(f); root_move = max(root_move, (ARM.matrix_world.translation - Vector((0, 0, 0))).length, abs(ARM.matrix_world.to_euler().z)); FRAMES[f] = verts(LOD0)
TRI = FRAMES[FR[0]][1]; allv = np.stack([FRAMES[f][0] for f in FR]); fx = allv[..., 0].max(1); fbest = FR[int(fx.argmax())]; tip_i = int(allv[FR.index(fbest)][:, 0].argmax()); tip = allv[FR.index(fbest)][tip_i]
bone = lambda vi: max(((g.weight, LOD0.vertex_groups[g.group].name) for g in LOD0.data.vertices[vi].groups), default=(0, '?'))[1]; BON = [bone(i) for i in range(allv.shape[1])]; tool = np.array([b == 'arm_tool' for b in BON])
local = {'frames': [F0, F1], 'frameCount': len(FR), 'events': EV, 'rootStaysAtOriginMaxCmOrRad': round(float(root_move), 9), 'vertices': int(allv.shape[1]), 'triangles': int(len(TRI)),
         'tipAtFullReach': {'frame': fbest, 'vertex': tip_i, 'bone': BON[tip_i], 'localUECm': [round(float(c), 4) for c in tip]}, 'sweptBoundsLocalUECm': {'min': [round(float(c), 2) for c in allv.reshape(-1, 3).min(0)], 'max': [round(float(c), 2) for c in allv.reshape(-1, 3).max(0)]},
         'forwardMostByPartCm': {b: round(float(allv[:, [i for i, bb in enumerate(BON) if bb == b], 0].max()), 2) for b in sorted(set(BON))}, 'forwardMostExceptToolCm': round(float(allv[:, ~tool, 0].max()), 3)}
SITES = {}
for sid, mk in (('cooling_a', 'repair_cooling_a'), ('cooling_b', 'repair_cooling_b')):
    m = MK[mk]['position']; cab = next(p for p in L0['pieces'] if p['name'] == sid + '_cabinet'); pan = next(p for p in L0['pieces'] if p['name'] == sid + '_service_panel'); py = min(v[1] for v in pan['V']); pb = ([min(v[i] for v in pan['V']) for i in range(3)], [max(v[i] for v in pan['V']) for i in range(3)])
    stand = [float(m[0]), round(py - REACH, 3), DECK]; to_ship = lambda P, s=stand: np.stack([s[0] - P[:, 1], s[1] + P[:, 0], s[2] + P[:, 2]], 1)      # yaw 90: robot forward = ship +Y (toward the cabinet), robot right = ship -X
    near = [p for p in PCS if max(v[0] for v in p['V']) > stand[0] - 130 and min(v[0] for v in p['V']) < stand[0] + 130 and max(v[1] for v in p['V']) > stand[1] - 130 and min(v[1] for v in p['V']) < stand[1] + 130 and min(v[2] for v in p['V']) < 230]
    OV, OF, OWN = [], [], []
    for p in near:
        b = len(OV); OV += [tuple(v) for v in p['V']]
        for fc in p['F']:
            for i in range(1, len(fc) - 1): OF.append((b + fc[0], b + fc[i], b + fc[i + 1])); OWN.append(p['name'])
    obs = BVHTree.FromPolygons(OV, OF, epsilon=0.0); res = {'overlapTrianglePairs': 0, 'overlapFrames': [], 'minCm': 1e9}; per_part = {}
    for k, f in enumerate(FR):
        S = to_ship(allv[k]); rb = BVHTree.FromPolygons([tuple(v) for v in S], [tuple(int(i) for i in t) for t in TRI], epsilon=0.0); ov = rb.overlap(obs)
        if ov: res['overlapTrianglePairs'] += len(ov); res['overlapFrames'].append(f); res.setdefault('overlapWith', sorted({OWN[b_] for _, b_ in ov}))
        if f % 3 == 0 or f in (fbest, F0, F1):                                    # vertex distances on every third frame and at the ends and the contact
            for i in range(0, len(S)):
                hit = obs.find_nearest(Vector(S[i]), 12.0)
                if hit[0] is None: continue
                d = hit[3]; own = OWN[hit[2]]; key = BON[i] if not tool[i] else 'arm_tool'
                if d < per_part.get((key, own), (1e9,))[0]: per_part[(key, own)] = (d, f, [round(float(c), 2) for c in S[i]])
    tipS = to_ship(tip[None])[0]; contact = [round(float(tipS[0]), 3), round(py, 3), round(float(tipS[2]), 3)]
    rows = sorted(({'robotPart': k[0], 'shipPiece': k[1], 'minCm': round(v[0], 3), 'frame': v[1], 'atShipUECm': v[2]} for k, v in per_part.items()), key=lambda r: r['minCm'])
    SB = to_ship(allv.reshape(-1, 3)); res['minCm'] = rows[0]['minCm'] if rows else None
    SITES[sid] = {'marker': mk, 'markerPositionUECm': m, 'stand': {'positionUECm': stand, 'yawDeg': 90.0, 'forwardUE': [0, 1, 0], 'movedFromMarkerCm': [round(stand[0] - m[0], 3), round(stand[1] - m[1], 3)], 'allowedMoveCm': 40},
                 'contact': {'pointUECm': contact, 'outwardNormalUE': [0, -1, 0], 'surface': sid + '_service_panel (front face at Y %.1f)' % py, 'panelBoundsUECm': {'min': pb[0], 'max': pb[1]}, 'tipAtFullReachUECm': [round(float(c), 3) for c in tipS], 'tipToSurfaceCm': round(float(py - tipS[1]), 3),
                             'insidePanel': bool(pb[0][0] + 5 <= contact[0] <= pb[1][0] - 5 and pb[0][2] + 5 <= contact[2] <= pb[1][2] - 5), 'heightAboveDeckCm': round(float(tipS[2] - DECK), 3)},
                 'sweep': {'piecesTested': sorted({p['name'] for p in near}), 'overlapTrianglePairs': res['overlapTrianglePairs'], 'overlapFrames': res['overlapFrames'][:8], 'overlapWith': res.get('overlapWith', []), 'closest': rows[:10], 'sweptBoundsShipUECm': {'min': [round(float(c), 2) for c in SB.min(0)], 'max': [round(float(c), 2) for c in SB.max(0)]}}}
json.dump({'source': {'blend': 'ART-GP-006-ROBOT-bench-work-v1/staging-p0/blend/RobotA_bench_work.blend', 'sha256': BSHA, 'action': 'A_bench_normal', 'openedReadOnly': True, 'saved': False}, 'robotLocal': local, 'requiredSurfaceAheadCm': REACH, 'sites': SITES},
          open(os.path.join(WORK, 'robot-sweep.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('R2_SWEEP frames', len(FR), 'tip', local['tipAtFullReach'], 'fwd except tool', local['forwardMostExceptToolCm'], 'bounds', local['sweptBoundsLocalUECm'], 'root', root_move)
for sid, s in SITES.items(): print('  ', sid, s['stand'], s['contact']['pointUECm'], s['contact']['tipToSurfaceCm'], s['contact']['insidePanel'], '| overlaps', s['sweep']['overlapTrianglePairs'], s['sweep']['overlapWith'], '| closest', [(r['robotPart'], r['shipPiece'], r['minCm'], r['frame']) for r in s['sweep']['closest'][:5]])
