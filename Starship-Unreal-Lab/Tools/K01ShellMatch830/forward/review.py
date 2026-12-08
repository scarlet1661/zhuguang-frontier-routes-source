"""Blender CPU grey views of the forward shell before client integration."""
from pathlib import Path
from collections import defaultdict
import json
import sys
import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]
sys.path.insert(0,str(LAB/"Tools/K01FacetedShell828"))
from review_model import fbx,load
sys.path.insert(0,str(LAB/"Tools/K01LowRidgeA1"))
from clay import mesh_object

def main():
    sys.argv.append("--stern-r1")
    rows,parts,*_=load()
    bases=defaultdict(set)
    for key,r in rows.items():
        p=r["sourcePath"]
        if r["kind"]=="visual" and (p.startswith(("Kestrel/LandingMechanisms/","Kestrel/BoardingPressureDoor/",
                                                  "Kestrel/ShipBoarding/","Kestrel/AirlockCollar/"))
                                    or key in {"part_01821","part_01822","part_01823","part_01838","part_01839"}
                                    or "part_02452"<=key<="part_02466" or "part_01114"<=key<="part_01128"):
            bases[r["fbx"]].add(key)
    for b,ids in bases.items():parts.update(fbx.batch_models(LAB/"SourceData/FBX"/b,ids))
    art=LAB.parent/"Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1"
    parts.update(fbx.batch_models(art/"candidate-hood-surface-p6/fbx/part_02463.fbx"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    mats=[]
    for value in (.095,.24,.31,.55,.045):
        m=bpy.data.materials.new("Grey "+str(value))
        m.use_nodes=True
        bs=m.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value=(value,value,value,1)
        bs.inputs["Roughness"].default_value=.60
        mats.append(m)
    meta=json.loads((HERE/"manifest.json").read_bytes())
    for key in meta["hideVisualIds"]:parts.pop(key,None)
    for k,p in parts.items():
        ob=mesh_object(k,p,rows[k]["origin"],mats)
        if k in {"part_01821","part_01822","part_01823"}:
            ob.data.materials[0]=mats[-1]
    key="SM_K01_ForwardShell829"
    part=fbx.batch_models(HERE/(key+".fbx"))[key]
    delta=mesh_object(key,part,[0,0,0],mats)
    for i,sl in enumerate(part["slots"]):
        delta.data.materials[i]=mats[{"K01_Ivory":3,"K01_Graphite":1,"mat_0237":0,"mat_0236":2,
                                      "mat_0238":2,"K01_SkirtMetal":2,"K01_FootSteel":3}[sl]]
    target=Vector((4,-2.7,1.3))
    for loc,pow,size in [((7,-10,12),5500,8),((-3,0,10),3500,7),((11,5,4),1800,5)]:
        lamp=bpy.data.lights.new("Softbox","AREA")
        lamp.energy=pow;lamp.size=size
        ob=bpy.data.objects.new("Softbox",lamp);ob.location=loc
        ob.rotation_euler=(target-ob.location).to_track_quat("-Z","Y").to_euler()
        scene.collection.objects.link(ob)
    scene.world=bpy.data.worlds.new("Studio")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.09,.10,.11,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value=.65
    cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Lens"));scene.collection.objects.link(cam)
    scene.camera=cam;cam.data.type="ORTHO"
    scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=5
    scene.cycles.use_denoising=True
    import math
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=1280,720,100
    cam.data.type="PERSP";cam.data.sensor_fit="HORIZONTAL";cam.data.sensor_width=36
    cam.data.lens=36/(2*math.tan(math.radians(38)))
    pitch,yaw=map(math.radians,(-8.435337,-120.825222))
    cam.location=(12.66193,-23.10751,5.15188)
    cam.rotation_euler=Vector((math.cos(pitch)*math.cos(yaw),-math.cos(pitch)*math.sin(yaw),math.sin(pitch))).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(HERE/"boarding-shape.png")
    bpy.ops.render.render(write_still=True)
    cam.data.type="ORTHO"
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=940,490,100
    views=[("assembled-forward",(4.5,-2.5,1.3),(.31,-1,.28),14.4,False),
           ("isolated-forward",(4.5,-2.5,1.3),(.31,-1,.28),14.4,True),
           ("assembled-windshield",(7.1,-.5,1.45),(.95,-.65,.58),9.65,False)]
    for name,aim,d,width,solo in views:
        cam.location=Vector(aim)+Vector(d).normalized()*28
        cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat("-Z","Y").to_euler()
        cam.data.ortho_scale=width
        for o in scene.objects:
            if o.type=="MESH":o.hide_render=solo and o!=delta
        scene.render.filepath=str(HERE/(name+".png"))
        bpy.ops.render.render(write_still=True)

if __name__=="__main__": main()
