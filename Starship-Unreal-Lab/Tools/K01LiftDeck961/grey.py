"""Two studio inspection views made from the private FBX and captured Shipping vertices."""
from pathlib import Path
import sys,json,math
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01LiftDeck960 import model

out=(Path(sys.argv[sys.argv.index("--deck-root")+1]) if "--deck-root" in sys.argv else
     model.out.parents[1]/"K01LiftDeck961")
dest=out/"review"
dest.mkdir(exist_ok=True)
folder=(Path(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else
        Path(json.loads((out/"captures.json").read_bytes())["folder"]))
p=json.loads((folder/"original/phase-110.json").read_bytes())
data=next(v for v in p["presentationMetrics"]["checks382"] if "sealSweep" in v)
bpy.ops.wm.read_factory_settings(use_empty=True)
def mesh(name,vertices,faces):
    data=bpy.data.meshes.new(name);data.from_pydata(vertices,[],faces);data.update()
    item=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(item);return item
def material(name,k):
    m=bpy.data.materials.new(name);m.use_nodes=True
    b=m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value=(k,k,k,1);b.inputs["Roughness"].default_value=.48
    return m
sheet,grip,edge,rubber=[material(n,k) for n,k in (("板身",.27),("耐磨块",.16),("压条",.46),("胶唇",.038))]
_,fbx=model.side.read(out/"model"/(model.key+".fbx"))
xyz=(np.array(fbx.faces)[:,:,:3]-model.pivot)/100
deck=mesh("承载板",xyz.reshape(-1,3).tolist(),np.arange(xyz.shape[0]*3).reshape(-1,3).tolist())
for m in (sheet,grip,edge):deck.data.materials.append(m)
for f,slot in zip(deck.data.polygons,fbx.slots):f.material_index=slot
def component(name,vertices,sizes,m):
    points=[(v["x"]/100,v["y"]/100,v["z"]/100) for v in vertices]
    faces=[];start=0
    for count in sizes:
        faces.append(tuple(range(start,start+count)));start+=count
    assert len(points)==start
    node=mesh(name,points,faces);node.data.materials.append(m);return node
seals=[component(k,data[g][0],([9,9]+[4]*9)*3,rubber) for k,g in (("上胶唇","upperGeometry"),("下胶唇","lowerGeometry"))]
leaf=component("搭板",data["leafGeometry"][0],[4]*6,sheet)
marks=component("防滑嵌条",data["leafGeometry"][1],[4]*(len(data["leafGeometry"][1])//4),grip)
pins=component("搭板铰座",data["pinsGeometry"][0],([4]*22+[16])*2,edge)
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.samples=12
scene.render.resolution_x=900;scene.render.resolution_y=470;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("studio");scene.world.color=(.29,.29,.29)
for loc,power,size in [((0,-2,4),300,4),((3,3,3),450,3),((-3,1,1),110,2)]:
    l=bpy.data.lights.new("柔光","AREA");l.energy=power;l.size=size
    o=bpy.data.objects.new("柔光",l);bpy.context.collection.objects.link(o);o.location=loc
    o.rotation_euler=(-Vector(loc)).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("检视",bpy.data.cameras.new("检视"));bpy.context.collection.objects.link(cam);scene.camera=cam
cam.data.type="ORTHO";cam.data.ortho_scale=2.50
for i,eye,focus,name in [(0,(-1.2,3.8,.86),(0,.48,-.015),"grey-stowed"),(180,(1.4,3.2,1.36),(0,.58,-.02),"grey-wiping")]:
    v=data["sealSweep"][i]
    for o,k in [(seals[0],"top"),(seals[1],"bottom"),(leaf,"leaf"),(marks,"leaf"),(pins,"pin")]:
        s=v[k];o.location=(0,s["y"]/100,s["z"]/100);o.rotation_euler.x=math.atan2(s["sin"],s["cos"])
    cam.location=eye;cam.rotation_euler=(Vector(focus)-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(dest/(name+".png"));bpy.ops.render.render(write_still=True)

