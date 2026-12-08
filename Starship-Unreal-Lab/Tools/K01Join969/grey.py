"""Two assembly views and a component-only view of the rail end."""
from pathlib import Path
import sys,json,bpy,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_mesh import ev,here,data,k,g
bpy.ops.wm.read_factory_settings(use_empty=True)
root=Path(sys.argv[sys.argv.index("--")+1]).resolve() if "--" in sys.argv else ev/here.name
row=json.loads((root/"model/manifest.json").read_bytes())["parts"][k]
raw,tri,slots,c=data(root/"model"/row["fbx"])
ctr=np.array([-222.,401.,4.])
s=bpy.context.scene;s.render.engine="CYCLES";s.cycles.samples=12;s.cycles.use_denoising=True
s.render.resolution_x=610;s.render.resolution_y=315;s.render.resolution_percentage=100
s.world=bpy.data.worlds.new("ambient");s.world.color=(.18,)*3
def aim(ob,p):
    ob.rotation_euler=(Vector(p)-ob.location).to_track_quat("-Z","Y").to_euler()
clip=np.all(tri.min(1)<[-140,470,130],axis=1)&np.all(tri.max(1)>[-420,342,-85],axis=1)
objs={}
for lab,name,tone in [(1281,"Backing",.34),(1311,"Shoulder",.46),(1315,"Rail",.57)]:
    pick=clip&(c==lab);idx=g.k1_fbx.triangles(raw)[pick]
    p=((tri[pick]-ctr)*[.01,-.01,.01]).reshape(-1,3)
    m=bpy.data.meshes.new(name);m.from_pydata(p.tolist(),[],np.arange(len(p)).reshape(-1,3).tolist());m.update()
    m.polygons.foreach_set("use_smooth",np.ones(len(idx),bool));m.normals_split_custom_set(raw["N"][idx].reshape(-1,3).tolist())
    ob=bpy.data.objects.new(name,m);s.collection.objects.link(ob);objs[name]=ob
    mat=bpy.data.materials.new(name);mat.diffuse_color=(tone,tone,tone,1.);m.materials.append(mat)
for pos,power,size in [((.8,-2.3,2.8),150,2),((2.2,-1.4,-1.2),35,1.7)]:
    light=bpy.data.lights.new("Area","AREA");light.energy=power;light.size=size
    ob=bpy.data.objects.new("Area",light);s.collection.objects.link(ob);ob.location=pos;aim(ob,(0,0,0))
cam=bpy.data.objects.new("camera",bpy.data.cameras.new("camera"));s.collection.objects.link(cam);s.camera=cam
dst=root/"review";dst.mkdir(exist_ok=True)
for name,pos,only in [("grey-belly",(3,-2.5,-.9),False),("grey-side",(.45,-3,-.3),False),
                      ("grey-rail",(.45,-3,-.3),True)]:
    cam.location=pos;aim(cam,(0,0,0));cam.data.type="ORTHO";cam.data.ortho_scale=1.58
    if only:
        objs["Shoulder"].hide_render=True;objs["Backing"].hide_render=True
    s.render.filepath=str(dst/(name+".png"));bpy.ops.render.render(write_still=True)
