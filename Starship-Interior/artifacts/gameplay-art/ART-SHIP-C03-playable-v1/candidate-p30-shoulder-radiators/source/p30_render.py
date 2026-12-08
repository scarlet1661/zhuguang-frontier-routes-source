# ART-SHIP-C03 candidate-p30-shoulder-radiators (Claude, MAIN751): CPU previews (Blender Cycles, not the client).
# pair  - whole-ship before / after at the two MAIN748 capture cameras (captures.json position + rotation; the ship position in that world and the
#         horizontal FOV fitted on the two 720p captures, views.json). Before = installed P18-r1 hull, after = the P30 hull; everything else identical:
#         installed P20 BC / ORM + P7 normal through a Principled stand-in, closed cargo doors (P7), glass, grey floor, the P29 three-area-light rig,
#         AgX, exposure 0, same samples / seed. No landing gear / airstair (unposed mechanisms), no hangar: this is not the client lighting.
# grey  - neutral clay views of the new assembly for review: on the ship (oblique, close), detached side view (outboard long rail hidden over the
#         shown bays so the blade sections show) and detached back view (from the skin side, tray hidden so the blade backs and seats show).
# Usage: run_bl.ps1 -Script p30_render.py -ScriptArgs "<work>|<after fbx>|<views.json>|pair|<tag>|<samples>"  or  "...|grey|<tag>|<samples>|<new_faces.npz>|<part-map.json>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, AFTER, VJ, MODE, TAG, SAMPLES = ARGS[0], ARGS[1], ARGS[2], ARGS[3], ARGS[4], int(ARGS[5])
SHIP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-C03-playable-v1'
P7 = os.path.join(SHIP, 'candidate-p7-exterior-material'); P20 = os.path.join(SHIP, 'candidate-p20-exterior-finish')
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; V = json.load(open(VJ, encoding='utf-8'))
def mat(name, bc, orm, nrm):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'; T = []
    for path, cs in ((bc, 'sRGB'), (orm, 'Non-Color'), (nrm, 'Non-Color')):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs; t.interpolation = 'Linear'; nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); T.append(t)
    nt.links.new(T[0].outputs['Color'], b.inputs['Base Color']); so = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[1].outputs['Color'], so.inputs['Color']); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic'])
    sn = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(T[2].outputs['Color'], sn.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sn.outputs['Green'], inv.inputs[1])
    cn = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sn.outputs['Red'], cn.inputs['Red']); nt.links.new(inv.outputs[0], cn.inputs['Green']); nt.links.new(sn.outputs['Blue'], cn.inputs['Blue'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UVMap'; nt.links.new(cn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal']); return m
def flat(name, rgb, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; return m
EXT = mat('exterior_installed_p20', os.path.join(P20, 'textures', 'T_C03_Exterior_BC.png'), os.path.join(P20, 'textures', 'T_C03_Exterior_ORM.png'), os.path.join(P7, 'textures', 'T_C03_Exterior_N.png'))
GREY = flat('gear', (0.08, 0.085, 0.09), 0.6); GLASS = flat('glass', (0.002, 0.004, 0.006), 0.1); CLAY = flat('clay', (0.55, 0.55, 0.55), 0.7); CLAY2 = flat('clay_hull', (0.42, 0.43, 0.44), 0.8)
def imp(path, tag, m):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); o = [x for x in bpy.data.objects if x not in before and x.type == 'MESH'][0]; o.name = tag
    for s in o.material_slots: s.material = m
    return o
HULL = {'before': imp(os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx'), 'hull_before', EXT), 'after': imp(AFTER, 'hull_after', EXT)}
OTHER = [imp(os.path.join(P7, 'fbx', 'SM_C03_CargoDoor_Fore.fbx'), 'door_fore', EXT), imp(os.path.join(P7, 'fbx', 'SM_C03_CargoDoor_Aft.fbx'), 'door_aft', EXT), imp(os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Glass.fbx'), 'glass', GLASS)]
# the landing gear and the airstair are mechanism parts that need their landed pose; they are left out (same in before and after), the ship hovers at
# its landed height over the floor
hull = HULL['before']; MW = hull.matrix_world.copy(); Sm = Matrix.Diagonal((1, -1, 1, 1)); Wm = MW @ Sm
W = lambda p: Wm @ Vector((float(p[0]), float(p[1]), float(p[2]))); Wd = lambda d: (Wm.to_3x3() @ Vector((float(d[0]), float(d[1]), float(d[2])))).normalized(); um = (W((100, 0, 0)) - W((0, 0, 0))).length / 100.0
G = 40000 * um; gz = W((0, 0, -260)).z
gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-G, -G, gz), (G, -G, gz), (G, G, gz), (-G, G, gz)], [], [[0, 1, 2, 3]]); gm.materials.append(flat('ground', (0.42, 0.43, 0.43), 0.75)); ground = bpy.data.objects.new('ground', gm); SC.collection.objects.link(ground)
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.30, 0.31, 0.32, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.35; SC.world = w
for k, (pos, tgt, e, size) in enumerate((((-300, -600, 2600), (-300, 0, 0), 3.2e4, 18.0), ((2600, -2400, 1800), (-300, 0, 0), 0.7e4, 14.0), ((-2600, 1600, 1600), (-300, 0, 0), 0.5e4, 16.0))):
    L = bpy.data.lights.new('L%d' % k, 'AREA'); L.energy = e * (um * 100) ** 2; L.size = size * um * 100; o = bpy.data.objects.new('L%d' % k, L); o.location = W(pos); o.rotation_euler = (W(tgt) - o.location).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(o)
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.seed = 7
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception: pass
SC.cycles.samples = SAMPLES; SC.cycles.use_denoising = True; SC.render.image_settings.file_format = 'PNG'; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0
SC.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'; SC.cycles.filter_width = 1.5
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.clip_start = 0.02; cam.data.clip_end = 5000; SC.collection.objects.link(cam); SC.camera = cam
def look(eye, fwd, up=(0, 0, 1)):
    f = Wd(fwd); u = Wd(up); r = f.cross(u).normalized(); u2 = r.cross(f).normalized(); M = Matrix((r, u2, -f)).transposed().to_4x4(); M.translation = W(eye); cam.matrix_world = M
out = os.path.join(WORK, TAG); os.makedirs(out, exist_ok=True); REP = {'mode': MODE, 'samples': SAMPLES, 'renders': []}
if MODE == 'pair':
    SC.render.resolution_x, SC.render.resolution_y = 1280, 720; cam.data.type = 'PERSP'; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(V['horizontalFov']); T = np.array(V['shipTranslation'])
    for name, c in V['cameras'].items():
        eye = np.array(c['position']) - T; P_, Y_ = math.radians(c['pitch']), math.radians(c['yaw']); f = (math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)); look(eye, f)
        for state in ('before', 'after'):
            for k, o in HULL.items(): o.hide_render = k != state
            SC.render.filepath = os.path.join(out, 'C03P30_%s_%s_720.png' % (name, state)); bpy.ops.render.render(write_still=True); REP['renders'].append([name, state, os.path.basename(SC.render.filepath)]); print('P30_RENDER', name, state, flush=True)
else:
    NF, PMJ = ARGS[6], ARGS[7]; z = np.load(NF); PM = json.load(open(PMJ, encoding='utf-8')); st = PM['sidesInfo']['port']['stations']
    def assembly(tag, keep):
        Vs, Fs = [], []
        for key in z.files:
            piece = key.split('|')[0]
            if not piece.split('_')[1] == '1' or not keep(piece, z[key]): continue
            q = z[key]; Fs.append(list(range(len(Vs), len(Vs) + len(q)))); Vs += [tuple(W(p)) for p in q]
        me = bpy.data.meshes.new(tag); me.from_pydata(Vs, [], Fs); me.materials.append(CLAY); o = bpy.data.objects.new(tag, me); SC.collection.objects.link(o); return o
    for o in OTHER + [HULL['before']]: o.hide_render = True
    for s in HULL['after'].material_slots: s.material = CLAY2
    ground.hide_render = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.63, 0.64, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
    s0, s2 = st[0], st[2]; N = np.array(s0['normal']); O0 = np.array(s0['outboard']); O1 = np.array(s0['inboard']); E = (O1 - O0) / np.linalg.norm(O1 - O0); mid = (np.array(st[0]['outboard']) + np.array(st[2]['inboard'])) / 2
    full = assembly('assembly_full', lambda p, q: True)
    noout = assembly('assembly_no_outboard_rail', lambda p, q: not p.endswith('rail_out') and not (p.endswith('_o') and 'seat' in p))
    notray = assembly('assembly_no_tray', lambda p, q: not p.endswith('_tray'))
    SC.render.resolution_x, SC.render.resolution_y = 1600, 900
    def shot(name, show, hull_on, kind, eye, fwd, up, ortho=None, lens=None, res=(1600, 900)):
        SC.render.resolution_x, SC.render.resolution_y = res
        for o in (full, noout, notray): o.hide_render = o is not show
        HULL['after'].hide_render = not hull_on
        if ortho: cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho * um
        else: cam.data.type = 'PERSP'; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(lens)
        look(eye, fwd, up); SC.render.filepath = os.path.join(out, 'C03P30_grey_%s.png' % name); bpy.ops.render.render(write_still=True); REP['renders'].append([name, kind, os.path.basename(SC.render.filepath)]); print('P30_RENDER', name, flush=True)
    # 1 on the ship, oblique from aft-outboard-above, close (about 4 m)
    tgt = np.array([-900.0, 0, 0]) * 0 + (np.array(st[1]['outboard']) + np.array(st[1]['inboard'])) / 2 + 4 * N; eye = tgt + np.array([-330.0, 0, 0]) - 180 * E + 150 * N
    shot('on-ship-oblique-aft', None, True, 'on the ship, hull in clay, from aft / outboard / above; whole assembly as built', eye, tgt - eye, N, lens=40)
    eye = tgt + np.array([330.0, 0, 0]) - 180 * E + 150 * N; tgt2 = tgt + np.array([120.0, 0, 0]) * 0
    shot('on-ship-oblique-fore', None, True, 'on the ship, hull in clay, from fore / outboard / above', eye, tgt - eye, N, lens=40)
    # 2 detached side view: orthographic, looking inboard along +E, outboard long rail and outboard seats hidden; two aft bays
    c2 = mid + 3.5 * N; c1 = (np.array(st[0]['outboard']) + np.array(st[1]['inboard'])) / 2 + 3.5 * N + np.array([8.0, 0, 0]); shot('detached-side-aft-bay', noout, False, 'detached, orthographic side view looking inboard; the outboard long rail and the outboard seats are hidden so the blade sections, hems and inboard seats show; aft is on the right', c1 - 300 * E, E, N, ortho=150, res=(1600, 520))
    # 3 detached back view: orthographic from the skin side (looking along +N), tray hidden; two aft bays
    shot('detached-back-two-bays', notray, False, 'detached, orthographic back view from the skin side; the tray is hidden so the blade backs, hems, seats, cross-member and rails show', c2 - 300 * N, N, np.array([1.0, 0, 0]), ortho=250)
    # 4 detached oblique of the aft end, tray kept
    eye = c2 + np.array([-220.0, 0, 0]) - 60 * E + 90 * N; shot('detached-oblique-aft-end', full, False, 'detached, perspective from aft / above: raised aft edges, hems and the tray between the blades', eye, (c2 + np.array([-40.0, 0, 0])) - eye, N, lens=38)
    os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'C03_p30_shoulder_radiators.blend'), compress=True)
json.dump(REP, open(os.path.join(out, 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('P30_RENDER_DONE', flush=True)
