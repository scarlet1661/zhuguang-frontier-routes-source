"""Render the actual exported FBXs against the exterior neighbours in a neutral studio."""
from pathlib import Path
import json
import sys

import bpy
import numpy as np
from mathutils import Vector

OUT=Path(__file__).resolve().parent
LAB=OUT.parents[2]
sys.path.insert(0,str(LAB/"Tools/K01FacetedShell828"))
from review_model import load,fbx,tri_data

COLOR={"K01_Sage":(.26,.28,.23),"K01_SageFrame":(.25,.273,.237),"K01_Plenum":(.075,.085,.095),"K01_CastSlate":(.20,.25,.28),
       "K01_TrimSteel":(.44,.46,.45),"K01_SafetyOchre":(.56,.34,.1),"K01_PanelPaint":(.58,.62,.60)}


def run():
    sys.argv.append("--stern-r1")
    rows,parts,_,_=load()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    contract=json.loads((OUT/"manifest.json").read_bytes())
    for k,meta in contract["parts"].items():
        parts.update(fbx.batch_models(OUT/meta["fbx"],{k}))
    for k,d in parts.items():
        if k in contract["hideVisualIds"]:continue
        faces,indices=tri_data(d)
        m=bpy.data.meshes.new(k)
        m.from_pydata(d["V"]+np.array(rows[k]["origin"])*[.01,-.01,.01],[],faces)
        m.update()
        for slot in d["slots"]:
            if slot in COLOR:c=COLOR[slot]
            elif k in contract["parts"]:c=(.25,.275,.22)
            elif "0237" in slot:c=(.082,.09,.10)
            else:c=(.40,.41,.39)
            mat=bpy.data.materials.new(slot);mat.use_nodes=True
            bs=mat.node_tree.nodes["Principled BSDF"]
            bs.inputs["Base Color"].default_value=(*c,1.)
            bs.inputs["Metallic"].default_value=.6 if slot=="K01_TrimSteel" else .20
            bs.inputs["Roughness"].default_value=.51
            m.materials.append(mat)
        mats=np.repeat(d["mat"],d["sizes"]-2)
        m.polygons.foreach_set("material_index",mats.astype("int32"))
        m.polygons.foreach_set("use_smooth",np.ones(len(faces),dtype=bool))
        m.normals_split_custom_set(d["N"][indices].reshape(-1,3).tolist())
        ob=bpy.data.objects.new(k,m);bpy.context.collection.objects.link(ob)
    scene=bpy.context.scene
    scene.world=bpy.data.worlds.new("Studio");scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.19,.20,.22,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value=.55
    target=Vector((-7,-4,1.8))
    for pos,w,size in [((-9,-15,16),6200.,9.),((0,-13,4),1500.,7.),((-13,8,9),4700.,7.)]:
        lamp=bpy.data.lights.new("Softbox","AREA");lamp.energy=w;lamp.size=size
        ob=bpy.data.objects.new("Softbox",lamp);scene.collection.objects.link(ob);ob.location=pos
        ob.rotation_euler=(target-ob.location).to_track_quat("-Z","Y").to_euler()
    camera=bpy.data.objects.new("Fit",bpy.data.cameras.new("Fit"))
    camera.data.type="ORTHO";scene.collection.objects.link(camera);scene.camera=camera
    scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=6;scene.cycles.use_denoising=True
    scene.render.resolution_x=1040;scene.render.resolution_y=580;scene.render.resolution_percentage=100
    path=OUT/"review";path.mkdir(exist_ok=True)
    for name,aim,direction,width in [
        ("boarding-side",(-6.6,-4.7,1.5),(.60,-1.80,.50),10.25),
        ("bay",(-7.05,-5.3,1.08),(.31,-1.80,.35),6.6),
        ("upper-shoulder",(-7.4,-4.7,2.8),(-.48,-.88,1.25),8.15)]:
        aim=Vector(aim)
        camera.location=aim+Vector(direction).normalized()*30.
        camera.rotation_euler=(aim-camera.location).to_track_quat("-Z","Y").to_euler()
        camera.data.ortho_scale=width
        scene.render.filepath=str(path/(name+".jpg"))
        scene.render.image_settings.file_format="JPEG"
        bpy.ops.render.render(write_still=True)

if __name__=="__main__":run()
