# ART-OPT-02 candidate-p1 (Claude): same-camera CPU stills, before / after, 1920x1080 and 1280x720. Opens the v132 ext5 scene read-only
# (never saved). "after" swaps only the mesh data of object part_01838 for the candidate FBX geometry, read raw with fbx_raw and mapped to
# the scene frame (scene = (UE y, UE x, UE z) / 100, i.e. (-raw y, raw x, raw z)); the mapping is first proven on the original mesh.
# Seat camera: UE (725, 0, 187) cm, pitch 0, hfov 76. Cycles CPU, scene lights, black world (as the v132 interior renders).
# Usage: blender -b scene-after-EXT.blend --python c1_stills.py -- <candidate dir> <batch_010.fbx> <samples> [before,after]
# (the optional last argument picks which states to render; the "before" frames do not depend on the candidate and are not re-rendered
#  when only the candidate changes)
import bpy, sys, os, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; C, B10, SAMPLES = a[0], a[1], int(a[2]); TAGS = a[3].split(',') if len(a) > 3 else ['before', 'after']
sys.path.insert(0, os.path.join(C, 'source')); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
scn = bpy.context.scene; ob = bpy.data.objects['part_01838']; Mi = ob.matrix_world.inverted()
def to_scene(v): return Vector((-v[1], v[0], v[2]))
orig = model_mesh(B10, 'part_01838')
W = sorted(tuple(round(c, 4) for c in (ob.matrix_world @ v.co)) for v in ob.data.vertices); R = sorted(tuple(round(c, 4) for c in to_scene(v)) for v in orig['vertices'])
err = max(max(abs(x - y) for x, y in zip(p, q)) for p, q in zip(W, R)); assert len(W) == len(R) and err < 2e-4, err
print('C1_MAP max err (m)', err)
cand = model_mesh(os.path.join(C, 'fbx', 'batch_010_part_01838.fbx'), 'part_01838')
me = bpy.data.meshes.new('part_01838_candidate'); me.from_pydata([tuple(Mi @ to_scene(v)) for v in cand['vertices']], [], [tuple(p) for p in cand['polygons']]); me.update()
for p in me.polygons: p.use_smooth = False
for L, vals in cand['uvs'].items():
    lay = me.uv_layers.new(name=L)
    for pi, poly in enumerate(me.polygons):
        for k, li in enumerate(poly.loop_indices): lay.data[li].uv = vals[3 * pi + k]
for s in ob.data.materials: me.materials.append(s)
old = ob.data
cd = bpy.data.cameras.new('CAM_seat'); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(76.0); cd.clip_start = .02; cd.clip_end = 3000
cam = bpy.data.objects.new('CAM_seat', cd); scn.collection.objects.link(cam); cam.location = (0.0, 7.25, 1.87); cam.rotation_euler = (math.radians(90), 0, 0); scn.camera = cam
w = scn.world or bpy.data.worlds.new('W'); scn.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (0, 0, 0, 1); bg.inputs[1].default_value = 0
for l in [o for o in bpy.data.objects if o.type == 'LIGHT']: l.hide_render = False
scn.view_settings.exposure = .5; scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = SAMPLES; scn.cycles.use_adaptive_sampling = True
scn.cycles.use_denoising = True; scn.cycles.denoiser = 'OPENIMAGEDENOISE'; scn.cycles.max_bounces = 6
if hasattr(scn.cycles, 'denoising_use_gpu'): scn.cycles.denoising_use_gpu = False
scn.view_settings.view_transform = 'AgX'; scn.view_settings.look = 'AgX - Medium High Contrast'; scn.render.image_settings.file_format = 'PNG'
os.makedirs(os.path.join(C, 'previews'), exist_ok=True)
for res in ((1920, 1080), (1280, 720)):
    scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = res[0], res[1], 100
    for tag, data in (('before', old), ('after', me)):
        if tag not in TAGS: continue
        ob.data = data; scn.render.filepath = os.path.join(C, 'previews', 'seat_%s_%d.png' % (tag, res[1])); bpy.ops.render.render(write_still=True); print('C1_RENDER', tag, res)
ob.data = old
print('C1_STILLS_OK')
