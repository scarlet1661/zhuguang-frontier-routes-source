# MAIN716 berth-door frame (Claude): Blender exact boolean in 004 raw cm. 004 (two wall boxes) + frame block are joined, then the passage box
# and the 45 deg reveal funnel are subtracted with self-intersection on, so the result is one closed union with a single set of cut faces.
# Usage: run_bl.ps1 -Script f1_build_bl.py -ScriptArgs "<004_raw.npz>|<solids.json>|<out npz>"
import bpy, bmesh, sys, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; INP, SOL, OUT = A[:3]
z = np.load(INP); V, F = z['V'], z['F']; S = json.load(open(SOL))['raw']; SC = bpy.context.scene
def hull(name, P, hide=True):
    bm = bmesh.new(); vs = [bm.verts.new(tuple(map(float, p))) for p in P]; r = bmesh.ops.convex_hull(bm, input=vs)
    for g in r.get('geom_interior', []) + r.get('geom_unused', []):
        if isinstance(g, bmesh.types.BMVert) and g.is_valid: bm.verts.remove(g)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.hide_viewport = ob.hide_render = hide; return ob
blk = np.array(S['block']); bh = hull('block', blk, False); BV = np.array([tuple(v.co) for v in bh.data.vertices]); BF = [list(p.vertices) for p in bh.data.polygons]
allV = np.vstack([V, BV]); allF = [list(map(int, f)) for f in F] + [[i + len(V) for i in f] for f in BF]
me = bpy.data.meshes.new('work'); me.from_pydata([tuple(map(float, v)) for v in allV], [], allF); me.update(); ob = bpy.data.objects.new('work', me); SC.collection.objects.link(ob)
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
for nm in ('passage', 'funnel'):
    co = hull(nm, np.array(S[nm])); md = ob.modifiers.new(nm, 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.use_self = True; md.object = co
    dg = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = m2
bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:]); bmesh.ops.triangulate(bm, faces=bm.faces)
Vn = np.array([tuple(v.co) for v in bm.verts]); Fn = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
vol = lambda X, T: np.einsum('ij,ij->i', X[T[:, 0]], np.cross(X[T[:, 1]], X[T[:, 2]])).sum()
if np.sign(vol(Vn, Fn)) != np.sign(vol(V, F)): Fn = Fn[:, [0, 2, 1]]
np.savez(OUT, V=Vn, F=Fn); print('BUILD_OK', len(Fn), 'faces')
