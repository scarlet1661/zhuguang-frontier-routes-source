# ART-WORLD-14 candidate-cavern-station-p0 (Claude, MAIN613): editable Blender copy of the candidate rock, built from data/mesh.npz (shared
# vertices, both slots by name, UV0, corner normals as custom normals, per-face integer attribute "zone_id"). Site metres, Blender (x, -y, z).
# For editing and inspection only: the delivered FBX is written by g1_build.py.
# Usage: run_bl.ps1 -Script g1_blend.py -ScriptArgs "<work dir>|<out .blend>"
import bpy, sys, os, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; WORK, OUTB = A[:2]; Z = np.load(os.path.join(WORK, 'data', 'mesh.npz'), allow_pickle=True); V, T, SL, ZN, NR, UV = Z['v'], Z['tri'][:, [0, 2, 1]], Z['slot'], Z['zone'], Z['nrm'][:, [0, 2, 1]], Z['uv'][:, [0, 2, 1]]
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; me = bpy.data.meshes.new('SM_W14_MotherRock'); me.from_pydata([(float(p[0]), -float(p[1]), float(p[2])) for p in V], [], [tuple(int(i) for i in t) for t in T]); me.update(); assert len(me.polygons) == len(T)
for s in ('MI_W13_RockMass', 'MI_W11_CutFace'): me.materials.append(bpy.data.materials.new(s))
me.polygons.foreach_set('material_index', [int(x) for x in SL]); me.polygons.foreach_set('use_smooth', [True] * len(T)); L = me.uv_layers.new(name='UV0'); L.data.foreach_set('uv', np.asarray(UV, np.float32).reshape(-1))
if hasattr(me, 'use_auto_smooth'): me.use_auto_smooth = True
me.normals_split_custom_set([(float(n[0]), -float(n[1]), float(n[2])) for n in NR.reshape(-1, 3)]); me.update(); zones = sorted(set(ZN.tolist())); at = me.attributes.new('zone_id', 'INT', 'FACE'); at.data.foreach_set('value', [zones.index(z) for z in ZN.tolist()])
ob = bpy.data.objects.new('SM_W14_MotherRock', me); SC.collection.objects.link(ob); ob['zone_names'] = json.dumps(zones); ob['note'] = 'MAIN613 candidate-cavern-station-p0; site metres, Blender (x, -y, z); polygon index = FBX triangle ordinal; edit copy only'
os.makedirs(os.path.dirname(OUTB), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=OUTB, compress=True); print('G1_BLEND', len(me.vertices), len(me.polygons), zones)
