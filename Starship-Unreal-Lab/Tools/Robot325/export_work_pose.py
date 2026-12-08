"""Bake the approved work trajectory from the linked action, without saving the blend."""
import hashlib
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

package = Path(bpy.data.filepath).resolve().parents[1]
assert hashlib.sha256((package / "SHA256SUMS.txt").read_bytes()).hexdigest() == "ded6469d5b0917d89b1d694e54ceae05c1e5f67cbe2374d6a3123d50f3c56e12"
rig = bpy.data.objects["Armature"]
action = bpy.data.actions["A_bench_normal"]
rig.animation_data.action = action
rig.animation_data.action_slot = action.slots[0]

def axes(name):
    bone = rig.pose.bones[name]
    basis = bone.bone.matrix_local.to_quaternion()
    rot = basis @ bone.rotation_quaternion @ basis.inverted()
    return basis @ bone.location, rot

def angle(name):
    _, q = axes(name)
    assert abs(q.x) + abs(q.z) < 1e-5
    return math.degrees(2 * math.atan2(q.y, q.w))

def sample(frame, channels):
    bpy.context.scene.frame_set(frame)
    smooth = lambda t: t*t*(3-2*t)
    if channels == "Arm":
        return (smooth((frame-165)/75), *(angle(b) for b in ("arm_upper", "arm_fore", "arm_tool")), axes("drawer_2")[0].x)
    return (smooth((frame-60)/45), axes("mast_1")[0].z, axes("mast_2")[0].z, angle("sensor_tilt"))

def reduce(rows):
    # Keep authored breakpoints until every sampled channel agrees to .003 deg/cm.
    if len(rows) <= 2:
        return rows
    a,b = rows[0],rows[-1]
    def error(row):
        t = (row[0]-a[0])/(b[0]-a[0])
        return max(abs(v-(lo+t*(hi-lo))) for v,lo,hi in zip(row[1:],a[1:],b[1:]))
    i = max(range(1,len(rows)-1),key=lambda j:error(rows[j]))
    return rows[:1]+rows[-1:] if error(rows[i]) <= .003 else reduce(rows[:i+1])[:-1]+reduce(rows[i:])

lines = ["// Derived by Tools/Robot325/export_work_pose.py from the frozen MAIN328 action."]
for group, start, end in (("Arm",165,240),("Mast",60,105)):
    rows = reduce([sample(f,group) for f in range(start,end+1)])
    lines.append(f"constexpr double {group}Keys[][{len(rows[0])}] = {{")
    lines.extend("    {"+", ".join(f"{v:.8f}" for v in row)+"}," for row in rows)
    lines.append("};")
bpy.context.scene.frame_set(240)
mesh = bpy.data.objects["SK_RobotA_LOD0"]
evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
tip_group = mesh.vertex_groups["arm_tool"].index
ids = [v.index for v in mesh.data.vertices if any(g.group==tip_group and g.weight>.99 for g in v.groups)]
target = Vector((50.2,-21.2,124))
i = min(ids,key=lambda i:(evaluated.matrix_world @ evaluated.data.vertices[i].co-target).length)
for label, vec in (("TipRest", mesh.matrix_world @ mesh.data.vertices[i].co),("TipExtended", evaluated.matrix_world @ evaluated.data.vertices[i].co)):
    lines.append(f"const FVector {label}({vec.x:.7f}, {-vec.y:.7f}, {vec.z:.7f});")
assert abs(vec.x-50.) < .01
Path(sys.argv[-1]).write_text("\n".join(lines)+"\n", encoding="utf-8")
