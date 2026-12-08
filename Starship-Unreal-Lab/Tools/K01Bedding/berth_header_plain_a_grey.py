"""Three CPU clay views of the actual berth wall replacements at assembly coordinates."""
from pathlib import Path
import json
import sys
import numpy as np
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import berth_header_plain_a as build
from berth_round_lamp_wall_seat import decode,geometry,prop,split,one

base=build.geo.STUDY
fabric_version="--fabric" in sys.argv
folder=base/"berth-header-fabric-continuous" if fabric_version else build.OUT
blend="K01-Berth-Fabric-Continuous.blend" if fabric_version else "K01-Berth-Plain-A.blend"
bpy.ops.wm.open_mainfile(filepath=str(folder/blend))
scene=bpy.context.scene
records=json.loads((build.OUT/"geometry.json").read_bytes())["assets"]


def add_wall(ident):
    row=records[ident]
    g=geometry(decode(build.OUT/"fbx"/(Path(row["asset"]).name+".fbx"))[0])
    v=np.asarray(prop(g,b"Vertices")).reshape(-1,3)*100+np.asarray(row["pivot"])*[1,-1,1]
    raw=np.asarray(prop(g,b"PolygonVertexIndex"))
    ids=np.where(raw<0,-raw-1,raw)
    m=bpy.data.meshes.new(ident)
    m.from_pydata(v.tolist(),[],[ids[indices].tolist() for indices in split(raw)])
    m.update()
    for name in row["slots"]:
        m.materials.append(build.geo.material(name))
    mat=np.asarray(prop(one(g.elems,b"LayerElementMaterial"),b"Materials"))
    for face,i in zip(m.polygons,mat):
        face.material_index=int(i)
    o=bpy.data.objects.new(ident,m)
    scene.collection.objects.link(o)


for ident in ("part_02374","part_02371"):
    add_wall(ident)
context_parts=[
        ("berth-shelf-fold-a/K01-Berth-Fold-A.blend",["part_01311","part_01307","part_01308","part_01309","part_01310"]),
        ("berth-postcard-c/K01-Berth-Postcard-C.blend",["part_00156","part_00157"]),
        ("berth-reading-lamp-c/reference-fit/K01-Berth-Reference-Fit.blend",["part_00158","part_00159","part_01314"]),
        ("bedside-wall-b/K01-Bedside-Continuous-B.blend",["part_00153","part_00152","part_00154"])]
if fabric_version:
    context_parts.append(("berth-header-plain-a/K01-Berth-Plain-A.blend",["part_00155","part_02638"]))
for source,ids in context_parts:
    with bpy.data.libraries.load(str(base/source),link=False) as (src,dst):
        assert all(n in src.objects for n in ids)
        dst.objects=ids
    for obj in dst.objects:
        scene.collection.objects.link(obj)

parts=list(scene.objects)
for obj in parts:
    obj.scale=(.01,)*3
tones={"mat_0234":.57,"mat_0133":.27,"mat_0000":.12,"mat_0247":.29,"mat_0002":.37,
       "mat_0256":.26,"mat_0128":.44,"mat_0020":.26,"mat_0035":.15,"mat_0019":.63,"mat_0023":.25,"mat_0017":.245}
for mat in bpy.data.materials:
    mat.use_nodes=True
    bs=next((n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
    if bs is None:
        bs=mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        dest=next((n for n in mat.node_tree.nodes if n.type=="OUTPUT_MATERIAL"),None) or mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
        mat.node_tree.links.new(bs.outputs[0],dest.inputs[0])
    tone=tones.get(mat.name.split(".")[0],.37)
    bs.inputs["Base Color"].default_value=(tone,tone,tone,1.)
    bs.inputs["Roughness"].default_value=.62


def point(t):
    return Vector((t[0]*.01,-t[1]*.01,t[2]*.01))


def aim(obj,eye,target):
    obj.location=point(eye)
    obj.rotation_euler=(point(target)-obj.location).to_track_quat("-Z","Y").to_euler()


def area(name,eye,look,energy,size):
    data=bpy.data.lights.new(name,"AREA")
    data.energy=energy
    data.size=size
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    aim(obj,eye,look)


scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x=880
scene.render.resolution_y=450
scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
world=bpy.data.worlds.new("Clay backdrop")
world.use_nodes=True
scene.world=world
bg=world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
world_output=next((n for n in world.node_tree.nodes if n.type=="OUTPUT_WORLD"),None) or world.node_tree.nodes.new("ShaderNodeOutputWorld")
if not bg.outputs[0].is_linked:
    world.node_tree.links.new(bg.outputs[0],world_output.inputs[0])
bg.inputs["Color"].default_value=(.175,.18,.185,1)
bg.inputs["Strength"].default_value=.54
area("long softbox",(90,-158,302),(236,-295,178),180,2.2)
area("edge",(379,-187,263),(290,-288,185),95,1.4)
camera=bpy.data.cameras.new("Form review")
camera.type="ORTHO"
camera.clip_start=.002
cam=bpy.data.objects.new(camera.name,camera)
scene.collection.objects.link(cam)
scene.camera=cam
out=folder/"grey"
out.mkdir(exist_ok=True)
views=[
        ("01-wall-and-shelf",(213,-36,217),(234,-294,162),3.27),
        ("02-upper-access-joint",(333,-187,243),(245,-308,206),1.45),
        ("03-shelf-and-projection-lens",(329,-198,224),(279,-281,174),.87),
        ("04-quiet-fastener",(330,-185,248),(372.8,-308.,211.8),.29)]
if fabric_version:
    views=[
        ("01-overhead-installed",(185,-38,214),(232,-288,182),3.23),
        ("02-unbroken-textile",(125,-80,237),(232,-307,210),3.0),
        ("03-hatch-pull-and-cloth",(125,-175,242),(104,-308,211),.62),
        ("04-frame-end-from-side",(465,-175,249),(377,-308,211),.65)]
for name,eye,target,width in views:
    aim(cam,eye,target)
    camera.ortho_scale=width
    scene.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)
