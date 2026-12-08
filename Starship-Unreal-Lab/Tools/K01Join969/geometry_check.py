"""Reread both FBXs, cut the same physical region and check the two skins."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_mesh import data,ev,here,k,row,eye,ray
from K01Belly966.model import bands
root=ev/here.name
def region(tris):
    pieces=[]
    for t in tris[tris[:,:,0].max(1)>=-263.]:
        for p in bands([t],lambda a:a[:,0],[-263.]):
            if p[:,0].mean()>=-263.:
                for i in range(1,len(p)-1):pieces.append(p[[0,i,i+1]])
    return np.stack(pieces)
def tree(t):
    return BVHTree.FromPolygons(t.reshape(-1,3).tolist(),np.arange(t.size//3).reshape(-1,3).tolist(),all_triangles=True)
def inspect(path):
    _,t,s,c=data(path);rail=tree(region(t[c==1315]));frame=tree(region(t[c==1311]))
    surface=tree(t)
    depths=[]
    for y in (226,244,262,280,298):
        for x in (110,140,170,200,230):
            pos,normal,idx,d=surface.ray_cast(eye,ray((x+.5)/1.5-.5,(y+.5)/1.5-.5))
            assert pos is not None
            depths.append((d,int(s[idx])))
    return len(rail.overlap(frame)),depths
path=root/"model"/(k+".fbx")
(old,a),(new,b)=inspect(row["fbx"]),inspect(path)
assert old>0 and new==0,(old,new)
maxDelta=max(abs(v[0]-w[0]) for v,w in zip(a,b))
assert maxDelta<.02 and all(v[1]==w[1] for v,w in zip(a,b))
r=dict(sourceSha256=row["sha256"],meshSha256=hashlib.sha256(path.read_bytes()).hexdigest(),
       forwardOfShipXcm=-263.,beforeTrianglePairs=old,afterTrianglePairs=new,
       inspectionCoverWitnesses=len(a),inspectionCoverDepthDeltaCm=maxDelta)
(root/"joints-check.json").write_text(json.dumps(r,indent=2))
print(r)
