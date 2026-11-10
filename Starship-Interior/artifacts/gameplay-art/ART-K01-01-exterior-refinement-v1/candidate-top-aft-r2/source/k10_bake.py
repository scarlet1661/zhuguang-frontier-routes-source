# ART-K01-01 top aft R2 (Claude, MAIN422): AO bake for the new UV0 atlas of the selected faces (Blender 5.2, Cycles, CPU only).
# The MAIN416 bake script (source-starboard-hull/k6_bake.py) with this task's names; the method is unchanged. The candidate FBX is read with k1_fbx
# (the same float64 reader as the build, not an import): the triangles on the new slot become the baked object (their new UV0, their base corner
# normals), the rest of Hull_Main and every other ship part (source geometry at the manifest origins: radiator, ribs, shoulders, cowls ...) only
# occlude. One 1K image, AO only; the composer (k10_tex) puts it into ORM.R and never multiplies it into the base colour.
# Usage: blender -b --factory-startup --python k10_bake.py -- <游戏 root> <source dir> <params json> <work dir>
import bpy, sys, os, json, time
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]; G, SRC, PARAMS, OUT = argv[:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
T0 = time.time(); PR = json.load(open(PARAMS, encoding='utf-8')); PID = PR['part']
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8')); PARTS = {p['id']: p for p in MAN['parts']}
SC = bpy.context.scene; bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'; SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
def off(pid): o = PARTS[pid]['origin']; return np.array([o[0], -o[1], o[2]]) / 100.0
def mesh(name, V, T, uv=None, normals=None):
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(T.size); me.loops.foreach_set('vertex_index', T.astype(np.int32).ravel())
    me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, T.size, 3, dtype=np.int32)); me.update(calc_edges=True)
    if uv is not None: L = me.uv_layers.new(name='UVMap'); L.data.foreach_set('uv', uv.astype(np.float32).ravel())
    if normals is not None: me.normals_split_custom_set(normals.astype(np.float32).reshape(-1, 3).tolist())
    o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); return o
CV, CF, base = [], [], 0; byfbx = {}
for p in MAN['parts']:
    if p.get('fbx') and p.get('slots') and p['id'] != PID: byfbx.setdefault(p['fbx'], []).append(p)
for fb, plist in sorted(byfbx.items()):
    models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
    for p in plist:
        mm = models.get(p['id'])
        if mm is None: continue
        CV.append(mm['V'] + off(p['id'])); CF.append(mm['corners'][k1_fbx.triangles(mm)] + base); base += len(mm['V'])
CTX = mesh('CTX', np.concatenate(CV), np.concatenate(CF)); CTX.data.materials.append(bpy.data.materials.new('CTX_occluder'))
cm = k1_fbx.batch_models(os.path.join(OUT, 'fbx', PID + '.fbx'))[PID]; assert cm['slots'] == PR['slots'], cm['slots']
T = cm['starts'][:, None] + np.arange(3)[None, :]; sel = cm['mat'] == PR['slots'].index(PR['newSlot']); W = cm['V'] + off(PID)
OCC = mesh('OCC_' + PID, W, cm['corners'][T[~sel]]); OCC.data.materials.append(bpy.data.materials.new('OCC_rest'))
BAKE = mesh('BAKE_' + PID, W, cm['corners'][T[sel]], uv=cm['UV']['UVMap'][T[sel]].reshape(-1, 2), normals=cm['N'][T[sel]].reshape(-1, 3))
S = PR['atlas']['size']; AO = bpy.data.images.new('K10_AO', S, S, alpha=False, float_buffer=False); AO.colorspace_settings.name = 'Non-Color'
bmat = bpy.data.materials.new('K10_BAKE'); bmat.use_nodes = True; nimg = bmat.node_tree.nodes.new('ShaderNodeTexImage'); nimg.image = AO; bmat.node_tree.nodes.active = nimg
BAKE.data.materials.append(bmat)
SC.world = SC.world or bpy.data.worlds.new('World'); SC.world.light_settings.distance = PR['ao']['distanceM']
SC.cycles.samples = PR['ao']['samples']; SC.render.bake.margin = PR['ao']['marginPx']; SC.render.bake.use_clear = True
for o in bpy.data.objects: o.select_set(o is BAKE)
bpy.context.view_layer.objects.active = BAKE
t = time.time(); bpy.ops.object.bake(type='AO', target='IMAGE_TEXTURES', use_clear=True, margin=PR['ao']['marginPx']); sec = round(time.time() - t, 1)
AO.filepath_raw = os.path.join(OUT, 'data', 'ao_bake.png'); AO.file_format = 'PNG'; AO.save()
json.dump({'image': 'data/ao_bake.png', 'size': S, 'samples': PR['ao']['samples'], 'distanceM': PR['ao']['distanceM'], 'marginPx': PR['ao']['marginPx'], 'bakedTriangles': int(sel.sum()),
           'occluders': {'restOfPart': int((~sel).sum()), 'otherParts': int(sum(len(f) for f in CF)), 'otherPartsFrom': 'SourceData/FBX batches at the manifest origins'},
           'bakeSeconds': sec, 'totalSeconds': round(time.time() - T0, 1), 'device': 'CPU', 'blender': bpy.app.version_string},
          open(os.path.join(OUT, 'data', 'bake-log.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('K10_BAKE_OK', int(sel.sum()), 'triangles', sec, 's', flush=True)
