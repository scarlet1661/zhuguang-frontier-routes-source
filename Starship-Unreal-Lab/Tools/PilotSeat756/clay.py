"""Photograph the actual FBX source meshes together with the unchanged pedestal and controls."""
from pathlib import Path
import importlib
import json
import sys
import bpy
import numpy as np
from mathutils import Vector

lab=Path(__file__).resolve().parents[2]
variant=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
version="B2" if variant in (["detail"],["shoulder-fit"]) else "B"
out=lab/"Automation/Evidence/K01PilotSeatStudy"/("open-frame-"+version.lower())
if variant==["shoulder-fit"]:out=out/"shoulder-fit"
gallery=out/"clay"
gallery.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(out/("K01-PilotSeat-"+version+".blend")))
spec=json.loads((out/"geometry.json").read_bytes())
rows={q["id"]:q for q in json.loads((lab/"SourceData/import-manifest.json").read_bytes())["parts"]}
wanted=spec["stockContext"]
sys.path.insert(0,str(Path(bpy.utils.resource_path("LOCAL"))/"scripts/addons_core/io_scene_fbx"))
import fbx2json
for batch in sorted({rows[i]["fbx"] for i in wanted}):
    importlib.reload(fbx2json)
    root,_=fbx2json.parse(str(lab/"SourceData/FBX"/batch),use_namedtuple=True)
    for g in next(o for o in root.elems if o.id==b"Objects").elems:
        if g.id!=b"Geometry":continue
        name=g.props[1].split(b"\0")[0].decode()
        if name not in wanted:continue
        row=rows[name]
        vertices=np.asarray(next(t for t in g.elems if t.id==b"Vertices").props[0]).reshape(-1,3)*100+np.asarray(row["origin"])*(1,-1,1)
        raw=np.asarray(next(t for t in g.elems if t.id==b"PolygonVertexIndex").props[0])
        tri=np.where(raw<0,-1-raw,raw).reshape(-1,3)
        m=bpy.data.meshes.new(name)
        m.from_pydata(vertices.tolist(),[],tri.tolist())
        m.update()
        obj=bpy.data.objects.new(name,m)
        bpy.context.collection.objects.link(obj)
scene=bpy.context.scene
clay=bpy.data.materials.new("Inspection grey")
clay.use_nodes=True
shader=clay.node_tree.nodes["Principled BSDF"]
shader.inputs["Base Color"].default_value=(.40,.40,.40,1)
shader.inputs["Roughness"].default_value=.63
for obj in list(bpy.data.objects):
    if obj.type=="MESH":
        obj.data.materials.clear()
        obj.data.materials.append(clay)
        for p in obj.data.polygons:p.material_index=0
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=16
scene.cycles.use_denoising=True
scene.render.resolution_x=530
scene.render.resolution_y=600
scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
scene.world=bpy.data.worlds.new("Studio")
scene.world.use_nodes=True
bg=scene.world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value=(.19,.215,.23,1)
bg.inputs["Strength"].default_value=.65
target=Vector((709,0,91))
def orient(ob,t):
    ob.rotation_euler=(t-ob.location).to_track_quat("-Z","Y").to_euler()
for pos,pwr,size in [((430,-165,337),1300000,160),((840,175,232),1000000,140),((570,164,80),360000,110)]:
    l=bpy.data.lights.new("Softbox","AREA")
    l.energy=pwr
    l.shape="DISK"
    l.size=size
    ob=bpy.data.objects.new("Softbox",l)
    bpy.context.collection.objects.link(ob)
    ob.location=pos
    orient(ob,target)
camdata=bpy.data.cameras.new("Camera")
camdata.type="ORTHO"
camdata.clip_end=3000
cam=bpy.data.objects.new("Camera",camdata)
bpy.context.collection.objects.link(cam)
scene.camera=cam
for name,position,aim,scale in [
        ("rear",(330,0,123),(700,0,91),208),("rear-quarter",(405,211,169),(705,0,92),207),
        ("side",(668,376,132),(709,0,92),209),("joint",(535,120,105),(688,19,68),69)]:
    cam.location=position
    orient(cam,Vector(aim))
    camdata.ortho_scale=scale
    scene.render.filepath=str(gallery/(name+".png"))
    bpy.ops.render.render(write_still=True)
