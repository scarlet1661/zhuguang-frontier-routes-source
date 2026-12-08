"""Measure new opaque silhouettes inside the stock central windshield at the original eye."""
from pathlib import Path
import json
import bpy
import numpy as np
from mathutils import Vector

pilot=bpy.data.objects["K01 normal seated view"]
rows,cols=810,1440
focal=cols/(2*np.tan(pilot.data.angle/2))
inverse=np.asarray(pilot.matrix_world.inverted())
deps=bpy.context.evaluated_depsgraph_get()
def project(vertices):
    camera=np.array(vertices)@inverse[:3,:3].T+inverse[:3,3]
    return np.c_[cols/2-camera[:,0]*focal/camera[:,2],
                 rows/2+camera[:,1]*focal/camera[:,2],-camera[:,2]]
def project_obj(obj,dest):
    ob=obj.evaluated_get(deps);mesh=ob.data
    pts=np.empty(3*len(mesh.vertices),dtype=np.float32);mesh.vertices.foreach_get("co",pts)
    world=np.asarray(ob.matrix_world)
    xy=project(pts.reshape(-1,3)@world[:3,:3].T+world[:3,3])
    if np.max(xy[:,2])<=0:return
    mesh.calc_loop_triangles()
    tris=np.empty(3*len(mesh.loop_triangles),dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices",tris)
    for tri in xy[tris.reshape(-1,3)]:
        if tri[:,2].min()<=0:continue
        a,b,c=tri[:,:2]
        x0,y0=np.maximum(np.floor(tri[:,:2].min(0)),0).astype(int)
        x1,y1=np.minimum(np.ceil(tri[:,:2].max(0)),(cols,rows)).astype(int)
        if x0>=x1 or y0>=y1:continue
        x=np.arange(x0,x1)+.5;y=np.arange(y0,y1)[:,None]+.5
        def cross(p,q):return (q[0]-p[0])*(y-p[1])-(q[1]-p[1])*(x-p[0])
        w,v,u=cross(a,b),cross(b,c),cross(c,a)
        dest[y0:y1,x0:x1]|=((w>=0)&(v>=0)&(u>=0))|((w<=0)&(v<=0)&(u<=0))
region=np.zeros((rows,cols),bool);stock=region.copy();added=region.copy()
project_obj(bpy.data.objects["Transparency | front laminated pane"],region)
for s in ("part_01838","part_01839"):project_obj(bpy.data.objects[s],stock)
open_windshield=region & ~stock
groups={}
for ob in bpy.data.collections["Flight deck | built-in hardware"].objects:
    if ob.type=="MESH":
        name=ob.name.split(".")[0]
        groups.setdefault(name,[]).append(ob)
contributors={}
for name,items in groups.items():
    mask=np.zeros_like(added)
    for ob in items:project_obj(ob,mask)
    added|=mask
    n=int((mask&open_windshield).sum())
    if n:contributors[name]=n
new=added & open_windshield
result={"resolution":[cols,rows],"stockClearCentralPanePixels":int(open_windshield.sum()),
        "coveredByNewHardware":int(new.sum()),"coveredFraction":float(new.sum()/open_windshield.sum()),
        "contributors":contributors,
        "method":"pixel-centre triangle projection, central stock frame and gasket subtracted; transparent layers excluded"}
out=Path(bpy.data.filepath).parent
(out/"windshield-check.json").write_text(json.dumps(result,indent=2))
print(result)
