import bpy, bmesh, sys, json
import numpy as np

A = sys.argv[sys.argv.index('--') + 1:]
INP, SOL, OUT = A[:3]
z = np.load(INP); V, F = z['V'], z['F']
S = json.load(open(SOL))['raw']
SC = bpy.context.scene

def hull(name, P, hide=True):
    bm = bmesh.new()
    vs = [bm.verts.new(tuple(map(float, p))) for p in P]
    r = bmesh.ops.convex_hull(bm, input=vs)
    for g in r.get('geom_interior', []) + r.get('geom_unused', []):
        if isinstance(g, bmesh.types.BMVert) and g.is_valid:
            bm.verts.remove(g)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    SC.collection.objects.link(ob)
    ob.hide_viewport = ob.hide_render = hide
    return ob

# Build starting mesh from source 004 + block + headLiner, self-union via exact boolean
bh = hull('block', np.array(S['block']), False)
hl = hull('headLiner', np.array(S['headLiner']), False)

allV_list = [V]
allF_list = [list(map(int, f)) for f in F]
offset = len(V)
for obj in (bh, hl):
    ov = np.array([tuple(v.co) for v in obj.data.vertices])
    of = [[i + offset for i in p.vertices] for p in obj.data.polygons]
    allV_list.append(ov)
    allF_list.extend(of)
    offset += len(ov)

allV = np.vstack(allV_list)
me = bpy.data.meshes.new('work')
me.from_pydata([tuple(map(float, v)) for v in allV], [], allF_list)
me.update()
ob = bpy.data.objects.new('work', me)
SC.collection.objects.link(ob)
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()

for nm in ('passage', 'jambFunnel', 'headBevel'):
    co = hull(nm, np.array(S[nm]))
    md = ob.modifiers.new(nm, 'BOOLEAN')
    md.operation = 'DIFFERENCE'
    md.solver = 'EXACT'
    md.use_self = True
    md.object = co
    dg = bpy.context.evaluated_depsgraph_get()
    m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = m2

bm = bmesh.new()
bm.from_mesh(ob.data)
bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
bmesh.ops.triangulate(bm, faces=bm.faces)
Vn = np.array([tuple(v.co) for v in bm.verts])
Fn = np.array([[v.index for v in f.verts] for f in bm.faces])
bm.free()

vol = lambda X, T: np.einsum('ij,ij->i', X[T[:, 0]], np.cross(X[T[:, 1]], X[T[:, 2]])).sum()
if np.sign(vol(Vn, Fn)) != np.sign(vol(V, F)):
    Fn = Fn[:, [0, 2, 1]]
np.savez(OUT, V=Vn, F=Fn)
print('BUILD_P1_OK', len(Vn), 'verts', len(Fn), 'faces')