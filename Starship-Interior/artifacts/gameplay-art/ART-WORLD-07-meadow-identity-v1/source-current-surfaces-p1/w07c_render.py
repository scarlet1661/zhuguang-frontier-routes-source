# ART-WORLD-07 candidate-current-surfaces-p0 (Claude, MAIN531): ONE 720p same-camera, same-light CPU pair at the HISTORICAL meadow_95m_default
# frame (K01 native record 2026-10-31 - not a current C03 or Shipping frame). Scene = every current world/meadow visual part (w07c_scene.py; flat
# material per part from its import-manifest slot colour / roughness) + the historical ship as its stowed-bounds box (dark grey). Baseline = FreightCore
# in its original flat wmat_0001 colour; candidate = FreightCore with the new UV0 and the BC / ORM pair. UE cm -> Blender m as (x, -y, z) / 100 so the
# image is not mirrored; camera UE horizontal FOV 52. Cycles CPU, 2 threads, AgX, exposure 0; one sun + dark sky identical in both.
# Usage: run_bl.ps1 -Script w07c_render.py -ScriptArgs "<work>|<scene.npz>|<import-manifest.json>|<keyframes.json>|<native.json>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; WORK, NPZ, MANP, KFP, NATP = A[0], A[1], A[2], A[3], A[4]
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
Z = np.load(NPZ, allow_pickle=True); TR, OWN, PORT = Z['tris'], Z['owner'], Z['port']; MAN = json.load(open(MANP, encoding='utf-8-sig')); MP = {p['id']: p for p in MAN['parts']}; MAT = {m['id']: m for m in MAN['materials']}
KF = json.load(open(KFP, encoding='utf-8')); NAT = json.load(open(NATP, encoding='utf-8-sig')); F = [f for f in KF['frames'] if f['id'] == 'meadow_95m_default'][0]
B = lambda p: Vector((p[0] / 100.0, -p[1] / 100.0, p[2] / 100.0)); site2world = lambda s: PORT + 100.0 * np.array([s[1], s[0], s[2]])
lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
mats = {}
def flat(mid):
    if mid in mats: return mats[mid]
    m = MAT.get(mid, {'color': {'r': .5, 'g': .5, 'b': .5}, 'roughness': .6, 'metallic': 0}); mm = bpy.data.materials.new(mid); mm.use_nodes = True; b = mm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (lin(m['color']['r']), lin(m['color']['g']), lin(m['color']['b']), 1); b.inputs['Roughness'].default_value = float(m.get('roughness', .6)); b.inputs['Metallic'].default_value = float(m.get('metallic', 0))
    mats[mid] = mm; return mm
def mesh(name, tris, mat, uv=None):
    me = bpy.data.meshes.new(name); verts = [B(p) for t in tris for p in t]; me.from_pydata(verts, [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    if uv is not None:
        L = me.uv_layers.new(name='UVMap')
        for i, loop in enumerate(me.loops): L.data[i].uv = (float(uv.reshape(-1, 2)[loop.vertex_index][0]), float(uv.reshape(-1, 2)[loop.vertex_index][1]))
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
for oid in sorted(set(OWN.tolist())):
    if oid == 'wpart_01464': continue
    mesh(oid, TR[OWN == oid], flat(MP[oid]['slots'][0] if MP[oid].get('slots') else 'none'))
FC = TR[OWN == 'wpart_01464']; UV = np.load(os.path.join(WORK, 'data', 'uv0_corners.npy')); assert UV.shape[0] == len(FC)
base_fc = mesh('FreightCore_baseline', FC, flat('wmat_0001'))
tm = bpy.data.materials.new('MI_W07_Meadow_FreightCore'); tm.use_nodes = True; nt = tm.node_tree; bs = nt.nodes['Principled BSDF']; uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = bpy.data.images.load(os.path.join(WORK, 'textures', 'T_W07_FreightCore_BC.png')); tb.image.colorspace_settings.name = 'sRGB'
to = nt.nodes.new('ShaderNodeTexImage'); to.image = bpy.data.images.load(os.path.join(WORK, 'textures', 'T_W07_FreightCore_ORM.png')); to.image.colorspace_settings.name = 'Non-Color'
for t in (tb, to): nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sp.inputs['Color']); mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1.0
nt.links.new(tb.outputs['Color'], mul.inputs['Color1']); ao = nt.nodes.new('ShaderNodeCombineColor'); [nt.links.new(sp.outputs['Red'], ao.inputs[c]) for c in ('Red', 'Green', 'Blue')]; nt.links.new(ao.outputs['Color'], mul.inputs['Color2'])
nt.links.new(mul.outputs['Color'], bs.inputs['Base Color']); nt.links.new(sp.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], bs.inputs['Metallic'])
cand_fc = mesh('FreightCore_candidate', FC, tm, UV)
SB = NAT['shipStowedBoundsUEcm']; lo, hi = np.array(SB['min']), np.array(SB['max']); yaw = F['yawRadians']; Rz = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
cs = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]); w = site2world(F['shipSiteM']) + cs @ Rz.T
q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; sm = bpy.data.materials.new('ship_box'); sm.use_nodes = True; sm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.03, 0.03, 0.035, 1)
mesh('historical_ship_box', np.array([[w[a], w[b], w[c]] for a, b, c, d in q for (a, b, c) in ((a, b, c), (a, c, d))]), sm)
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.022, 0.03, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 4.0; sun.rotation_euler = (math.radians(50), 0, math.radians(35)); SC.collection.objects.link(sun)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(52); cam.data.clip_start = 0.1; cam.data.clip_end = 20000; SC.collection.objects.link(cam); SC.camera = cam
eye, look = site2world(F['cameraSiteM']), site2world(F['lookAtSiteM']); cam.location = B(eye); cam.rotation_euler = (B(look) - B(eye)).to_track_quat('-Z', 'Y').to_euler()
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 2; SC.cycles.samples = 48; SC.cycles.use_denoising = True
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'
out = os.path.join(WORK, 'views'); os.makedirs(out, exist_ok=True)
for state in ('baseline', 'candidate'):
    base_fc.hide_render = state == 'candidate'; cand_fc.hide_render = state == 'baseline'
    SC.render.filepath = os.path.join(out, 'W07C_meadow95m_%s.png' % state); bpy.ops.render.render(write_still=True); print('W07C_RENDER', state)
json.dump({'frame': 'meadow_95m_default (historical K01 native record, 2026-10-31)', 'eyeWorldCm': eye.tolist(), 'lookWorldCm': look.tolist(), 'fovH': 52, 'size': [1280, 720], 'threads': 2, 'samples': 48, 'light': 'one sun 4.0 (50 deg, 35 deg) + sky 0.02', 'ship': 'stowed-bounds box at the recorded pose', 'cpuOnly': True}, open(os.path.join(WORK, 'render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('W07C_RENDER_DONE')
