"""Use re-read FBX corners and the two recorded hinge angles for grey-model views."""
from pathlib import Path
import json, sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
import geometry as g

out=g.out/"review";out.mkdir(exist_ok=True)
new=g.read(g.out/"model/manifest.json")["parts"]
meta={x["id"]:x for x in g.read(g.lab/"SourceData/import-manifest.json")["parts"]}
keys=[*g.rows,"part_00719"]
stock=g.k1_fbx.batch_models(g.fbx,set(keys))
rows=g.read(next((g.out.parent/"K01LiftDeck965/shipping").glob("*/hatch/phase-110.json")))["presentationMetrics"]["checks382"]
poses={r["stowFrame"]:r["tracked"] for r in rows if "stowFrame" in r}
def readmesh(k,original):
    n="batch_003_"+k
    raw=g.k1_fbx.batch_models(g.out/"model"/new[n]["fbx"],{n})[n] if n in new and not original else stock[k]
    indices=g.k1_fbx.triangles(raw)
    return raw["V"]*[100,-100,100], raw["corners"][indices], raw["N"][indices]*[1,-1,1]

def rotate(points,angle):
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
    return points@np.array([[1,0,0],[0,c,s],[0,-s,c]])

def mesh_at(k,i,original=False):
    mesh=geo[k,original];angle=0
    if k!="part_00719":
        hinge="part_00695" if "ForwardCover" in meta[k]["sourcePath"] else "part_00710"
        angle=-poses[i][hinge]["roll"]
    return rotate(mesh[0],angle)+meta[k]["origin"],mesh[1],rotate(mesh[2],angle)

geo={(k,old):readmesh(k,old) for k in keys for old in (False,True)}
# Compare only contacts introduced by the new forming, including the stationary seat.
def tree(k,i,old):
    pts,faces,_=mesh_at(k,i,old)
    return BVHTree.FromPolygons(pts.tolist(),faces.tolist(),all_triangles=True)
stats={}
for old in (True,False):
    frame=tree("part_00719",120,old)
    contacts=[]
    for i in range(83,121):
        a=tree("part_00695",i,old);b=tree("part_00710",i,old)
        contacts.append([i,len(a.overlap(b)),len(a.overlap(frame)),len(b.overlap(frame))])
        if b.overlap(frame) and not old:
            v,f,_=mesh_at("part_00719",i)
            print("fixed tri",i,[(j,v[f[j]].round(1).tolist()) for j in set(j for _,j in b.overlap(frame))],flush=True)
    stats["before" if old else "after"]=contacts
(g.out/"cover-sweep.json").write_text(json.dumps(stats))
def tree_leaf(keys,angle,old):
    xyz=[];indices=[];offset=0
    for k in keys:
        v,f,_=geo[k,old]
        xyz.extend(rotate(v,angle)+meta[k]["origin"])
        indices.extend(f+offset);offset+=len(v)
    owners=np.repeat(keys,[len(geo[k,old][1]) for k in keys])
    return BVHTree.FromPolygons(xyz,indices,all_triangles=True),owners
leaves=[[k for k in g.rows if group in meta[k]["sourcePath"]] for group in ("ForwardCover","AftCover")]
fine={}
for old in (True,False):
    fixed=tree("part_00719",120,old)
    hits=[]
    for n in range(201):
        extension=n*.0005
        t=np.clip([(extension-0.)/.065,(extension-.035)/.065],0.,1.)
        (a,ka),(b,kb)=[tree_leaf(ks,34*(1-v*v*(3-2*v)),old) for ks,v in zip(leaves,t)]
        pairs={(ka[i],kb[j]) for i,j in a.overlap(b)}
        pairs.update((ks[i],"part_00719") for leaf,ks in ((a,ka),(b,kb)) for i,_ in leaf.overlap(fixed))
        hits.append(sorted("/".join(pair) for pair in pairs))
    fine["before" if old else "after"]=hits
(g.out/"full-leaf-sweep.json").write_text(json.dumps(fine))
if "--check" in sys.argv:sys.exit(0)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine="CYCLES";scene.cycles.samples=12;scene.cycles.use_denoising=True
scene.render.resolution_x=800;scene.render.resolution_y=450;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Studio");scene.world.color=(.19,.19,.19)
def orient(obj,at):
    obj.rotation_euler=(Vector(at)-obj.location).to_track_quat("-Z","Y").to_euler()
for pos,energy,size in [((2,-3,-3),390,2.8),((-3,1,-1),280,1.5),((1,2,3),150,2.5)]:
    light=bpy.data.lights.new("Softbox","AREA");light.energy=energy;light.size=size
    ob=bpy.data.objects.new("Softbox",light);scene.collection.objects.link(ob);ob.location=pos;orient(ob,(0,0,0))
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera"));scene.collection.objects.link(cam)
scene.camera=cam;cam.data.type="ORTHO"
mat=bpy.data.materials.new("clay");mat.diffuse_color=(.40,.42,.43,1)
for name,i,eye,target,scale in [("grey-closed",120,(1.7,-4.1,-3.3),(0,0,0),3.8),
                                ("grey-hem",102,(-2.45,-3.4,-1.9),(-1.07,-.63,.02),2.0)]:
    added=[]
    for k in keys:
        v,f,n=mesh_at(k,i)
        v=(v-[0,330,-44])*[.01,-.01,.01]
        mesh=bpy.data.meshes.new(k);mesh.from_pydata(v.tolist(),[],f.tolist());mesh.update()
        mesh.polygons.foreach_set("use_smooth",np.ones(len(f),bool))
        mesh.normals_split_custom_set((n*[1,-1,1]).reshape(-1,3).tolist())
        obj=bpy.data.objects.new(k,mesh);scene.collection.objects.link(obj);obj.data.materials.append(mat);added.append(obj)
    cam.location=eye;orient(cam,target);cam.data.ortho_scale=scale
    scene.render.filepath=str(out/(name+".png"));bpy.ops.render.render(write_still=True)
    for obj in added:bpy.data.objects.remove(obj,do_unlink=True)
