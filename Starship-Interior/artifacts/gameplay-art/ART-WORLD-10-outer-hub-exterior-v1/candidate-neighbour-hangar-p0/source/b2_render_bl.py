# 北辰 neighbour hangar: same-camera, same-light CPU before / after (adapted from MAIN561 x0_render.py). Installed station = W04 grey preview colours;
# after = the same + the hangar greybox at its transform. Light = the WORLD-04 preview sun (sunFromUe, 3.4) + dark sky 0.035, AgX exposure 0, identical in
# both states. Site m -> Blender (x, -y, z) (unmirrored, as x0_render). Cameras in site m: arrival / overview = the game cameras of WayfarerOuter564Audit.inl;
# berth-back = the game berth eye with a new target (looking back towards the hangar).   Usage: run_bl.ps1 -Script b2_render_bl.py -ScriptArgs "<scene dir>|<hangar dir>|<out dir>|<views>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SCN, HG, OUT, VIEWS = A[0], A[1], A[2], A[3].split(','); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); SJ = json.load(open(os.path.join(SCN, 'scene.json'), encoding='utf-8'))
H = np.load(os.path.join(HG, 'hangar_tris_m.npy')); HP = np.load(os.path.join(HG, 'parts.npz')); L = json.load(open(os.path.join(HG, 'layout.json'), encoding='utf-8'))
GREY = {'MI_W04_GreyStructure': (0.42, 0.44, 0.46), 'MI_W04_GreyDark': (0.13, 0.14, 0.16), 'MI_W04_GreyGlass': (0.62, 0.70, 0.74), 'MI_W04_GreyRock': (0.30, 0.27, 0.24), 'MI_W04_GreyPanel': (0.56, 0.57, 0.60),
        'REUSE': (0.42, 0.44, 0.46), 'REF_Pad': (0.20, 0.21, 0.22), 'REF_Ship': (0.75, 0.74, 0.70)}
B = lambda p: (p[0], -p[1], p[2]); mats = {}
def flat(name):
    if name not in mats:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY.get(name, (0.5, 0.5, 0.5)), 1); b.inputs['Roughness'].default_value = 0.6; mats[name] = m
    return mats[name]
def mesh(name, tris_m, mat):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris_m for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris_m))]); me.update()
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
bt, bs, bi = Z['b_tris'] / 100.0, Z['b_slot'], Z['b_inst']
for key in sorted(set(zip(bi.tolist(), bs.tolist()))):
    sel = (bi == key[0]) & (bs == key[1]); mesh('B_%s_%s' % key, bt[sel], flat(key[1]))
# hangar per slot (rebuild UE triangles from the parts: author frame cm relative to the pivot -> UE m)
P = np.array([[0.0, 1, 0], [1, 0, 0], [0, 0, 1]]); pv = np.array(L['pivotSiteM']); slots = L['slots']; after = []
for si, sname in enumerate(slots):
    T = []
    for n in sorted({k.split('__')[0] for k in HP.files}):
        V, F, S = HP[n + '__V'], HP[n + '__F'], HP[n + '__S']; sel = S == si
        if sel.any(): T.append((V[F[sel]] @ P.T) / 100.0 + pv)
    if T: after.append(mesh('H_' + sname, np.concatenate(T), flat(sname)))
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); sf = SJ['sunFromUe']
so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = Vector((sf[0], -sf[1], sf[2])).normalized().to_track_quat('Z', 'Y')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 3000; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
CAMS = {'arrival': {'eye': (-260.0, -26.0, 24.0), 'target': (30.0, 52.0, 17.0), 'fov': 62, 'source': 'game camera: WayfarerOuter564Audit.inl Views[arrival] (also the WORLD-04 contract reference view); installed 720p capture Outer564/terminal/shipping/720/arrival-after.png'},
        'berth-back': {'eye': (-32.0, 18.0, 4.5), 'target': (-125.0, 62.0, 4.0), 'fov': 62, 'source': 'game berth eye of WayfarerOuter564Audit.inl Views[berth] (-32, 18, 4.5) m; target changed to look back west towards the hangar (new direction, no game capture)'},
        'overview': {'eye': (-250.0, -310.0, 210.0), 'target': (8.0, 70.0, 26.0), 'fov': 50, 'source': 'game camera: WayfarerOuter564Audit.inl Views[overview]; installed 720p capture Outer564/terminal/shipping/720/overview-after.png'}}
for vid in VIEWS:
    cv = CAMS[vid]; cam.data.angle = math.radians(cv['fov']); e, t = Vector(B(cv['eye'])), Vector(B(cv['target'])); cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
    for state in ('before', 'after'):
        for o in after: o.hide_render = state == 'before'
        SC.render.filepath = os.path.join(OUT, 'NH_%s_%s.png' % (vid, state)); bpy.ops.render.render(write_still=True); print('NH_RENDER', vid, state, flush=True)
json.dump({'views': {v: CAMS[v] for v in VIEWS}, 'size': [1280, 720], 'threads': 4, 'samples': 32, 'denoise': True, 'view': 'AgX, exposure 0 (both states)', 'light': 'WORLD-04 preview sun 3.4 from sunFromUe %s + sky 0.035 (same in both)' % sf,
           'station': 'installed outer_hub rows as greybox (W04 FBX, installed window shell, WORLD-02 LOD2 reuse) + pad and K-01-sized boxes', 'cpuOnly': True}, open(os.path.join(OUT, 'render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('NH_RENDER_DONE')
