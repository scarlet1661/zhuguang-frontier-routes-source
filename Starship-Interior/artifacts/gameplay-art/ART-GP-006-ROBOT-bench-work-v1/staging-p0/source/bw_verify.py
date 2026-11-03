# ART-GP-006-ROBOT-bench-work (Claude): opens the frozen author blend from staging-p0 and checks that the MAIN325 reference link resolves
# there, the three actions are present, and the normal sample still stops the probe 0.20 cm from the housing at its contact frame.
# Usage: blender -b <staging-p0/blend/RobotA_bench_work.blend> --python bw_verify.py -- <out json> <contact frame> <takeover movable frame>
import bpy, sys, json
from mathutils.bvhtree import BVHTree
OUT, FC, FM = sys.argv[sys.argv.index('--') + 1:][:3]; FC, FM = int(FC), int(FM)
R = {'file': bpy.data.filepath, 'libraries': [(l.name, l.filepath, bool(getattr(l, 'is_missing', False))) for l in bpy.data.libraries]}
lib = {o.name: o for o in bpy.data.objects if o.library}
R['linkedObjects'] = len(lib); R['refs'] = all(n in lib for n in ('RobotRoot_work', 'Contact_control_module'))
R['actions'] = sorted(a.name for a in bpy.data.actions if a.name.startswith('A_bench_'))
arm = bpy.data.objects['Armature']; SC = bpy.context.scene
house = next(o for n, o in lib.items() if n.startswith('part_01608')); dg = bpy.context.evaluated_depsgraph_get(); bv = BVHTree.FromObject(house, dg)
def gap(action, f):
    a = bpy.data.actions[action]; arm.animation_data.action = a
    if a.slots: arm.animation_data.action_slot = a.slots[0]
    SC.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); ev = bpy.data.objects['SK_RobotA_LOD0'].evaluated_get(dg); me = ev.to_mesh(); M = ev.matrix_world
    d = min(bv.find_nearest(M @ v.co, 50.0)[3] or 1e9 for v in me.vertices if bv.find_nearest(M @ v.co, 50.0)[0] is not None); ev.to_mesh_clear(); return d
R['normalContactGapCm'] = gap('A_bench_normal', FC)
R['takeoverMovableGapCm'] = gap('A_bench_takeover', FM)
R['passed'] = R['refs'] and R['linkedObjects'] >= 59 and R['actions'] == ['A_bench_normal', 'A_bench_takeover', 'A_bench_takeover_hold'] and abs(R['normalContactGapCm'] - 0.2) < 0.005
json.dump(R, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('BW_VERIFY', R['passed'], R['linkedObjects'], R['actions'], R['normalContactGapCm'], flush=True)
