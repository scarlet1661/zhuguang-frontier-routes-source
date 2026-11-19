# MAIN667 same-camera CPU pair at the real approach-far camera (Rim621 'approach-far' = MAIN665 Foreground665 siteCameraCm, P -9.106 / Y -177.97 in
# world, fov 52, 1280 x 720). Engineering MineMouth.blend read only (environment instances already placed as belt_*), C00 hidden and rebuilt: before =
# the RockMain mesh at the C00 row (per-corner normals, UV0), after = the carved mesh. Rock material proxy = the installed RockMass page colour
# (T_W13_BeltRock_BC via UV0), roughness 0.9; the blend's raking light and world as they are (the engineering clay-study light); identical before / after.
# Usage: run_bl.ps1 -Blend <MineMouth.blend> -Script b1_frames_bl.py -ScriptArgs "<survey dir>|<carve dir>|<BC png>|<comparison.json>|<out dir>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; SV, CV, BCP, CAMJ, OUT = A[:5]; os.makedirs(OUT, exist_ok=True)
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; sys.path.insert(0, os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
B = lambda v: (float(v[0]), -float(v[1]), float(v[2])); SC = bpy.context.scene
C0 = np.load(os.path.join(SV, 'c00.npz')); W0, T0 = C0['W'], C0['T']; S = json.load(open(os.path.join(SV, 'survey.json'))); row = S['row']; AX = np.stack([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']], 0)
FBXP = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-13-belt-mine-rocks-v1', 'candidate-rocks-p0', 'fbx', 'SM_W04_Mine_RockMain.fbx')
d = K.read(FBXP); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; A_ = lambda n: K.value(n.props[0])
ln = g.one('LayerElementNormal'); NC = A_(ln.one('Normals')).reshape(-1, 3)[A_(ln.one('NormalsIndex'))]; lu = g.one('LayerElementUV'); UC = A_(lu.one('UV')).reshape(-1, 2)[A_(lu.one('UVIndex'))]
NCs = NC[:, [1, 0, 2]] @ AX; NCs /= np.linalg.norm(NCs, axis=1)[:, None]
img = bpy.data.images.load(BCP)
m = bpy.data.materials.new('rockmass_proxy'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.9; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV0'
nt.links.new(uvn.outputs[0], tx.inputs[0]); nt.links.new(tx.outputs[0], bs.inputs['Base Color'])
def soup(name, TS, NS, US):
    n = len(TS); me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in TS for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(n)]); me.update()
    me.normals_split_custom_set([B(v) for t in NS for v in t]); L = me.uv_layers.new(name='UV0'); L.data.foreach_set('uv', np.asarray(US, np.float32).reshape(-1)); me.materials.append(m)
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob
bpy.data.objects['belt_C00'].hide_render = True
OB = soup('C00_before', W0[T0], NCs.reshape(-1, 3, 3), UC.reshape(-1, 3, 2)); CV_ = np.load(os.path.join(CV, 'carved.npz')); OA = soup('C00_after', CV_['TS'], CV_['NS'], CV_['US'])
cam_ = json.load(open(CAMJ, encoding='utf-8-sig'))['cameras']['approach-far']; fw, rt, up = [Vector(B(x)).normalized() for x in cam_['basis']]
cam = bpy.data.objects.new('approach-far', bpy.data.cameras.new('approach-far')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(cam_['fov']); cam.data.clip_start = 1.0; cam.data.clip_end = 60000
Mx = Matrix((rt, up, -fw)).transposed().to_4x4(); Mx.translation = Vector(B(cam_['eye'])); cam.matrix_world = Mx; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 48; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.image_settings.file_format = 'PNG'
lights = [(o.name, [round(v, 4) for v in (o.matrix_world.to_quaternion() @ Vector((0, 0, 1)))]) for o in SC.objects if o.type == 'LIGHT']
for st, show, hide in (('before', OB, OA), ('after', OA, OB)):
    show.hide_render = False; hide.hide_render = True; SC.render.filepath = os.path.join(OUT, 'c00_approach-far_%s_720.png' % st); bpy.ops.render.render(write_still=True); print('FRAME', st, flush=True)
json.dump({'camera': cam_, 'lights(towards light, blender frame)': lights, 'view': SC.view_settings.view_transform, 'exposure': SC.view_settings.exposure, 'samples': 48, 'material': 'BC page via UV0, roughness 0.9 (proxy of MI_W13_RockMass)',
           'blend': 'Starship-Unreal-Lab/Automation/Evidence/Transfer622/clear/MineMouth.blend read only'}, open(os.path.join(OUT, 'render-record.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print('FRAMES_OK', lights)
