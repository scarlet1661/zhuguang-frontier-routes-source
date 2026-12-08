"""Two inspection views of the level FBX and the bridge at its runtime end stops."""
from pathlib import Path
import sys
import math
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01LiftDeck960 import model

dst=model.out.parent/"review"
dst.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def obj(name,vertices,faces):
    data=bpy.data.meshes.new(name)
    data.from_pydata(vertices,[],faces);data.update()
    o=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(o)
    return o

def mat(name,rgb):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
    bsdf=m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value=(*rgb,1)
    bsdf.inputs["Roughness"].default_value=.58
    return m

raw,deck=model.side.read(model.out/(model.key+".fbx"))
xyz=(np.array(deck.faces)[:,:,:3]-model.pivot)/100
plate=obj("承载板",xyz.reshape(-1,3).tolist(),np.arange(len(xyz)*3).reshape(-1,3).tolist())
for label,v in (("板身",.29),("防滑面",.09),("金属收边",.41)):
    plate.data.materials.append(mat(label,(v,v,v)))
for p,slot in zip(plate.data.polygons,deck.slots):
    p.material_index=slot
def section(name,a,b,near,far,depth0,depth1,w,z):
    verts=[(a,near,z),(b,near,z),(b-w,far,z),(a+w,far,z),(a,near,z-depth0),(b,near,z-depth0),
           (b-w,far,z-depth1),(a+w,far,z-depth1)]
    o=obj(name,(np.array(verts)/100).tolist(),[(0,1,2,3),(4,7,6,5),(0,3,7,4),(1,5,6,2),(0,4,5,1),(2,6,7,3)])
    o.data.materials.append(plate.data.materials[0]);return o
flap=section("搭板",-71,71,0,56,2.25,.21,2.2,0)
runners=[];sliders=[];bearings=[]
for sign in (-1,1):
    x=sign*71.85
    runners.append(section("导轨",x-.82,x+.82,-15,2.15,2.18,2.18,0,-1.32))
    sliders.append(section("中节",x-.56,x+.56,.75,1.85,2.97,2.97,0,-.78))
    bearings.append(section("铰座",x-.43,x+.43,.88,1.72,2.3,2.3,0,-.83))
    ys=1.3+.48*np.cos(np.arange(16)*np.pi/8);zs=-.9+.48*np.sin(np.arange(16)*np.pi/8)
    verts=np.array([(sign*ax,y,z) for ax in (70.25,72.36) for y,z in zip(ys,zs)])/100
    bearings.append(obj("转轴",verts.tolist(),[(i,(i+1)%16,16+(i+1)%16,16+i) for i in range(16)]+[tuple(range(16,32))]))
for x in (-45,45):
    for y in range(5,53,6):
        mark=obj("防滑嵌条",[(a/100,b/100,.00026) for a,b in ((x-13,y+.55),(x+13,y-.55),(x+13,y+.35),(x-13,y+1.45))],[(0,1,2,3)])
        mark.parent=flap;mark.data.materials.append(plate.data.materials[1])
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=10
scene.render.resolution_percentage=100;scene.render.resolution_x=820;scene.render.resolution_y=490
scene.world=bpy.data.worlds.new("studio");scene.world.color=(.30,.30,.30)
for loc,power,size in [((0,-2,4),300,4),((3,3,3),480,3),((-3,1,1),120,2)]:
    light=bpy.data.lights.new("softbox",'AREA');light.energy=power;light.size=size
    o=bpy.data.objects.new("softbox",light);bpy.context.collection.objects.link(o);o.location=loc
    o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
c=bpy.data.cameras.new("inspection");cam=bpy.data.objects.new("inspection",c)
bpy.context.collection.objects.link(cam);scene.camera=cam;c.type='ORTHO';c.ortho_scale=3.55
for opened,eye,file in [(True,(2.4,3.6,2.15),"grey-open"),(False,(-1.8,3.3,.83),"grey-stowed")]:
    y,z=(82.14,.74) if opened else (23.,-2.3)
    arm=56-1.3;pin=Vector((0,.013,-.009))
    flap.rotation_euler.x=-(math.asin((9.53-.9)/math.hypot(arm,.9))+math.atan2(.9,arm)) if opened else 0
    flap.location=Vector((0,y/100,z/100))+pin-flap.rotation_euler.to_matrix()@pin
    for r in runners:r.location=(0,y/100,-.023)
    for r in sliders:r.location=(0,y/100,(z-2.3)/200)
    for r in bearings:r.location=(0,y/100,z/100)
    aim=Vector((0,.22 if opened else .04,0));cam.location=eye;cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(dst/(file+".png"));bpy.ops.render.render(write_still=True)

