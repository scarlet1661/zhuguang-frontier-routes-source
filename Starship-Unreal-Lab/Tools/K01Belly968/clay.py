"""Inspect the mounted sill in context from below and across the shoulder."""
import bpy,numpy as np,sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from locate import orig,g,out,inventory,read,mesh

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.samples=12
scene.cycles.use_denoising=True;scene.render.resolution_percentage=100
scene.render.resolution_x=640;scene.render.resolution_y=390
scene.world=bpy.data.worlds.new("Fill");scene.world.color=(.25,)*3
def aim(obj,point):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()
target=np.array([-145.,366.,-7.])
def coords(p):return (p-target)*[.01,-.01,.01]
src=inventory()
for k,albedo in [("part_02488",.50),("part_02484",.48),("SM_K01_ForwardShell829",.46),("part_01114",.37),("part_01125",.22)]:
    if k=="part_02488":
        n=k;file=out/"model"/(k+".fbx");pv=orig[k]["origin"]
    elif k=="part_01125":
        n="batch_005_"+k;file=out/"model"/(n+".fbx");pv=orig[k]["origin"]
    elif k=="part_01114":
        n=k;file=g.lab/"SourceData/FBX"/orig[k]["fbx"];pv=orig[k]["origin"]
    else:
        r=src[k][1];n=k;file=r["fbx"];pv=r.get("pivotCm",r.get("pivot",orig.get(k,{}).get("origin",[0,0,0])))
    raw=g.k1_fbx.batch_models(file,{n})[n];tri,slots=mesh(raw,pv);inds=g.k1_fbx.triangles(raw)
    use=np.all(tri.min(1)<[160,515,175],axis=1)&np.all(tri.max(1)>[-440,220,-140],axis=1)
    if k in ("part_02484","SM_K01_ForwardShell829"):
        use &= tri.max(1)[:,2]>-12.
    pts=coords(tri[use].reshape(-1,3))
    m=bpy.data.meshes.new(n);m.from_pydata(pts.tolist(),[],np.arange(len(pts)).reshape(-1,3).tolist());m.update()
    m.polygons.foreach_set("use_smooth",np.ones(len(pts)//3,bool));m.normals_split_custom_set(raw["N"][inds[use]].reshape(-1,3).tolist())
    ob=bpy.data.objects.new(n,m);scene.collection.objects.link(ob)
    mat=bpy.data.materials.new(n);mat.diffuse_color=(albedo,albedo,albedo,1);ob.data.materials.append(mat)
for eye,power,size in [((3,-4,3),290,3),((.8,-3,-2.3),180,2)]:
    light=bpy.data.lights.new("Studio","AREA");light.energy=power;light.size=size
    ob=bpy.data.objects.new("Studio",light);scene.collection.objects.link(ob);ob.location=eye;aim(ob,(0,0,0))
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera"));scene.collection.objects.link(cam);scene.camera=cam
review=out/"review";review.mkdir(exist_ok=True)
for name,eye,at,span in [("grey-belly",(3.7,-3.9,-1.35),(-.08,0,-.03),3.2),
                         ("grey-sill",(1.4,-2.6,-1.5),(.73,.1,-.11),2.85)]:
    cam.location=eye;aim(cam,at);cam.data.type="ORTHO";cam.data.ortho_scale=span
    scene.render.filepath=str(review/(name+".png"));bpy.ops.render.render(write_still=True)
    if name=="grey-sill":
        for ob in scene.objects:
            if ob.type=="MESH" and ob.name!="batch_005_part_01125":ob.hide_render=True
        scene.render.filepath=str(review/"grey-sill-only.png")
        bpy.ops.render.render(write_still=True)
