# ART-K01-01 port section r1 (Claude, MAIN409 E409-01 / MAIN410): restore source explicit corner normals at part_02487's front-upper corner.
# Reads the frozen candidate-port-section-p0 FBX of part_02487 as stored (vertex order, polygons, both UV layers, slots kept bit for bit).
# Only faces whose centre lies in the repair zone AND whose three vertex positions are identical to a source triangle are touched; their
# corners are matched to the source corners by position and:
#   mode "fallback" - a corner the p0 build replaced by the face normal (p0 corner = geometric normal, source corner differs) gets its source
#                     normal back, even where the source normal points against the face on the twisted surface (MAIN410: that is the design);
#   mode "all"      - every corner of those identical triangles gets its source normal back (comparison only).
# New or split faces keep their p0 normals (checked on their own surface); no vertex moves; exported with the source FBX convention.
# Usage: blender -b --factory-startup --python k3_fix.py -- <游戏 root> <source dir> <p0 package dir> <fix json> <out dir>
import bpy, sys, os, json, math
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]; G, SRC, P0, FIXP, OUT = argv[:5]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
FX = json.load(open(FIXP, encoding='utf-8')); pid = FX['part']; MODE = FX.get('mode', 'fallback')
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); MAN = {p['id']: p for p in json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8'))['parts']}
o = np.asarray(MAN[pid]['origin'], float); MIR = np.array([1.0, -1.0, 1.0])
C = k1_fbx.batch_models(os.path.join(P0, 'fbx', pid + '.fbx'), wanted={pid})[pid]
S = k1_fbx.batch_models(os.path.join(SD, 'FBX', 'batch_013.fbx'), wanted={pid})[pid]
def key(p): return tuple(np.round(p, 7))                                                 # metres, file frame
SRCT = {}
for sf, (s, n) in enumerate(zip(S['starts'], S['sizes'])):
    vs = [key(S['V'][S['corners'][s + k]]) for k in range(n)]; SRCT[tuple(sorted(vs))] = (sf, {vs[k]: S['N'][s + k] for k in range(n)})
lo, hi = np.asarray(FX['zoneMinUeCm'], float), np.asarray(FX['zoneMaxUeCm'], float)
V = C['V']; N = C['N'].copy(); changed = []; identical = 0; inzone = 0
for f, (s, n) in enumerate(zip(C['starts'], C['sizes'])):
    P = V[C['corners'][s:s + n]]; cu = P.mean(0) * 100 * MIR + o
    if not (np.all(cu >= lo) and np.all(cu <= hi)): continue
    inzone += 1; vs = [key(p) for p in P]; hit = SRCT.get(tuple(sorted(vs)))
    if hit is None: continue                                                             # split / new face: keeps its p0 normals
    identical += 1; sf, sn = hit; fn = np.cross(P[1] - P[0], P[2] - P[0]); fn /= np.linalg.norm(fn)
    for k in range(n):
        src = sn[vs[k]] / np.linalg.norm(sn[vs[k]]); cur = N[s + k] / np.linalg.norm(N[s + k])
        turn = math.degrees(math.acos(max(-1.0, min(1.0, float(cur @ src)))))
        if turn <= 1.0: continue
        was_face = math.degrees(math.acos(max(-1.0, min(1.0, float(cur @ fn))))) < 0.01
        if MODE == 'all' or was_face:
            N[s + k] = src; changed.append({'candidateFace': f, 'corner': k, 'sourceFace': int(sf), 'turnDeg': round(turn, 3), 'p0WasFaceNormal': was_face,
                                            'sourceDotFace': round(float(src @ fn), 4), 'pointUeCm': [round(float(x), 3) for x in P[k] * 100 * MIR + o]})
print('K3_FIX mode', MODE, 'zone faces', inzone, 'identical to source', identical, 'corners restored', len(changed),
      'faces', len({c['candidateFace'] for c in changed}), flush=True)
# ---------------------------------------------------------------- rebuild the mesh exactly as stored and export with the source convention
SC = bpy.context.scene
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
me = bpy.data.meshes.new(pid); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
me.loops.add(len(C['corners'])); me.loops.foreach_set('vertex_index', C['corners'].astype(np.int32))
me.polygons.add(len(C['starts'])); me.polygons.foreach_set('loop_start', C['starts'].astype(np.int32)); me.update(calc_edges=True)
for nm in ('UVMap', 'SourceProjection'): L = me.uv_layers.new(name=nm); L.data.foreach_set('uv', C['UV'][nm].astype(np.float32).ravel())
for s_ in C['slots']:
    m = bpy.data.materials.get(s_) or bpy.data.materials.new(s_); assert m.name == s_, m.name; me.materials.append(m)
me.polygons.foreach_set('material_index', C['mat'].astype(np.int32))
a = me.attributes.new('custom_normal', 'FLOAT_VECTOR', 'CORNER'); a.data.foreach_set('vector', (N / np.linalg.norm(N, axis=1, keepdims=True)).astype(np.float32).ravel())
me.uv_layers.active = me.uv_layers['UVMap']
ob = bpy.data.objects.new(pid, me); SC.collection.objects.link(ob)
os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
for x in bpy.data.objects: x.select_set(x == ob)
bpy.context.view_layer.objects.active = ob; bpy.context.view_layer.update()
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'fbx', pid + '.fbx'), use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1.0,
                         apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=False, mesh_smooth_type='OFF',
                         use_tspace=True, use_triangles=True, use_mesh_edges=False, use_custom_props=False, add_leaf_bones=False, path_mode='STRIP', embed_textures=False,
                         colors_type='NONE', bake_anim=False, use_subsurf=False)
json.dump({'part': pid, 'mode': MODE, 'zoneMinUeCm': FX['zoneMinUeCm'], 'zoneMaxUeCm': FX['zoneMaxUeCm'], 'zoneFaces': inzone, 'identicalToSource': identical,
           'cornersRestored': changed, 'facesChanged': sorted({c['candidateFace'] for c in changed}),
           'rule': 'face indices = zero-based polygon order of the FBX; restored corners take the source explicit normal of the identical source triangle; '
                   'positions, polygons, UVs, slots untouched'}, open(os.path.join(OUT, 'data', 'fix-scope.json'), 'w', encoding='utf-8'), indent=1)
print('K3_FIX_OK', os.path.join(OUT, 'fbx', pid + '.fbx'), flush=True)
