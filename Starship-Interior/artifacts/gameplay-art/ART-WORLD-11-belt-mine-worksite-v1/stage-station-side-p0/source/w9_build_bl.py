# 砾环 whole mother rock reshape (Claude): exact boolean in Blender. Base mesh (site m) with UV0 / corner normals / smoothing / slot carried as
# attributes; ADD polytopes unioned (collection), then CUT polytopes subtracted (collection). New faces: material 2, attribute blk = block face id + 1.
# Usage: run_bl.ps1 -Script w9_build_bl.py -ScriptArgs "<base npz>|<blocks npz>|<out npz>"
import bpy, bmesh, sys
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; B = np.load(A[0]); Z = np.load(A[1]); OUT = A[2]
V, T, UV, N, M, SM = B['V'], B['F'], B['UV'], B['N'], B['M'], B['SM']
mats = [bpy.data.materials.new(n) for n in ('m0_RockMass', 'm1_CutFace', 'm2_New')]
me = bpy.data.meshes.new('rock'); me.from_pydata(V.tolist(), [], T.tolist()); me.update()
for m in mats: me.materials.append(m)
me.polygons.foreach_set('material_index', M.astype(np.int32))
uvl = me.uv_layers.new(name='UV0'); uvl.data.foreach_set('uv', UV.reshape(-1).astype(np.float32))
an = me.attributes.new('onrm', 'FLOAT_VECTOR', 'CORNER'); an.data.foreach_set('vector', N.reshape(-1).astype(np.float32))
me.attributes.new('osm', 'INT', 'FACE').data.foreach_set('value', SM.astype(np.int32))
me.attributes.new('blk', 'INT', 'FACE').data.foreach_set('value', np.zeros(len(T), np.int32))
rock = bpy.data.objects.new('rock', me); bpy.context.scene.collection.objects.link(rock)
CV, CF, CL, CB, KIND = Z['CV'], Z['CF'], Z['CL'], Z['CB'], Z['KIND']; faces = np.split(CF, np.cumsum(CL)[:-1])
cols = {}
for kind in ('add', 'cut'):
    c = bpy.data.collections.new(kind); bpy.context.scene.collection.children.link(c); cols[kind] = c
for bi in sorted(set(CB.tolist())):
    idx = [k for k in range(len(faces)) if CB[k] == bi]; used = sorted(set(np.concatenate([faces[k] for k in idx]).tolist())); rm = {v: i for i, v in enumerate(used)}
    cm = bpy.data.meshes.new('b%d' % bi); cm.from_pydata(CV[used].tolist(), [], [[rm[v] for v in faces[k]] for k in idx]); cm.update()
    for m in mats: cm.materials.append(m)
    cm.polygons.foreach_set('material_index', np.full(len(idx), 2, np.int32))
    cm.attributes.new('blk', 'INT', 'FACE').data.foreach_set('value', np.array([k + 1 for k in idx], np.int32))
    ob = bpy.data.objects.new('b%d' % bi, cm); cols[str(KIND[bi])].objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(cm); print('BLOCK', bi, KIND[bi], len(used), 'verts', len(idx), 'faces vol %.0f' % bm.calc_volume(signed=True)); bm.free()
for bi, a0, a1 in (Z['HULL'] if 'HULL' in Z.files else []):
    bm = bmesh.new(); vs = [bm.verts.new(tuple(p)) for p in CV[a0:a1]]; r = bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.delete(bm, geom=list(set(r['geom_interior']) | set(r['geom_unused'])), context='VERTS'); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    cm = bpy.data.meshes.new('h%d' % bi); bm.to_mesh(cm); bm.free()
    for m in mats: cm.materials.append(m)
    cm.polygons.foreach_set('material_index', np.full(len(cm.polygons), 2, np.int32))
    cm.attributes.new('blk', 'INT', 'FACE').data.foreach_set('value', np.arange(1, len(cm.polygons) + 1, dtype=np.int32) + 1000 * (int(bi) + 1))
    ob = bpy.data.objects.new('h%d' % bi, cm); cols[str(KIND[bi])].objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(cm); print('HULL', bi, len(cm.vertices), 'verts', len(cm.polygons), 'faces vol %.0f' % bm.calc_volume(signed=True)); bm.free()
for kind, op in (('add', 'UNION'), ('cut', 'DIFFERENCE')):
    if not len(cols[kind].objects): continue
    mod = rock.modifiers.new(kind, 'BOOLEAN'); mod.operation = op; mod.operand_type = 'COLLECTION'; mod.collection = cols[kind]; mod.solver = 'EXACT'
    try: mod.material_mode = 'TRANSFER'
    except Exception as e: print('material_mode n/a', e)
dg = bpy.context.evaluated_depsgraph_get(); res = rock.evaluated_get(dg).to_mesh()
bm = bmesh.new(); bm.from_mesh(res); bmesh.ops.triangulate(bm, faces=bm.faces[:])
deg0 = sum(1 for f in bm.faces if f.calc_area() < 1e-9)
bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:]); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
print('DEGENERATE before %d after %d' % (deg0, sum(1 for f in bm.faces if f.calc_area() < 1e-9)))
bm.verts.index_update(); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
uvL = bm.loops.layers.uv['UV0']; nL = bm.loops.layers.float_vector.get('onrm'); smL = bm.faces.layers.int.get('osm'); bkL = bm.faces.layers.int.get('blk')
Vo = np.array([tuple(v.co) for v in bm.verts]); Fo = np.array([[v.index for v in f.verts] for f in bm.faces]); Mo = np.array([f.material_index for f in bm.faces])
UVo = np.array([[tuple(l[uvL].uv) for l in f.loops] for f in bm.faces]); No = np.array([[tuple(l[nL]) for l in f.loops] for f in bm.faces])
SMo = np.array([f[smL] for f in bm.faces]); BKo = np.array([f[bkL] for f in bm.faces])
print('RESULT', len(Vo), 'verts', len(Fo), 'tris; materials', np.unique(Mo, return_counts=True), 'new', int((BKo > 0).sum()), 'volume %.0f' % bm.calc_volume(signed=True))
np.savez(OUT, V=Vo, F=Fo, M=Mo, UV=UVo, N=No, SM=SMo, BK=BKo); bm.free(); print('BUILD_OK')
