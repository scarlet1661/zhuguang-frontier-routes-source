"""Fair the painted lower edge and its underside into the level hem of the hull."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"K01Join969"))
from inspect_mesh import data,ev,islands,k,read
from build_mesh import io,skin_table,smooth

out=ev/here.name
base=Path(read(ev/"K01Rail972/selected-assets.json")["directory"])
row=read(base/"recipe.json")["rows"][k]
source=Path(row["fbx"])
assert hashlib.sha256(source.read_bytes()).hexdigest()==row["sha256"]
raw,t,slots,cc=data(source)
rail,wall,frame=1315,1281,1311
skin_x,skin_y=skin_table(t[cc==wall])
paint=t[(cc==rail)&(slots==6)]
start,join,finish=-252.,-213.5,-201.
stations=np.arange(start-.97,finish+1.,.25)

def cut(tri,x):
    crosses=tri[(tri[:,:,0].min(1)<x)&(tri[:,:,0].max(1)>x)]
    a=crosses.reshape(-1,3)
    b=np.roll(crosses,-1,axis=1).reshape(-1,3)
    pick=(a[:,0]-x)*(b[:,0]-x)<0
    return a[pick]+(b[pick]-a[pick])*((x-a[pick,0])/(b[pick,0]-a[pick,0]))[:,None]

def hem(tri,x):
    section=cut(tri,x)
    section=section[(section[:,2]<0.)&(section[:,2]>-65.)&(section[:,1]>np.interp(x,skin_x,skin_y)-2.5)]
    z=section[:,2].min()
    return z,section[section[:,2]<z+.04,1].max()

rim,outer=np.array([hem(paint,x) for x in stations]).T
wall_z=np.array([hem(t[cc==wall],x)[0] for x in stations])
assert np.max(abs(wall_z+16.))<.05
# Use the slope of the incoming rail, vanishing smoothly as the two surfaces
# meet. Allow the rolled outer lip to continue slightly below the backing hem.
projection=.24
proud=np.maximum(outer-np.interp(stations,skin_x,skin_y),0.)
depth=wall_z-rim-projection*proud
depth0=np.interp(start,stations,depth)
gradient=(np.interp(start+.7,stations,depth)-np.interp(start-.7,stations,depth))/1.4
power=-gradient*(join-start)/depth0
assert 1.3<power<4.5,power

def fair(points):
    x,y,z=points.T
    rim_here=np.interp(x,stations,rim)
    u=np.clip((x-start)/(join-start),0.,1.)
    proud_here=np.interp(x,stations,proud)
    target=np.interp(x,stations,wall_z)-projection*proud_here-depth0*(1.-u)**power
    support=smooth(start,start+2.5,x)*(1.-smooth(join,finish,x))
    low=1.-smooth(rim_here+1.,-.3,z)
    below=rim_here-z
    rounded_positive=.5*(below+np.sqrt(below*below+.18**2))
    # Taper the dark underside along the same run so a second, shorter
    # step cannot reappear below the newly faired painted edge.
    thin=.93*smooth(start,join,x)
    result=points.copy()
    result[:,2]+=support*low*(target-rim_here+thin*rounded_positive)
    return result

bpy.ops.wm.read_factory_settings(use_empty=True)
mesh=io.read_surface(raw,100,np.array(row["pivotCm"]))
faces=np.array(mesh.faces)
groups=islands(faces[:,:,:3])
active=(groups==rail)&(faces[:,:,0].max(1)>start)&(faces[:,:,0].min(1)<finish)&(faces[:,:,2].min(1)<-.3)
p=faces[active,:,:3].reshape(-1,3)
normal=faces[active,:,3:6].reshape(-1,3)
jac=np.stack([(fair(p+d)-fair(p-d))/.002 for d in np.eye(3)*.001],axis=2)
assert np.min(np.linalg.det(jac))>.05
faces[active,:,:3]=fair(p).reshape(-1,3,3)
faces[active,:,3:6]=io.norm(np.linalg.solve(jac.transpose(0,2,1),normal[:,:,None])[:,:,0]).reshape(-1,3,3)
mesh.faces=list(faces)
io.HERE=out/"model"
io.HERE.mkdir(parents=True,exist_ok=True)
io.ASSET=row["asset"].split("/Meshes/")[0]
io.ORIGINS[k]=np.array(row["pivotCm"])
built=io.register(k,mesh,row["slotAssets"],list(raw["UV"]),row["sha256"],{})
_,t2,s2,c2=data(io.HERE/built["fbx"])
assert np.array_equal(s2,slots) and np.array_equal(c2==rail,cc==rail)
keep=(cc!=rail)|(t[:,:,0].max(1)<=start)|(t[:,:,0].min(1)>=finish)|(t[:,:,2].min(1)>=-.3)
assert np.array_equal(np.sort(t2[keep],axis=1),np.sort(t[keep],axis=1))
def tree(g):
    sel=t2[(c2==g)&(t2[:,:,0].max(1)>start)&(t2[:,:,0].min(1)<finish)]
    return BVHTree.FromPolygons(sel.reshape(-1,3).tolist(),np.arange(sel.size//3).reshape(-1,3).tolist(),all_triangles=True)
assert not tree(rail).overlap(tree(frame))
(out/"fit.json").write_text(json.dumps(dict(source=row["sha256"],output=built["sha256"],
    fairLengthCm=join-start,incomingPower=power,protectedTriangles=int(keep.sum()),railFrameIntersections=0),indent=2))
(io.HERE/"manifest.json").write_text(json.dumps({"parts":{k:built}},indent=2))

