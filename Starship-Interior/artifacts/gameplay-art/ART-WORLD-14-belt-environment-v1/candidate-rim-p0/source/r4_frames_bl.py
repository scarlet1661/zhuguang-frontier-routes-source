# ART-WORLD-14 candidate-rim-p0 (Claude, MAIN619): 720p far-approach full frames of the mother rock in uniform grey, before and after.
# Camera: the far-approach pose of the ordinary-client capture (Approach619/rim/samples.json; the 12 sample points project to their pixel
# centres). The rock ALONE: no gantry, no facilities, no environment rocks, no ship. DESIGN LIGHTING, not the game: one sun towards the star
# direction used in the diagnosis, shadows from the rock itself, plus an even ambient term (emission = grey x ambient) so faces turned from
# the star stay readable. The site frame is left-handed (UE); Blender gets (x, -y, z) for points, normals, camera and sun, so the image is not mirrored. One grey material, the stored corner normals of each FBX. Cycles CPU, 4 threads, Standard view transform.
# Usage: run_bl.ps1 -Script r4_frames_bl.py -ScriptArgs "<old fbx>|<new fbx>|<out dir>[|<samples>]"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; OLD, NEW, OUT = A[:3]; NSAMP = int(A[3]) if len(A) > 3 else 48; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from q1_common import *
B = lambda v: (float(v[0]), -float(v[1]), float(v[2]))      # site axes are left-handed (UE): Blender gets (x, -y, z); this also turns the stored winding outward
os.makedirs(OUT, exist_ok=True); GREY, AMBIENT, SUN_STRENGTH = 0.55, 0.16, 3.0
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene
mat = bpy.data.materials.new('grey'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (GREY, GREY, GREY, 1); bs.inputs['Roughness'].default_value = 1.0
bs.inputs['Emission Color'].default_value = (GREY, GREY, GREY, 1); bs.inputs['Emission Strength'].default_value = AMBIENT
def rock_object(path, name):
    R = Rock(path); me = bpy.data.meshes.new(name); me.from_pydata([B(v) for v in R.V], [], [tuple(map(int, t)) for t in R.TRI]); me.update()
    me.normals_split_custom_set([B(n) for t in range(len(R.TRI)) for n in R.CN[t]]); me.materials.append(mat); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob, R
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.0, 0.0, 0.0, 1); SC.world = wd
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = SUN_STRENGTH; sd.angle = math.radians(1.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = Vector(B(SUN)).normalized().to_track_quat('Z', 'Y')
cm = far_camera(); cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(cm['fov']); cam.data.clip_start = 0.5; cam.data.clip_end = 30000; SC.collection.objects.link(cam); SC.camera = cam
fb, ub = Vector(B(cm['fw'])).normalized(), Vector(B(cm['up'])).normalized(); Mx = Matrix((fb.cross(ub).normalized(), ub, -fb)).transposed().to_4x4(); Mx.translation = Vector(B(cm['eye'])); assert (fb.cross(ub) - Vector(B(cm['rt']))).length < 1e-6; cam.matrix_world = Mx
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = NSAMP; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 2
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.resolution_percentage = 100; SC.view_settings.view_transform = 'Standard'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
files = {}
for tag, path in (('before', OLD), ('after', NEW)):
    ob, R = rock_object(path, 'rock_' + tag); SC.render.filepath = os.path.join(OUT, 'rim_approach-far_%s_720.png' % tag); bpy.ops.render.render(write_still=True); files[tag] = {'fbx': rel(path) if path.startswith(GAME) else os.path.basename(path), 'fbxSha256': sha(path), 'triangles': int(len(R.TRI)), 'frame': os.path.basename(SC.render.filepath)}
    bpy.data.objects.remove(ob, do_unlink=True)
# check of the pose: the 12 engineering sample points through Blender's own camera projection
from bpy_extras.object_utils import world_to_camera_view
worst = 0.0
for k, s in SAMPLES['triangles'].items():
    co = world_to_camera_view(SC, cam, Vector(B(s['xyz']))); px = np.array([co.x * 1280, (1 - co.y) * 720]); worst = max(worst, float(np.abs(px - np.array([float(x) for x in k.split(',')]) - 0.5).max()))
json.dump({'camera': {'eyeSiteM': cm['eye'].tolist(), 'forward': cm['fw'].tolist(), 'up': cm['up'].tolist(), 'fovHorizontalDeg': cm['fov'], 'source': rel(SAMP), 'samplePointsWorstOffsetPx': round(worst, 2)},
           'size': [1280, 720], 'samples': NSAMP, 'denoise': True, 'threads': 4, 'cpuOnly': True, 'viewTransform': 'Standard, exposure 0',
           'light': 'design lighting: one sun towards site %s, strength %s, shadows from the rock itself; ambient emission %s x grey; world black' % (SUN.round(4).tolist(), SUN_STRENGTH, AMBIENT), 'material': 'one grey (%s), roughness 1, stored corner normals of each FBX' % GREY,
           'scene': 'the mother rock alone: no gantry, facilities, environment rocks or ship', 'capture': {'path': rel(CAPTURE), 'sha256': sha(CAPTURE), 'note': 'cited only; not copied into the package'}, 'frames': files}, open(os.path.join(OUT, 'render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('R4_FRAMES done', files, 'pose worst px', round(worst, 2))
