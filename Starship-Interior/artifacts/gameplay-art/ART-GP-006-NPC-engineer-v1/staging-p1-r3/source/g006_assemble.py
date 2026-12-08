# ART-GP-006-NPC engineer v1 (Claude): assemble the editable source .blend - armature object named "Armature" (so an FBX importer that
# drops a node of that name keeps "root" as the top bone), the three LOD meshes, the subdivision cage (hidden, for edits), the three
# actions, and one opaque one-sided material MI_Engineer reading the texture set through relative paths (//../textures/...).
# The DirectX normal map is flipped to OpenGL inside the Blender material only (preview); the PNG on disk stays DirectX.
# Usage: blender -b Engineer_anim.blend --python g006_assemble.py -- <textures dir (absolute)> <out .blend>
import bpy, sys, os
argv = sys.argv[sys.argv.index("--") + 1:]; TEX, OUTB = argv[0], argv[1]
arm = bpy.data.objects["SK_Engineer"]; arm.name = "Armature"; arm.data.name = "SK_Engineer"
arm.animation_data_create(); arm.animation_data.action = None
for pb in arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
mat = bpy.data.materials["MI_Engineer"]; nt = mat.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
out = nt.nodes.new("ShaderNodeOutputMaterial"); bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(bs.outputs[0], out.inputs[0])
def img(name, cs):
    im = bpy.data.images.load(os.path.join(TEX, name), check_existing=True); im.colorspace_settings.name = cs
    n =nt.nodes.new("ShaderNodeTexImage"); n.image = im; return n
bc, orm, nm = img("T_Engineer_BaseColor.png", 'sRGB'), img("T_Engineer_ORM.png", 'Non-Color'), img("T_Engineer_Normal.png", 'Non-Color')
nt.links.new(bc.outputs["Color"], bs.inputs["Base Color"])
so = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(orm.outputs["Color"], so.inputs[0]); nt.links.new(so.outputs[1], bs.inputs["Roughness"]); nt.links.new(so.outputs[2], bs.inputs["Metallic"])
sn = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(nm.outputs["Color"], sn.inputs[0]); inv = nt.nodes.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
nt.links.new(sn.outputs[1], inv.inputs[1]); cn = nt.nodes.new("ShaderNodeCombineColor"); nt.links.new(sn.outputs[0], cn.inputs[0]); nt.links.new(inv.outputs[0], cn.inputs[1]); nt.links.new(sn.outputs[2], cn.inputs[2])
nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.space = 'TANGENT'; nmap.uv_map = "UVMap"; nt.links.new(cn.outputs[0], nmap.inputs["Color"]); nt.links.new(nmap.outputs[0], bs.inputs["Normal"])
mat.use_backface_culling = True
if hasattr(mat, "surface_render_method"): mat.surface_render_method = 'DITHERED'
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith("SK_Engineer_LOD"): o.data.materials.clear(); o.data.materials.append(mat)
for m in [m for m in bpy.data.materials if m.users == 0]: bpy.data.materials.remove(m)
for im in [i for i in bpy.data.images if i.users == 0]: bpy.data.images.remove(im)
bpy.context.scene.frame_set(0)
os.makedirs(os.path.dirname(OUTB), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUTB, compress=True, relative_remap=False)   # first save at the final place, then make the texture paths relative to it
bpy.context.preferences.filepaths.save_version = 0                                  # no .blend1 backup next to the delivered source
bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
print("G006_ASSEMBLE_OK", [i.filepath for i in bpy.data.images], flush=True)
