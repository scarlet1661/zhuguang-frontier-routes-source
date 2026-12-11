import bpy,sys,math
from pathlib import Path
from collections import Counter
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from fixture1064_probe import world,bvh
ob=bpy.data.objects['H08C | Upper liner | stoneware'];m=ob.data
pts=world(ob);cx,cy=[(max(p[i] for p in pts)+min(p[i] for p in pts))/2 for i in range(2)]
def prof(p):return round(math.hypot(p.x-cx,p.y-cy),2),round(p.z-164.33,2)
print('faces',Counter(len(f.vertices) for f in m.polygons))
tree=bvh(ob)
for r in (0,2.5,4.45,4.6,5.6,8.4,9.1):
    hit,n,idx,dist=tree.ray_cast(Vector((cx+r,cy,180)),Vector((0,0,-1)),30)
    if not hit:continue
    t=m.loop_triangles[idx];poly=m.polygons[t.polygon_index];print(r,prof(hit),poly.index,len(poly.vertices),[prof(pts[i]) for i in list(poly.vertices)[:5]])
print('components')
from fixture1064_probe import components
for g in components(ob):
    print(len(g),min(prof(pts[i])[1] for i in g),max(prof(pts[i])[1] for i in g))
