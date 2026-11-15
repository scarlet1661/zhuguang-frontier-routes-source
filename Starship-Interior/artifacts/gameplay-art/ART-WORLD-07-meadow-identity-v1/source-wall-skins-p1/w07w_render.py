# ART-WORLD-07 candidate-wall-skins-p0 (Claude, MAIN533): ONE 720p same-camera, same-light CPU pair at the HISTORICAL meadow_95m_default frame
# (K01 native record 2026-10-31; ship = conservative stowed box; not current C03). Copied from w07c_render.py. In BOTH images FreightCore carries the
# MAIN531 candidate (its UV0 read from candidate-current-surfaces-p0/fbx/batch_008.fbx + the MAIN531 textures) - "combined candidate"; only the four
# wall skins differ: before = flat wmat_0004, after = MI_W07_Meadow_WallSkins (same MAIN531 textures) on the new UV0 (build-report.json).
# Usage: run_bl.ps1 -Script w07w_render.py -ScriptArgs "<work>|<scene.npz>|<import-manifest.json>|<keyframes.json>|<native.json>|<m531 package>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; WORK, NPZ, MANP, KFP, NATP, M531 = A
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True; import k6_fbxio as K
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
Z = np.load(NPZ, allow_pickle=True); TR, OWN, PORT = Z['tris'], Z['owner'], Z['port']; MAN = json.load(open(MANP, encoding='utf-8-sig')); MP = {p['id']: p for p in MAN['parts']}; MAT = {m['id']: m for m in MAN['materials']}
KF = json.load(open(KFP, encoding='utf-8')); NAT = json.load(open(NATP, encoding='utf-8-sig')); F = [f for f in KF['frames'] if f['id'] == 'meadow_95m_default'][0]
BR = json.load(open(os.path.join(WORK, 'data', 'build-report.json'), encoding='utf-8')); RUN = BR['run']
B = lambda p: Vector((p[0] / 100.0, -p[1] / 100.0, p[2] / 100.0)); site2world = lambda s: PORT + 100.0 * np.array([s[1], s[0], s[2]])
lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
mats = {}
def flat(mid):
    if mid in mats: return mats[mid]
    m = MAT.get(mid, {'color': {'r': .5, 'g': .5, 'b': .5}, 'roughness': .6, 'metallic': 0}); mm = bpy.data.materials.new(mid); mm.use_nodes = True; b = mm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (lin(m['color']['r']), lin(m['color']['g']), lin(m['color']['b']), 1); b.inputs['Roughness'].default_value = float(m.get('roughness', .6)); b.inputs['Metallic'].default_value = float(m.get('metallic', 0))
    mats[mid] = mm; return mm
def textured(name):
    tm = bpy.data.materials.new(name); tm.use_nodes = True; nt = tm.node_tree; bs = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = bpy.data.images.load(os.path.join(M531, 'textures', 'T_W07_FreightCore_BC.png'), check_existing=True); tb.image.colorspace_settings.name = 'sRGB'
    to = nt.nodes.new('ShaderNodeTexImage'); to.image = bpy.data.images.load(os.path.join(M531, 'textures', 'T_W07_FreightCore_ORM.png'), check_existing=True); to.image.colorspace_settings.name = 'Non-Color'
    for t in (tb, to): nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
    sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sp.inputs['Color']); mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1.0
    nt.links.new(tb.outputs['Color'], mul.inputs['Color1']); ao = nt.nodes.new('ShaderNodeCombineColor'); [nt.links.new(sp.outputs['Red'], ao.inputs[c]) for c in ('Red', 'Green', 'Blue')]; nt.links.new(ao.outputs['Color'], mul.inputs['Color2'])
    nt.links.new(mul.outputs['Color'], bs.inputs['Base Color']); nt.links.new(sp.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], bs.inputs['Metallic']); return tm
def mesh(name, tris, mat, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    if uv is not None:
        L = me.uv_layers.new(name='UVMap'); flat_uv = np.asarray(uv).reshape(-1, 2)
        for i, loop in enumerate(me.loops): L.data[i].uv = (float(flat_uv[loop.vertex_index][0]), float(flat_uv[loop.vertex_index][1]))
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
doc = K.read(os.path.join(M531, 'fbx', 'batch_008.fbx')); objs = [n for n in doc['top'] if n.name == 'Objects'][0]; con = [n for n in doc['top'] if n.name == 'Connections'][0]
nmf = lambda n: K.value(n.props[1]).split(b'\x00')[0].decode(); models = {K.value(m.props[0]): nmf(m) for m in objs.kids if m.name == 'Model'}; geos = {K.value(g.props[0]): g for g in objs.kids if g.name == 'Geometry'}
g = [geos[K.value(c.props[1])] for c in con.kids if K.value(c.props[1]) in geos and K.value(c.props[2]) in models and models[K.value(c.props[2])] == 'wpart_01464'][0]
L0 = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]; FUV = K.value(L0.one('UV').props[0]).reshape(-1, 2)[K.value(L0.one('UVIndex').props[0])]
skip = set(RUN) | {'wpart_01464'}
for oid in sorted(set(OWN.tolist())):
    if oid not in skip: mesh(oid, TR[OWN == oid], flat(MP[oid]['slots'][0] if MP[oid].get('slots') else 'none'))
FC = TR[OWN == 'wpart_01464']; assert len(FUV) == 3 * len(FC); mesh('FreightCore_MAIN531_candidate', FC, textured('MI_W07_Meadow_FreightCore'), FUV)
wm = textured('MI_W07_Meadow_WallSkins'); before, after = [], []
for pid in RUN:
    T = TR[OWN == pid]; uv = np.array(BR['parts'][pid]['uv']); assert len(uv) == 3 * len(T)
    before.append(mesh(pid + '_before', T, flat('wmat_0004'))); after.append(mesh(pid + '_after', T, wm, uv))
SB = NAT['shipStowedBoundsUEcm']; lo, hi = np.array(SB['min']), np.array(SB['max']); yaw = F['yawRadians']; Rz = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
cs = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]); w = site2world(F['shipSiteM']) + cs @ Rz.T
q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; sm = bpy.data.materials.new('ship_box'); sm.use_nodes = True; sm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.03, 0.03, 0.035, 1)
mesh('historical_ship_box', np.array([[w[a], w[b], w[c]] for a, b, c, d in q for (a, b, c) in ((a, b, c), (a, c, d))]), sm)
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.022, 0.03, 1); SC.world = wd
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 4.0; sun.rotation_euler = (math.radians(50), 0, math.radians(35)); SC.collection.objects.link(sun)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(52); cam.data.clip_start = 0.1; cam.data.clip_end = 20000; SC.collection.objects.link(cam); SC.camera = cam
eye, look = site2world(F['cameraSiteM']), site2world(F['lookAtSiteM']); cam.location = B(eye); cam.rotation_euler = (B(look) - B(eye)).to_track_quat('-Z', 'Y').to_euler()
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 2; SC.cycles.samples = 48; SC.cycles.use_denoising = True
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
out = os.path.join(WORK, 'views'); os.makedirs(out, exist_ok=True)
for state in ('before', 'after'):
    for o in before: o.hide_render = state == 'after'
    for o in after: o.hide_render = state == 'before'
    SC.render.filepath = os.path.join(out, 'W07W_meadow95m_%s.png' % state); bpy.ops.render.render(write_still=True); print('W07W_RENDER', state)
json.dump({'frame': 'meadow_95m_default (historical K01 native record)', 'fovH': 52, 'size': [1280, 720], 'threads': 2, 'samples': 48, 'light': 'sun 4.0 (50, 35 deg) + sky 0.02 (same as MAIN531)', 'ship': 'stowed-bounds box', 'combinedCandidate': 'FreightCore MAIN531 candidate in both images; only the four wall skins differ', 'cpuOnly': True},
          open(os.path.join(WORK, 'render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('W07W_RENDER_DONE')
