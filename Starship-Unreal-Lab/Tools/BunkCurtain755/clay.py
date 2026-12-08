"""Four neutral studio views of the two authoring meshes used by the candidate."""
from pathlib import Path
import json
import sys
import bpy
import numpy as np
from mathutils import Vector


lab=Path(__file__).resolve().parents[2]
out=lab/"Automation/Evidence/K01BunkCurtainStudy/strap-a"
if "--" in sys.argv:
    version=sys.argv[sys.argv.index("--")+1]
    assert version in ("fit","drape","drape-r2","mid-tie","upper-fall")
    out=out/version
gallery=out/"clay"
gallery.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(out/"K01-BunkCurtain-A.blend"))
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=20
scene.cycles.use_denoising=True
scene.render.resolution_x,scene.render.resolution_y=500,700
scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
scene.world=bpy.data.worlds.new("Studio")
scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value=(.13,.15,.17,1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.65
clay=bpy.data.materials.new("Neutral clay")
clay.use_nodes=True
bsdf=clay.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value=(.40,.40,.40,1)
bsdf.inputs["Roughness"].default_value=.60
# Show the actual five stock rings as mounting context in the inspection views.
# These meshes are solely in memory in this render and are never exported.
sys.path.insert(0,str(Path(bpy.utils.resource_path("LOCAL"))/"scripts/addons_core/io_scene_fbx"))
import fbx2json
parts={r["id"]:r for r in json.loads((lab/"SourceData/import-manifest.json").read_bytes())["parts"]}
ids=json.loads((out/"geometry.json").read_bytes())["unchangedRings"]
fbx=parts[ids[0]]["fbx"]
tree,_=fbx2json.parse(str(lab/"SourceData/FBX"/fbx),use_namedtuple=True)
geometries={n.props[1].split(b"\0")[0].decode():n for n in next(n for n in tree.elems if n.id==b"Objects").elems if n.id==b"Geometry"}
for name in ids:
    row=parts[name]
    xyz=np.asarray(row["origin"])*(1,-1,1)
    data={n.id:n.props[0] for n in geometries[name].elems if n.id in (b"Vertices",b"PolygonVertexIndex")}
    coords=np.asarray(data[b"Vertices"]).reshape(-1,3)*100+xyz
    faces=[]; face=[]
    for k in data[b"PolygonVertexIndex"]:
        face.append(k if k>=0 else -k-1)
        if k<0:
            faces.append(face); face=[]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(coords.tolist(),[],faces)
    mesh.materials.append(clay)
    for poly in mesh.polygons:poly.use_smooth=True
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
for obj in scene.objects:
    if obj.type=="MESH":
        obj.scale=(.01,.01,.01)
        for slot in obj.material_slots:
            slot.material=clay


def ue(x,y,z):
    return Vector((x*.01,-y*.01,z*.01))


at=ue(318,-177,150)
def area(name,delta,size,power):
    light=bpy.data.lights.new(name,"AREA")
    light.energy=power
    light.shape="DISK"
    light.size=size
    obj=bpy.data.objects.new(name,light)
    scene.collection.objects.link(obj)
    obj.location=at+Vector(delta)
    obj.rotation_euler=(at-obj.location).to_track_quat("-Z","Y").to_euler()


area("Left strip",(-1.80,-1.00,1.15),1.30,145)
area("Front fill",(1.20,-1.80,.05),1.5,71)
area("Rear strip",(.60,1.2,1.0),1.10,125)
area("Low bounce",(-1.45,.95,-.55),1.00,47)
data=bpy.data.cameras.new("Review camera")
data.type="ORTHO"
cam=bpy.data.objects.new("Review camera",data)
scene.collection.objects.link(cam)
scene.camera=cam
for name,center,delta,scale in (
        ("aisle-oblique",at,(-.44,-1,.09),1.95),
        ("profile",at,(-1,-.28,.03),1.95),
        ("bed-reverse",at,(.42,1,.09),1.95),
        ("web-and-slider",ue(318,-177,json.loads((out/"geometry.json").read_bytes())["waistCenterZ"]),(-.72,-1,.24),.42)):
    data.ortho_scale=scale
    cam.location=center+3.2*Vector(delta).normalized()
    cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(gallery/(name+".png"))
    bpy.ops.render.render(write_still=True)
