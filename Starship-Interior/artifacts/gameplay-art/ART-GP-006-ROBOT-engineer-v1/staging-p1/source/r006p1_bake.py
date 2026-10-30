# ART-GP-006-ROBOT P1 (Claude): Cycles CPU bakes for the texture set (nothing is saved back to the source .blend).
#   ao.png          ambient occlusion of LOD0 in the atlas, per bone: the mesh is split into one object per bone and the AO shader node runs with
#                   'only local', so parts that move against each other never print their neighbour's shadow; 4 cm reach, 16-bit
#   normal-calibration.npz   a 10 cm plane with a 3 cm dome: Blender's own tangent-space normal bake (OpenGL, from a displaced high mesh) next to
#                   p1_tex.height_to_normal_dx of the same height field, to prove the DirectX green sign of the delivered normal map
# Usage: blender -b Robot_P1_source.blend --python r006p1_bake.py -- <work dir>
import bpy, bmesh, sys, os, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import p1_tex as TX
argv = sys.argv[sys.argv.index('--') + 1:]; W = argv[0]
SC = bpy.context.scene; SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 24
SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SIZE = 2048
src = bpy.data.objects['SK_RobotA_LOD0']; arm = bpy.data.objects['Armature']
arm.animation_data_create(); arm.animation_data.action = None
for pb in arm.pose.bones:
    pb.matrix_basis.identity()
for o in bpy.data.objects:
    o.hide_render = True
img = bpy.data.images.new('AO', SIZE, SIZE, alpha=False, float_buffer=True); img.generated_color = (1, 1, 1, 1)
mat = bpy.data.materials.new('BakeAO'); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
ao.only_local = True; ao.samples = 32; ao.inputs['Distance'].default_value = 4.0
nt.links.new(ao.outputs['AO'], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs['Surface'])
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
me = src.data; vg = {g.index: g.name for g in src.vertex_groups}
vbone = [vg[v.groups[0].group] for v in me.vertices]
objs = []
for bname in sorted(set(vbone)):
    bm = bmesh.new(); bm.from_mesh(me)
    dead = [f for f in bm.faces if vbone[f.verts[0].index] != bname]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    m2 = bpy.data.meshes.new('bake_' + bname); bm.to_mesh(m2); bm.free()
    m2.materials.clear(); m2.materials.append(mat)
    for p in m2.polygons:
        p.material_index = 0
    o = bpy.data.objects.new('bake_' + bname, m2); SC.collection.objects.link(o); objs.append(o)
for o in bpy.data.objects:
    o.select_set(False)
for o in objs:
    o.hide_render = False; o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
SC.render.bake.margin = 8; SC.render.bake.margin_type = 'EXTEND'; SC.render.bake.use_clear = True
bpy.ops.object.bake(type='EMIT')
img.filepath_raw = os.path.join(W, 'ao.png'); img.file_format = 'PNG'
SC.render.image_settings.color_depth = '16'
img.save(filepath=os.path.join(W, 'ao.png'), quality=100)
a = np.array(img.pixels[:], dtype=np.float32).reshape(SIZE, SIZE, 4)[:, :, 0]
np.save(os.path.join(W, 'ao.npy'), a)                                     # Y-up float copy for the texture script
print('R006P1_AO', float(a.min()), float(a.mean()), len(objs), flush=True)
for o in objs:
    o.hide_render = True

# ---------------------------------------------------------------- normal convention calibration
N = 64; L = 10.0
lo = bpy.data.meshes.new('cal_lo'); lo.from_pydata([(-5, -5, 0), (5, -5, 0), (5, 5, 0), (-5, 5, 0)], [], [(0, 1, 2, 3)])
uvl = lo.uv_layers.new(name='UVMap')
for li, (u, v) in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))):
    uvl.data[li].uv = (u, v)
olo = bpy.data.objects.new('cal_lo', lo); SC.collection.objects.link(olo); olo.location = (0, 0, 500.0)
bmh = bmesh.new(); res = 160
for j in range(res + 1):
    for i in range(res + 1):
        x, y = -5 + L * i / res, -5 + L * j / res
        bmh.verts.new((x, y, float(TX.dome(np.array(x), np.array(y), 0.6, -0.4, 3.0, 0.6))))
bmh.verts.ensure_lookup_table()
for j in range(res):
    for i in range(res):
        a0 = j * (res + 1) + i
        bmh.faces.new([bmh.verts[a0], bmh.verts[a0 + 1], bmh.verts[a0 + res + 2], bmh.verts[a0 + res + 1]])
hi = bpy.data.meshes.new('cal_hi'); bmh.to_mesh(hi); bmh.free()
for p in hi.polygons:
    p.use_smooth = True
ohi = bpy.data.objects.new('cal_hi', hi); SC.collection.objects.link(ohi); ohi.location = (0, 0, 500.0)
cimg = bpy.data.images.new('CAL', N, N, alpha=False, float_buffer=True)
cm = bpy.data.materials.new('cal'); cm.use_nodes = True; ct = cm.node_tree; cn = ct.nodes.new('ShaderNodeTexImage'); cn.image = cimg; ct.nodes.active = cn
lo.materials.append(cm); hi.materials.append(cm)
for o in bpy.data.objects:
    o.select_set(False)
olo.hide_render = False; ohi.hide_render = False; ohi.select_set(True); olo.select_set(True); bpy.context.view_layer.objects.active = olo
SC.render.bake.use_selected_to_active = True; SC.render.bake.cage_extrusion = 1.0; SC.render.bake.max_ray_distance = 2.0; SC.render.bake.margin = 0
SC.render.bake.normal_space = 'TANGENT'; SC.render.bake.normal_r = 'POS_X'; SC.render.bake.normal_g = 'POS_Y'; SC.render.bake.normal_b = 'POS_Z'
SC.cycles.samples = 4
bpy.ops.object.bake(type='NORMAL')
bl = np.array(cimg.pixels[:], dtype=np.float32).reshape(N, N, 4)[:, :, :3]          # Y up, OpenGL
X, Y = np.meshgrid(-5 + L * (np.arange(N) + 0.5) / N, -5 + L * (np.arange(N) + 0.5) / N)
Hc = TX.dome(X, Y, 0.6, -0.4, 3.0, 0.6)
dx = TX.height_to_normal_dx(Hc, N / L) * 0.5 + 0.5
np.savez_compressed(os.path.join(W, 'normal-calibration.npz'), blender_opengl=bl, generator_directx=dx.astype(np.float32))
corr_r = float(np.corrcoef(bl[:, :, 0].ravel(), dx[:, :, 0].ravel())[0, 1]); corr_g = float(np.corrcoef(bl[:, :, 1].ravel(), dx[:, :, 1].ravel())[0, 1])
print('R006P1_NORMALCAL', 'R corr', round(corr_r, 4), 'G corr (DirectX vs OpenGL, expect negative)', round(corr_g, 4), flush=True)
