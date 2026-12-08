"""Two assembly views of the as-exported deck, supports and lower pins."""
from pathlib import Path
import sys,json
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01Mast955 import model as mast
io=mast.io
out=mast.OUT.parents[1]/"K01LiftDeck963"
folder=out/"review";folder.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
for src,numbers in [(out.parent/"K01LiftDeck962/model",[494]),(out/"model",[534,540]),(mast.OUT,[537,543])]:
    for key,r in json.loads((src/"manifest.json").read_bytes())["parts"].items():
        if int(key[-5:]) not in numbers:continue
        q=io.source.batch_models(src/r["fbx"],{key})[key]
        tris=io.source.triangles(q)
        data=bpy.data.meshes.new(key);data.from_pydata(q["V"].tolist(),[],q["corners"][tris].tolist());data.update()
        data.normals_split_custom_set(q["N"][tris].reshape(-1,3).tolist())
        ob=bpy.data.objects.new(key,data);scene.collection.objects.link(ob)
        at=r["pivotCm"];ob.location=(at[0]/100,-(at[1]-644)/100,(at[2]+163.5)/100)
        mat=bpy.data.materials.new(key);mat.diffuse_color=(*((.48,)*3 if int(key[-5:])==494 else (.25,)*3),1)
        data.materials.append(mat)
scene.render.engine="CYCLES";scene.cycles.samples=14;scene.cycles.use_denoising=True
scene.render.resolution_x=690;scene.render.resolution_y=365;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Studio");scene.world.color=(.23,.23,.23)
for pos,power in [((1.4,-3,3.3),330),((-2,.5,3.5),220),((1,2,1),90)]:
    light=bpy.data.lights.new("Softbox","AREA");light.energy=power;light.size=2.7
    obj=bpy.data.objects.new("Softbox",light);scene.collection.objects.link(obj)
    obj.location=pos;obj.rotation_euler=(-Vector(pos)).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("Assembly camera",bpy.data.cameras.new("Camera"));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type="ORTHO"
for name,eye,aim,scale in [("grey-overall",(1.5,-3.0,2.1),(0,0,0),2.95),
                            ("grey-joint",(2.2,-2.1,.75),(1.08,-.105,.01),.79)]:
    cam.location=eye;cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale=scale;scene.render.filepath=str(folder/(name+".png"));bpy.ops.render.render(write_still=True)
