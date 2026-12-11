"""Locate ceiling fasteners against the actual room-facing surfaces, in centimetres."""
import bpy,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import defaultdict

objects={o.name.rsplit(' | ',1)[-1]:o for o in bpy.data.objects if o.name.startswith('H20 | Downlight |')}
def world(o):
    return [o.matrix_world@v.co for v in o.data.vertices]
def bvh(o):
    o.data.calc_loop_triangles()
    return BVHTree.FromPolygons(world(o),[list(t.vertices) for t in o.data.loop_triangles],all_triangles=True)
def components(o):
    adj=defaultdict(list)
    for e in o.data.edges:
        a,b=e.vertices;adj[a].append(b);adj[b].append(a)
    left=set(range(len(o.data.vertices)))
    while left:
        stack=[left.pop()];group=[]
        while stack:
            i=stack.pop();group.append(i)
            for j in adj[i]:
                if j in left:left.remove(j);stack.append(j)
        yield group
def support(tree,x,y):
    hit=tree.ray_cast(Vector((x,y,247)),Vector((0,0,1)),20)[0]
    return round(hit.z,3) if hit is not None else None
if __name__=='__main__':
    fix=objects['flange fixings']
    coords=world(fix)
    trees={k:bvh(o) for k,o in objects.items() if o!=fix}
    rows=[]
    for g in components(fix):
        pts=[coords[i] for i in g]
        mid=sum(pts,Vector())/len(pts)
        rows.append(dict(n=len(g),x=round(mid.x,3),y=round(mid.y,3),bottom=round(min(p.z for p in pts),3),
                         support={k:support(t,mid.x,mid.y) for k,t in trees.items()}))
    print('Fasteners',rows)
    print('Turned sections', {k:sorted(set((round(((v.x-100)**2+(v.y-140)**2)**.5,2),round(v.z,2)) for v in world(objects[k]))) for k in ('trim ring','lens','can','glare baffle')})
    (Path(bpy.data.filepath).parent/'fixture-contacts.json').write_text(json.dumps(rows,indent=1))
