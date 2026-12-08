# ART-GP-006-NPC engineer v1 r2 (Claude, MAIN214 E214-01): mechanical re-expression of the frozen staging-p1 source in native centimetres.
# Why: r1 wrote metre data with FBX UnitScaleFactor 100 and a root bone pointing up (+90 deg about X); Unreal put the x100 unit conversion and
# the root orientation into the skeletal mesh root (-90 deg X, scale 100) but not into the animation roots (scale 1), so clips played 100x small.
# What changes: scene unit scale 0.01 (1 Blender unit = 1 cm); every bone head / tail, every mesh vertex and every animated location key x100;
# root bone rest = identity (head 0, tail along +Y, roll 0) so the exported root is translation 0 / rotation 0 / scale 1.
# What does not change: bone orientations other than root, hierarchy, names, weights, UVs, materials, rotation keys, timing, object transforms.
# The root is unweighted and identity-posed on every frame, so neither skinning nor any child pose moves (checked by g006_sample / g006_r2compare).
# Usage: blender -b <staging-p1/source/Engineer_source.blend> --python g006_cm.py -- <r2 textures dir (absolute)> <out r2 .blend>
import bpy, sys, os, json
import numpy as np
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index("--") + 1:]; TEX, OUTB = argv[0], argv[1]; K = 100.0
SC = bpy.context.scene
assert abs(SC.unit_settings.scale_length - 1.0) < 1e-9, "source is already converted"
arm = bpy.data.objects["Armature"]; meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in [arm] + meshes:                                     # the conversion relies on identity object transforms (true for r1)
    assert np.allclose(np.array(o.matrix_world), np.eye(4), atol=1e-9), o.name
    if o.parent: assert np.allclose(np.array(o.matrix_parent_inverse), np.eye(4), atol=1e-9), o.name
REST0 = {b.name: np.array(b.matrix_local) for b in arm.data.bones}
SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
# ---------------------------------------------------------------- bones: snapshot first, then assign (connected heads stay consistent)
bpy.context.view_layer.objects.active = arm
for o in bpy.data.objects: o.select_set(o == arm)
bpy.ops.object.mode_set(mode='EDIT'); EB = arm.data.edit_bones
snap = {e.name: (Vector(e.head), Vector(e.tail), e.roll) for e in EB}
for e in EB:
    h, t, r = snap[e.name]
    if e.name == "root": e.head, e.tail, e.roll = Vector((0, 0, 0)), Vector((0, 12.0, 0)), 0.0
    else: e.head, e.tail, e.roll = h * K, t * K, r
bpy.ops.object.mode_set(mode='OBJECT')
for b in arm.data.bones:
    m0, m1 = REST0[b.name], np.array(b.matrix_local)
    if b.name == "root": assert np.allclose(m1, np.eye(4), atol=1e-7), m1
    else: assert np.allclose(m1[:3, :3], m0[:3, :3], atol=2e-6) and np.allclose(m1[:3, 3], m0[:3, 3] * K, atol=2e-4), b.name
# ---------------------------------------------------------------- meshes (object space = armature space, identity objects)
for o in meshes: o.data.transform(Matrix.Scale(K, 4)); o.data.update()
# ---------------------------------------------------------------- actions: only location channels carry length
nloc = 0
for act in bpy.data.actions:
    curves = act.fcurves if hasattr(act, "fcurves") else [c for l in act.layers for st in l.strips for cb in st.channelbags for c in cb.fcurves]
    for fc in curves:
        if fc.data_path.endswith(".location"):
            for kp in fc.keyframe_points: kp.co[1] *= K; kp.handle_left[1] *= K; kp.handle_right[1] *= K
            fc.update(); nloc += 1
for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
arm.animation_data.action = None
# ---------------------------------------------------------------- textures of the r2 package, relative to the saved .blend
for im in bpy.data.images:
    if im.source == 'FILE': im.filepath = os.path.join(TEX, os.path.basename(bpy.path.abspath(im.filepath)))
bpy.context.preferences.filepaths.save_version = 0
os.makedirs(os.path.dirname(OUTB), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUTB, compress=True, relative_remap=False); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
print("G006_CM_OK", {"unitScale": SC.unit_settings.scale_length, "locationCurvesScaled": nloc, "images": [i.filepath for i in bpy.data.images if i.source == 'FILE']}, flush=True)
