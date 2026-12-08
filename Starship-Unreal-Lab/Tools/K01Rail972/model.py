"""Fair the crossing between the cream rail and the bottom edge of its backing skin."""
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
base=Path(read(ev/"K01Rail971/selected-assets.json")["directory"])
row=read(base/"recipe.json")["rows"][k]
assert hashlib.sha256(Path(row["fbx"]).read_bytes()).hexdigest()==row["sha256"]
raw,t,slots,cc=data(row["fbx"])
rail,wall,frame=1315,1281,1311
xx,yy=skin_table(t[cc==wall])
paint=t[(cc==rail)&(slots==6)]
stations=np.arange(-253.25,-199.,1.)

def section(tri,x):
    tri=tri[(tri[:,:,0].min(1)<x)&(tri[:,:,0].max(1)>x)]
    a=tri.reshape(-1,3)
    b=np.roll(tri,-1,axis=1).reshape(-1,3)
    hit=(a[:,0]-x)*(b[:,0]-x)<0
    return a[hit]+(b[hit]-a[hit])*((x-a[hit,0])/(b[hit,0]-a[hit,0]))[:,None]

def lower_edge(tris,x):
    p=section(tris,x)
    shell=np.interp(x,xx,yy)
    return p[(p[:,1]>shell-2.)&(p[:,2]<0.)&(p[:,2]>-60.),2].min()

paint_edge=np.array([lower_edge(paint,x) for x in stations])
wall_edge=np.array([lower_edge(t[cc==wall],x) for x in stations])
assert np.max(abs(wall_edge+16.))<.05

def form(points):
    x,y,z=points.T
    # Keep the rail's painted side down to the backing's lower edge until
    # its rolled underside can turn behind the hull. Both ramps have zero end slope.
    span=smooth(-252.,-233.,x)*(1.-smooth(-217.,-201.,x))
    skin=np.interp(x,xx,yy)
    rim=np.interp(x,stations,paint_edge)
    height=rim-np.interp(x,stations,wall_edge)+2.2
    draw=.5*(height+np.sqrt(height*height+1.4**2))
    result=points.copy()
    # Let the painted web deepen with its original outward slope. Folding
    # its broad side in as well creates a hollow reflection just above the hem.
    roll=span*(1.-smooth(rim+1.,rim+6.,z))
    result[:,1]-=roll*(.12*(y-skin)+.48)
    result[:,2]-=span*(1.-smooth(rim+1.8,-.15,z))*draw
    return result

bpy.ops.wm.read_factory_settings(use_empty=True)
mesh=io.read_surface(raw,100,np.array(row["pivotCm"]))
faces=np.array(mesh.faces)
labels=islands(faces[:,:,:3])
active=(labels==rail)&(faces[:,:,0].max(1)>-252.)&(faces[:,:,0].min(1)<-201.)&(faces[:,:,2].min(1)<-.15)
p=faces[active,:,:3].reshape(-1,3)
normals=faces[active,:,3:6].reshape(-1,3)
jac=np.stack([(form(p+d)-form(p-d))/.002 for d in np.eye(3)*.001],axis=2)
assert (np.linalg.det(jac)>.25).all()
faces[active,:,3:6]=io.norm(np.linalg.solve(jac.transpose(0,2,1),normals[:,:,None])[:,:,0]).reshape(-1,3,3)
faces[active,:,:3]=form(p).reshape(-1,3,3)
mesh.faces=list(faces)
io.HERE=out/"model"/"fairing"
io.HERE.mkdir(parents=True,exist_ok=True)
io.ASSET=row["asset"].split("/Meshes/")[0]
io.ORIGINS[k]=np.array(row["pivotCm"])
built=io.register(k,mesh,row["slotAssets"],list(raw["UV"]),row["sha256"],{})
raw2,t2,s2,c2=data(io.HERE/built["fbx"])
assert np.array_equal(s2,slots) and np.array_equal(c2==rail,cc==rail)
protected=(cc!=rail)|(t[:,:,0].max(1)<=-252.)|(t[:,:,0].min(1)>=-201.)|(t[:,:,2].min(1)>=-.15)
assert np.array_equal(np.sort(t2[protected],axis=1),np.sort(t[protected],axis=1))
def local_tree(label):
    sel=t2[(c2==label)&(t2[:,:,0].max(1)>-252.)&(t2[:,:,0].min(1)<-201.)]
    return BVHTree.FromPolygons(sel.reshape(-1,3).tolist(),np.arange(sel.size//3).reshape(-1,3).tolist(),all_triangles=True)
assert not local_tree(rail).overlap(local_tree(frame))
(out/"fit.json").write_text(json.dumps(dict(source=row["sha256"],output=built["sha256"],unchangedTriangles=int(protected.sum()),
                                       frameIntersections=0,backingHemZ=-16.,spanCm=[-252.,-201.]),indent=2))
built["fbx"]="fairing/"+built["fbx"]
(out/"model/manifest.json").write_text(json.dumps({"parts":{k:built}},indent=2))

