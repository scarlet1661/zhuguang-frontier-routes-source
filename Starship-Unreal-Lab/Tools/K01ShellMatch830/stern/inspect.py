"""Render the exported stern, with and without the neighbouring assembly."""
import json
from pathlib import Path
import sys
import math

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]
sys.path[:0]=[str(LAB/"Tools/K01FacetedShell828"),str(LAB/"Tools/Exterior748")]
from review_model import load, fbx


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sys.argv.append("--stern-r1")
    rows,parts,_,_=load()
    add={p for p,r in rows.items() if p>="part_02452" and p<"part_02467" and r["kind"]=="visual"}
    parts.update(fbx.batch_models(LAB/"SourceData/FBX/batch_013.fbx",add))
    aerial="part_01908"
    parts.update(fbx.batch_models(LAB/"SourceData/FBX"/rows[aerial]["fbx"],{aerial}))
    parts.update(fbx.batch_models(HERE/"part_02484.fbx"))
    shoulders=LAB/"Tools/K01WholeShell829/shoulder/fbx"
    for label in ("part_02487","part_02488"):
        parts.update(fbx.batch_models(shoulders/(label+".fbx")))
    for k in ["part_01872","part_01901",*["part_%05d"%i for i in range(2491,2507)]]:
        parts.pop(k,None)
    meta=json.loads((HERE/"manifest.json").read_bytes())["parts"]["part_02484"]
    scene=bpy.context.scene
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    def material(name,color,metallic):
        m=bpy.data.materials.new(name)
        m.use_nodes=True
        b=m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value=(*color,1)
        b.inputs["Roughness"].default_value=.53
        b.inputs["Metallic"].default_value=metallic
        return m
    defs=[("Graphite",(.115,.119,.119),.3),("Sealed ivory",(.56,.56,.51),.12),
          ("Sage",(.32,.35,.29),.18),("Trim",(.33,.35,.35),.62),
          ("Lit ceramic",(.7,.74,.77),.22),("Nozzle",(.10,.115,.12),.73)]
    materials=[material(*d) for d in defs]
    for key,m in parts.items():
        fi=fbx.triangles(m)
        verts=m["V"]+np.array(rows[key]["origin"])*[.01,-.01,.01]
        faces=m["corners"][fi]
        sl=np.repeat(m["mat"],m["sizes"]-2)
        maps=[]
        for name in m["slots"]:
            maps.append(0 if name in ("mat_0237","mat_k01stern","K01_Graphite","K01_Plenum","K01_CastSlate") else 2 if name in ("K01_Sage","mat_0241")
                        else 3 if name in ("mat_0240","K01_GrilleSteel","K01_TrimSteel") else 4 if name=="mat_0213" else 5
                        if name in ("mat_0244","mat_0238") else 1)
        orig=meta["baseTriangles"] if key=="part_02484" else len(faces)
        for tag,sel in (("context",slice(0,orig)),("new",slice(orig,None))):
            indices=faces[sel]
            if not len(indices):continue
            mesh=bpy.data.meshes.new(key)
            mesh.from_pydata(verts.tolist(),[],indices.tolist())
            mesh.update()
            for mat in materials:mesh.materials.append(mat)
            mesh.polygons.foreach_set("material_index",np.array(maps,dtype=np.int32)[sl[sel]])
            mesh.polygons.foreach_set("use_smooth",np.ones(len(indices),dtype=bool))
            if m["N"] is not None:mesh.normals_split_custom_set(m["N"][fi[sel]].reshape(-1,3).tolist())
            ob=bpy.data.objects.new(key+":"+tag,mesh)
            ob["new"]=tag=="new"
            scene.collection.objects.link(ob)
    scene.world=bpy.data.worlds.new("Studio")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.12,.14,.16,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value=.7
    focus=Vector((-6,0,1.8))
    for name,pos,power,size in (("Top",(-17,-11,19),9000,12),("Opposite",(-12,13,10),6300,9),
                                ("Rim",(11,-6,12),7000,11)):
        data=bpy.data.lights.new(name,"AREA")
        data.shape="DISK";data.size=size;data.energy=power
        ob=bpy.data.objects.new(name,data);ob.location=pos;scene.collection.objects.link(ob)
        ob.rotation_euler=(focus-ob.location).to_track_quat("-Z","Y").to_euler()
    camera=bpy.data.objects.new("Ortho",bpy.data.cameras.new("Review"))
    camera.data.type="ORTHO";scene.collection.objects.link(camera);scene.camera=camera
    scene.render.engine="CYCLES";scene.cycles.samples=8;scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y=880,550
    scene.render.resolution_percentage=100
    out=HERE/"preview";out.mkdir(exist_ok=True)
    if "--original-cameras" in sys.argv:
        scene.render.resolution_x,scene.render.resolution_y=1088,612
        camera.data.type="PERSP"
        for name,position,p,yaw,hfov in (("side",(12.66192681,-23.10751,5.15187958),-8.435337,-120.825222,76),
                                         ("stern",(-30,-21,10),-13.810273,-35.24613,64)):
            p,yaw=map(math.radians,(p,yaw))
            direction=Vector((math.cos(p)*math.cos(yaw),-math.cos(p)*math.sin(yaw),math.sin(p)))
            camera.data.lens=camera.data.sensor_width/(2*math.tan(math.radians(hfov/2)))
            camera.location=position
            camera.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
            scene.render.filepath=str(out/(name+".png"))
            bpy.ops.render.render(write_still=True)
        return
    for name,aim,direction,width,only in (
        ("assembled",(-6,0,1.6),(-1,-.83,.56),19.6,False),
        ("isolated",(-6,0,1.6),(-1,-.83,.56),19.6,True),
        ("transom",(-10.8,0,.86),(-1,-.12,.22),14.9,False),
        ("top",(-4.5,0,1.8),(-.1,-.11,1),22.,False)):
        if "--first" in sys.argv and name!="assembled":continue
        aim=Vector(aim)
        camera.location=aim+Vector(direction).normalized()*38.
        camera.rotation_euler=(aim-camera.location).to_track_quat("-Z","Y").to_euler()
        camera.data.ortho_scale=width
        for o in scene.objects:
            if o.type=="MESH":o.hide_render=only and not o["new"]
        scene.render.filepath=str(out/(name+".png"))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":main()
