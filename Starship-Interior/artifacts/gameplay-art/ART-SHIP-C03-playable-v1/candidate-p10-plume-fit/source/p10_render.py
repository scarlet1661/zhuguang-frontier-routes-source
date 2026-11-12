# ART-SHIP-C03 candidate-p10-plume-fit (Claude, MAIN473): two 720p CPU inspection frames (rear / chase and rear-oblique), full output on both sides.
# The plume is built exactly as data/plume-fit.json says, with the existing GP008 flipbook (cell 5, as ART-FLIGHT-03) and the GP008 cone rings:
# additive RGB x A x Tint (0.72, 0.86, 1.00) x Intensity 3.5. Ship = P7 Hull geometry + frozen parts with flat slot stand-ins, gear hidden (flight),
# gear doors as drawn (closed). The P7 exterior light rig, AgX, exposure 0. NOT engine pictures.
# Usage: run_bl.ps1 -Script p10_render.py -ScriptArgs "<work>|<source dir>|preview|final"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR, MODE = ARGS[0], ARGS[1], ARGS[2]; SHIP = os.path.dirname(SRCDIR.rstrip('\\/')); ART = os.path.dirname(SHIP)
FIT = json.load(open(os.path.join(WORK, 'plume-fit.json'), encoding='utf-8')); GP8 = os.path.join(ART, 'ART-GP-008-combat-feedback-v1', 'staging-p1'); EF = json.load(open(os.path.join(GP8, 'effects.json'), encoding='utf-8'))['effects']['thrust']
CTX = {'candidate-p7-exterior-material': ['SM_C03_Hull'], 'staging-p0': ['SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower', 'SM_C03_CargoDoor_Aft', 'SM_C03_CargoDoor_Fore', 'SM_C03_Glass'],
       'candidate-p1-mechanisms': ['SM_C03_Gear_MainLeft_DoorA', 'SM_C03_Gear_MainLeft_DoorB', 'SM_C03_Gear_MainRight_DoorA', 'SM_C03_Gear_MainRight_DoorB'], 'candidate-p1-mechanisms-r1': ['SM_C03_Gear_Nose_DoorA', 'SM_C03_Gear_Nose_DoorB']}
SLOTS = {'mat_0028': ((0.278, 0.341, 0.369), 0.66, 0.0), 'mat_0004': ((0.612, 0.651, 0.624), 0.72, 0.0), 'mat_0000': ((0.094, 0.141, 0.157), 0.58, 0.0), 'mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0), 'M_Glass_TwoSided': ((0.03, 0.05, 0.065), 0.06, 0.0)}
TINT = (0.72, 0.86, 1.0); CELL = 5; O = 1.0
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4; STAND = {}
for n, (rgb, rough, metal) in SLOTS.items():
    m = bpy.data.materials.new('stand_' + n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[lin(c) for c in rgb], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; STAND[n] = m
for pkg, names in CTX.items():
    for nm in names:
        before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=os.path.join(SHIP, pkg, 'fbx', nm + '.fbx')); o = [x for x in bpy.data.objects if x not in before and x.type == 'MESH'][0]; o.name = nm
        for s in o.material_slots: s.material = STAND[s.material.name.split('.')[0]]
MW = bpy.data.objects['SM_C03_Hull'].matrix_world.copy(); W = lambda p: MW @ Vector((float(p[0]), -float(p[1]), float(p[2]))); um = (W((100, 0, 0)) - W((0, 0, 0))).length
IMG = bpy.data.images.load(os.path.join(GP8, EF['files']['standard'])); IMG.alpha_mode = 'STRAIGHT'
def plume_mat(intensity):
    m = bpy.data.materials.new('gp008_additive'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nt.nodes.new('ShaderNodeOutputMaterial'); add = nt.nodes.new('ShaderNodeAddShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = IMG; tx.extension = 'CLIP'; mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1.0; mul.inputs['Color2'].default_value = (*TINT, 1.0)
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = intensity
    L(tx.outputs['Color'], mul.inputs['Color1']); L(mul.outputs['Color'], em.inputs['Color']); L(tx.outputs['Alpha'], st.inputs[0]); L(st.outputs[0], em.inputs['Strength']); L(tr.outputs[0], add.inputs[0]); L(em.outputs[0], add.inputs[1]); L(add.outputs[0], out.inputs['Surface']); return m
MAT = plume_mat(3.5 * O)
def cell_uv(u, v): cx, ry = CELL % 4, CELL // 4; return ((cx + u) / 4.0, 1.0 - (ry + 1.0 - v) / 4.0)
def mesh(name, V, F, UV):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(W(p)) for p in V], [], F); me.update(); uv = me.uv_layers.new(name='UVMap')
    for i, lp in enumerate(me.loops): uv.data[i].uv = UV[lp.vertex_index]
    me.materials.append(MAT); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob
SZ = [s for s in FIT['sizes'] if s['o'] == O][0]; AFT = np.array([-1.0, 0, 0]); PLUMES = []
def build(eye):
    for o in PLUMES: bpy.data.objects.remove(o)
    PLUMES.clear()
    for side, d in FIT['sides'].items():
        org = np.array(d['origin']); look = np.asarray(eye, float) - org; look /= np.linalg.norm(look); wdir = np.cross(look, AFT); wdir /= np.linalg.norm(wdir)
        Lc, Wc, pu = SZ['cardLengthCm'], SZ['cardWidthCm'], EF['pivotNormalized'][0]
        V = [org + AFT * ((u - pu) * Lc) + wdir * ((w - 0.5) * Wc) for u, w in ((0, 0), (1, 0), (1, 1), (0, 1))]; PLUMES.append(mesh('card_' + side, V, [(0, 1, 2, 3)], [cell_uv(u, 1 - w) for u, w in ((0, 0), (1, 0), (1, 1), (0, 1))]))
        rx, rr, sg = EF['optionalMesh']['ringsXCm'], EF['optionalMesh']['ringsRadiusCm'], EF['optionalMesh']['segments']; V, UV, F = [], [], []
        for xx, r in zip(rx, rr):
            for j in range(sg + 1): ph = 2 * math.pi * j / sg; V.append(org + AFT * (xx * SZ['coneScale'][0]) + np.array([0, math.cos(ph), math.sin(ph)]) * (r * SZ['coneScale'][1])); UV.append(cell_uv(0.09 + xx / 300.0, 0.47 + 0.06 * j / sg))
        F = [(i * (sg + 1) + j, i * (sg + 1) + j + 1, (i + 1) * (sg + 1) + j + 1, (i + 1) * (sg + 1) + j) for i in range(len(rx) - 1) for j in range(sg)]; PLUMES.append(mesh('cone_' + side, V, F, UV))
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.42, 0.44, 0.46, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.45; SC.world = w
for k, (pos, e, size) in enumerate((((600, -900, 2400), 3.0e4, 15.0), ((-1800, 1400, 1500), 1.0e4, 20.0), ((2200, 600, 900), 0.8e4, 12.0))):
    Lg = bpy.data.lights.new('L%d' % k, 'AREA'); Lg.energy = e * (um / 100) ** 2 * 1e4; Lg.size = size * um; ob = bpy.data.objects.new('L%d' % k, Lg); ob.location = W(pos); ob.rotation_euler = (W((-300, 0, 0)) - ob.location).to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(ob)
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'
try: bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception: pass
final = MODE == 'final'; SC.cycles.samples = 64 if final else 8; SC.cycles.use_denoising = True; SC.cycles.transparent_max_bounces = 16
SC.render.resolution_x, SC.render.resolution_y = (1280, 720) if final else (320, 180); SC.render.image_settings.file_format = 'PNG'; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(40); cam.data.clip_start = 0.05; cam.data.clip_end = 800; SC.collection.objects.link(cam); SC.camera = cam
VIEWS = {'rear': ((-4000.0, 0.0, 450.0), (-1650.0, 0.0, 90.0)), 'rear-oblique': ((-3400.0, -2200.0, 560.0), (-1500.0, -80.0, 90.0))}
out = os.path.join(WORK, 'views' if final else 'preview'); os.makedirs(out, exist_ok=True)
for vn, (eye, tgt) in VIEWS.items():
    build(eye); cam.location = W(eye); cam.rotation_euler = (W(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    SC.render.filepath = os.path.join(out, 'C03P10_%s_full-output_CPU.png' % vn); bpy.ops.render.render(write_still=True); print('P10_RENDER', vn)
json.dump({'views': VIEWS, 'output': O, 'cell': CELL, 'tint': TINT, 'intensity': 3.5 * O, 'sizes': SZ}, open(os.path.join(WORK, 'render-%s.json' % MODE), 'w'), indent=1)
