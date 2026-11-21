# 砾环右壁 N1-N3 model (Claude): exact boolean DIFFERENCE of the selected design cutters from the Foreground660 mother rock (site metres).
# Original faces keep their UV0, corner normals, smoothing and slot (interpolated where the boolean splits them); new faces come from the
# cutters (material 2 = new, attribute cfc = cutter face id + 1). Output: triangles with all corner / face data.
# Usage: run_bl.ps1 -Script m3_carve_bl.py -ScriptArgs "<m2_in.npz>|<out npz>"
import bpy, bmesh, sys
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; Z = np.load(A[0]); OUT = A[1]
V, T, UV, N, M, SM = Z['V'], Z['T'], Z['UV'], Z['N'], Z['M'], Z['SM']
mats = [bpy.data.materials.new(n) for n in ('m0_RockMass', 'm1_CutFace', 'm2_New')]
# --- rock
me = bpy.data.meshes.new('rock'); me.from_pydata(V.tolist(), [], T.tolist()); me.update()
for m in mats: me.materials.append(m)
me.polygons.foreach_set('material_index', M.astype(np.int32))
uvl = me.uv_layers.new(name='UV0'); uvl.data.foreach_set('uv', UV.reshape(-1).astype(np.float32))
an = me.attributes.new('onrm', 'FLOAT_VECTOR', 'CORNER'); an.data.foreach_set('vector', N.reshape(-1).astype(np.float32))
asm = me.attributes.new('osm', 'INT', 'FACE'); asm.data.foreach_set('value', SM.astype(np.int32))
aot = me.attributes.new('otri', 'INT', 'FACE'); aot.data.foreach_set('value', np.arange(len(T), dtype=np.int32))
acf = me.attributes.new('cfc', 'INT', 'FACE'); acf.data.foreach_set('value', np.zeros(len(T), np.int32))
rock = bpy.data.objects.new('rock', me); bpy.context.scene.collection.objects.link(rock)
# --- cutters, one object each, in a collection
col = bpy.data.collections.new('cutters'); bpy.context.scene.collection.children.link(col)
CV, CF, CL, CC = Z['CV'], Z['CF'], Z['CL'], Z['CC']; faces = np.split(CF, np.cumsum(CL)[:-1]); fid = 0
for ci in sorted(set(CC.tolist())):
    idx = [k for k in range(len(faces)) if CC[k] == ci]; used = sorted(set(np.concatenate([faces[k] for k in idx]).tolist())); remap = {v: i for i, v in enumerate(used)}
    cm = bpy.data.meshes.new('cut%d' % ci); cm.from_pydata(CV[used].tolist(), [], [[remap[v] for v in faces[k]] for k in idx]); cm.update()
    for m in mats: cm.materials.append(m)
    cm.polygons.foreach_set('material_index', np.full(len(idx), 2, np.int32))
    a = cm.attributes.new('cfc', 'INT', 'FACE'); a.data.foreach_set('value', np.array([k + 1 for k in idx], np.int32))
    ob = bpy.data.objects.new('cut%d' % ci, cm); col.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(cm); vol = bm.calc_volume(signed=True); bm.free(); print('CUTTER', ci, len(used), 'verts', len(idx), 'faces, signed volume %.0f' % vol)
mod = rock.modifiers.new('carve', 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.operand_type = 'COLLECTION'; mod.collection = col; mod.solver = 'EXACT'
try: mod.material_mode = 'TRANSFER'
except Exception as e: print('material_mode n/a', e)
dg = bpy.context.evaluated_depsgraph_get(); ev = rock.evaluated_get(dg); res = ev.to_mesh()
bm = bmesh.new(); bm.from_mesh(res); bmesh.ops.triangulate(bm, faces=bm.faces[:])
# remove the boolean's zero-area slivers (UE drops |cross|^2 < 1e-8 cm^4): collapse edges shorter than 0.1 mm, dissolve degenerate faces
deg0 = sum(1 for f in bm.faces if f.calc_area() < 1e-9)
bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:]); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
deg1 = sum(1 for f in bm.faces if f.calc_area() < 1e-9); print('DEGENERATE before %d after %d' % (deg0, deg1))
bm.verts.index_update(); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
uvL = bm.loops.layers.uv['UV0']; nL = bm.loops.layers.float_vector.get('onrm'); smL = bm.faces.layers.int.get('osm'); otL = bm.faces.layers.int.get('otri'); cfL = bm.faces.layers.int.get('cfc')
print('layers', uvL, nL, smL, otL, cfL)
Vo = np.array([tuple(v.co) for v in bm.verts]); Fo = np.array([[v.index for v in f.verts] for f in bm.faces]); Mo = np.array([f.material_index for f in bm.faces])
UVo = np.array([[tuple(l[uvL].uv) for l in f.loops] for f in bm.faces]); No = np.array([[tuple(l[nL]) for l in f.loops] for f in bm.faces])
SMo = np.array([f[smL] for f in bm.faces]); OTo = np.array([f[otL] for f in bm.faces]); CFo = np.array([f[cfL] for f in bm.faces])
print('RESULT', len(Vo), 'verts', len(Fo), 'tris; material counts', np.unique(Mo, return_counts=True), 'cfc>0', int((CFo > 0).sum()), 'volume %.0f' % bm.calc_volume(signed=True))
np.savez(OUT, V=Vo, F=Fo, M=Mo, UV=UVo, N=No, SM=SMo, OT=OTo, CF=CFo); bm.free(); print('CARVE_OK')
