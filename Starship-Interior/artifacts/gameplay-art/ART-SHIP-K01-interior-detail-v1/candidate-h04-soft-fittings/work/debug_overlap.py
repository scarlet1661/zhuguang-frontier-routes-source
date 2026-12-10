import bpy, bmesh, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def tree_of(obj, shrink=0.0):
    bm = bmesh.new(); bm.from_mesh(obj.data); bmesh.ops.triangulate(bm, faces=bm.faces); bm.normal_update()
    verts = [obj.matrix_world @ (v.co - v.normal * shrink) for v in bm.verts]
    polys = [[v.index for v in f.verts] for f in bm.faces]
    cents=[sum((verts[i] for i in p), Vector())/3 for p in polys]
    bm.free(); return BVHTree.FromPolygons(verts, polys, epsilon=0.0), cents
objs={o.name:o for o in bpy.context.scene.objects}
def show(a,b):
    ta,ca=tree_of(objs[a],0.02); tb,cb=tree_of(objs[b])
    pairs=ta.overlap(tb); print(a,'x',b,len(pairs))
    seen=set()
    for i,j in pairs[:400]:
        c=ca[i]; key=(round(c.x,1),round(-c.y,1),round(c.z,1))
        if key not in seen: seen.add(key)
    print(sorted(seen)[:40])
n=[k for k in objs if 'part_01309' in k and k.startswith('H04')][0]
show(n,[k for k in objs if k.startswith('CTX | part_00155')][0])
n7=[k for k in objs if 'part_01307' in k and k.startswith('H04')][0]
for k in objs:
    if k.startswith('H04 | books') and k!=n7: show(n7,k)