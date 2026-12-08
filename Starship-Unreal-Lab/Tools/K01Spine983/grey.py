"""Matte studio views of the actual exported rail and both adjacent hatch pressings."""
from pathlib import Path
import json, math, sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from K01Nozzle832.model import build as io
baseline=lab/"Automation/Evidence/K01Spine983"
out=Path(sys.argv[sys.argv.index("--")+1]).resolve() if "--" in sys.argv else baseline
review=out/"review"
review.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
for tag in ("rail","hatches"):
    directory=(baseline if tag=="rail" else out)/"model"
    row=json.loads((directory/(tag+".json")).read_bytes())
    key=row["part"]
    raw=io.source.batch_models(directory/row["fbx"],{key})[key]
    world=raw["V"]*[100,-100,100]+row["pivot"]
    ti=io.source.triangles(raw); ix=raw["corners"][ti]
    mats=np.repeat(raw["mat"],raw["sizes"]-2)
    keep=np.ones(len(ix),bool)
    if tag=="hatches":
        mid=world[ix].mean(axis=1)
        # Separate the actual covers from the parent ship for this studio view.
        reference=lab/"Tools/K01Roof840r1/model"
        original=io.source.batch_models(reference/(key+".fbx"),{key})[key]
        meta=json.loads((reference/"manifest.json").read_bytes())["parts"][key]
        verts=original["V"]*[100,-100,100]+meta["pivot"]
        old_faces=original["corners"].reshape(-1,3)
        faces=np.vstack([old_faces[g["firstTriangle"]:g["firstTriangle"]+g["triangles"]] for g in meta["features"].values()])
        surface=BVHTree.FromPolygons(verts.tolist(),faces.tolist(),all_triangles=True)
        keep=np.zeros(len(ix),bool)
        candidates=np.where((mid[:,0]>65)&(mid[:,0]<645)&(np.abs(mid[:,1])<352)&(mid[:,2]>242))[0]
        for i in candidates:
            a=world[ix[i]]
            if surface.find_nearest(mid[i])[3]>.95:continue
            keep[i]=all(surface.find_nearest(p)[3]<1.1 for p in a)
        # The new recess geometry extends below the old flat die.
        depth=json.loads((directory/"hatch-scope.json").read_bytes())["depthCm"]
        keep |= (mid[:,0]>257.9)&(mid[:,0]<460.1)&(abs(mid[:,1])>167.9)&(abs(mid[:,1])<228.1)&(abs(mid[:,2]-(344.8-.163*(abs(mid[:,1])-230)-.013*(mid[:,0]-196)-13.8*(mid[:,1]<0)))<depth+.09)&(mats==row["slots"].index("K01_Ivory"))
    use,remap=np.unique(ix[keep],return_inverse=True)
    mesh=bpy.data.meshes.new(key)
    pos=(world[use]-[240,0,325])*[.01,-.01,.01]
    mesh.from_pydata(pos.tolist(),[],remap.reshape(-1,3).tolist());mesh.update()
    ob=bpy.data.objects.new(key,mesh);scene.collection.objects.link(ob)
    for slot in raw["slots"]:
        mat=bpy.data.materials.new(slot)
        k=.34 if tag=="rail" else .57
        if "Graphite" in slot or "Well" in slot:k=.16
        mat.diffuse_color=(k,k,k,1);mat.use_nodes=True
        mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(k,k,k,1)
        mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index",np.array(mats[keep],np.int32))
    mesh.polygons.foreach_set("use_smooth",np.ones(keep.sum(),bool))
    mesh.normals_split_custom_set(raw["N"][ti[keep]].reshape(-1,3).tolist())

scene.render.engine="CYCLES";scene.cycles.samples=12;scene.cycles.use_denoising=True
scene.render.resolution_x=760;scene.render.resolution_y=480;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Studio");scene.world.color=(.25,)*3
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()
for loc,power,size in [((-4,-5,7),1300,4),((0,5,4),550,3)]:
    light=bpy.data.lights.new("Area","AREA");light.energy=power;light.size=size
    ob=bpy.data.objects.new("Area",light);scene.collection.objects.link(ob);ob.location=loc;aim(ob,(0,0,0))
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Lens"));scene.collection.objects.link(cam);scene.camera=cam
cam.data.type="ORTHO"
for label,eye,width,target in [("oblique",(-5.8,-4.6,6.5),9.2,(0,0,0)),("detail",(-.8,3.4,3.),4.4,(.55,.52,0))]:
    cam.location=eye;cam.data.ortho_scale=width;aim(cam,target)
    scene.render.filepath=str(review/("grey-"+label+".png"));bpy.ops.render.render(write_still=True)
