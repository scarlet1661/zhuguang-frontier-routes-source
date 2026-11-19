# MAIN648 person-eye view at the first break (CPU, installed station greybox, WORLD-04 preview sun as the P0 renders). Eye 1.60 m above the deck on the
# apron east of the connector, looking west at its east wall and the terminal door. Writes the clean frame and the projection of the option-A opening.
# Usage: run_bl.ps1 -Script b2_eye_bl.py -ScriptArgs "<scene dir>|<out dir>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SCN, OUT = A[0], A[1]; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); SJ = json.load(open(os.path.join(SCN, 'scene.json'), encoding='utf-8'))
GREY = {'MI_W04_GreyStructure': (0.42, 0.44, 0.46), 'MI_W04_GreyDark': (0.13, 0.14, 0.16), 'MI_W04_GreyGlass': (0.62, 0.70, 0.74), 'MI_W04_GreyRock': (0.30, 0.27, 0.24), 'MI_W04_GreyPanel': (0.56, 0.57, 0.60), 'REUSE': (0.42, 0.44, 0.46), 'REF_Pad': (0.20, 0.21, 0.22), 'REF_Ship': (0.75, 0.74, 0.70)}
B = lambda p: (p[0], -p[1], p[2]); mats = {}
def flat(n):
    if n not in mats:
        m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY.get(n, (0.5, 0.5, 0.5)), 1); b.inputs['Roughness'].default_value = 0.6; mats[n] = m
    return mats[n]
bt, bs, bi = Z['b_tris'] / 100.0, Z['b_slot'], Z['b_inst']
for key in sorted(set(zip(bi.tolist(), bs.tolist()))):
    sel = (bi == key[0]) & (bs == key[1]); tr = bt[sel]; me = bpy.data.meshes.new('m'); me.from_pydata([B(p) for t in tr for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tr))]); me.update(); ob = bpy.data.objects.new('B_%s_%s' % key, me); SC.collection.objects.link(ob); ob.data.materials.append(flat(key[1]))
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); SC.world = wd
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); sf = SJ['sunFromUe']
so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = Vector((sf[0], -sf[1], sf[2])).normalized().to_track_quat('Z', 'Y')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(76); cam.data.clip_start = 0.1; cam.data.clip_end = 2000; SC.collection.objects.link(cam); SC.camera = cam
EYE = (14.0, 70.0, -2.05 + 1.60); TGT = (2.65, 77.0, -0.4); e, t = Vector(B(EYE)), Vector(B(TGT)); cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
SC.render.filepath = os.path.join(OUT, 'eye_break_720.png'); bpy.ops.render.render(write_still=True)
# projection of the option-A opening (x 2.5..2.8 at y 73..75, z -1.65..0.85) and the stair footprint for the annotated copy
from bpy_extras.object_utils import world_to_camera_view
def px(p):
    co = world_to_camera_view(SC, cam, Vector(B(p))); return [round(co.x * 1280, 1), round((1 - co.y) * 720, 1), round(co.z, 2)]
OPEN = [px((2.8, y, z)) for y, z in ((73.0, -1.65), (75.0, -1.65), (75.0, 0.85), (73.0, 0.85))]; STAIR = [px((x, y, -2.05)) for x, y in ((2.8, 73.0), (3.7, 73.0), (3.7, 75.0), (2.8, 75.0))]
json.dump({'eye': EYE, 'target': TGT, 'fovH': 76, 'eyeHeightAboveDeckM': 1.60, 'light': 'WORLD-04 preview sun 3.4 + sky 0.035, AgX 0', 'openingPx': OPEN, 'stairPx': STAIR, 'cpuOnly': True}, open(os.path.join(OUT, 'eye-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('EYE_DONE')
