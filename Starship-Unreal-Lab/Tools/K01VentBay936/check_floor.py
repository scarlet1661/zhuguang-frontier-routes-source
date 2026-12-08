import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent))
from scan import *
from mathutils.bvhtree import BVHTree
idx=np.arange(len(p));roi=((p.max(1)>[-132,-258,280])&(p.min(1)<[-38,-177,365])).all(1);tri=p[roi]
tree=BVHTree.FromPolygons(tri.reshape(-1,3).tolist(),np.arange(tri.size//3).reshape(-1,3).tolist(),all_triangles=True)
for x in (-115,-92,-70,-50):
 for y in (-240,-220,-197):
    z=400;hits=[]
    while z>275:
        pt,n,i,d=tree.ray_cast((x,y,z),(0,0,-1),z-274)
        if not pt:break
        hits.append((round(pt.z,1),list(hrow['slotAssets'])[hull.slots[idx[roi][i]]]))
        z=pt.z-.015
    print(x,y,hits)

