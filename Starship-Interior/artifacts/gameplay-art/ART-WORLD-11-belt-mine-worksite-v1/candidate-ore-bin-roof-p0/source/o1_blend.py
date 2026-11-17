# ART-WORLD-11 candidate-ore-bin-roof-p0 (Claude, MAIN611): editable Blender copy of the candidate ore bin, built from the candidate FBX arrays
# (shared vertices, both material slots by name, UV0, the FBX corner normals as custom normals, a per-face integer attribute "zone_id").
# Piece-local metres, Blender (x, -y, z) = UE (x, y, z) / 100. For editing and inspection only: the delivered FBX is written by o1_build.py.
# Usage: run_bl.ps1 -Script o1_blend.py -ScriptArgs "<work dir with fbx/, data/>|<out .blend>"
import bpy, sys, os, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; W, OUTB = A[:2]; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from o1_common import *
CAND = os.path.join(W, 'fbx', 'SM_W04_Mine_OreBin.fbx'); R = Bin(CAND); CF = jl(os.path.join(W, 'data', 'changed-faces.json')); bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
usedv = np.unique(R.TRI); remap = {int(v): i for i, v in enumerate(usedv)}; P = ue(R.VR[usedv]); me = bpy.data.meshes.new('SM_W04_Mine_OreBin')
me.from_pydata([(float(p[0]) / 100.0, -float(p[1]) / 100.0, float(p[2]) / 100.0) for p in P], [], [tuple(remap[int(v)] for v in t) for t in R.TRI]); me.update(); assert len(me.polygons) == len(R.TRI) and len(me.loops) == 3 * len(R.TRI)
for s in R.slots: me.materials.append(bpy.data.materials.new(s))
me.polygons.foreach_set('material_index', [int(x) for x in R.MAT]); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); L = me.uv_layers.new(name='UV0'); U = R.UT[R.UI].reshape(-1, 2)
for i in range(len(me.loops)): L.data[i].uv = (float(U[i][0]), float(U[i][1]))
if hasattr(me, 'use_auto_smooth'): me.use_auto_smooth = True
Nn = ue(R.NT[R.NI]).reshape(-1, 3); me.normals_split_custom_set([(float(n[0]), -float(n[1]), float(n[2])) for n in Nn]); me.update()
zones = ['protected'] + sorted({t['zone'] for t in CF['newTriangles']}); zid = np.zeros(len(R.TRI), np.int32)
for t in CF['newTriangles']: zid[t['ordinal']] = zones.index(t['zone'])
at = me.attributes.new('zone_id', 'INT', 'FACE'); at.data.foreach_set('value', [int(x) for x in zid])
ob = bpy.data.objects.new('SM_W04_Mine_OreBin', me); SC.collection.objects.link(ob); ob['zone_names'] = json.dumps(zones); ob['candidate_fbx_sha256'] = sha(CAND); ob['source_fbx_sha256'] = sha(SRC); ob['note'] = 'MAIN611 candidate-ore-bin-roof-p0; polygon index = FBX triangle ordinal; edit copy only'
os.makedirs(os.path.dirname(OUTB), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=OUTB, compress=True); print('O1_BLEND', len(me.vertices), len(me.polygons), zones)
