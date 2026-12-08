"""Three orthographic close-ups of the cabinet pull under neutral studio light."""
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

BASE=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy/galley-dining-b/handle-b"
model=BASE/"model/K01-Mess-Graphite-Pull-B.blend"
OUT=BASE/"grey"
if "--" in sys.argv:
    model, OUT = map(Path, sys.argv[sys.argv.index("--")+1:])
bpy.ops.wm.open_mainfile(filepath=str(model.resolve(strict=True)))
OUT.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
leaf=bpy.data.objects["part_01362"]
for obj in scene.objects:
    if obj.type=="MESH":
        obj.matrix_world=Matrix.Scale(.01,4)@obj.matrix_world
        obj.hide_render=obj!=leaf
for mat in leaf.data.materials:
    # Neutral-grey form studies preserve roughness hierarchy and material separation.
    grey,metal,rough={"mat_0031":(.35,.10,.55),"mat_0233":(.19,.57,.50),
                     "mat_0000":(.095,.04,.63),"mat_0012":(.24,.02,.6)}[mat.name]
    mat.use_nodes=True
    mat.node_tree.nodes.clear()
    bsdf=mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value=(grey,grey,grey,1)
    bsdf.inputs["Metallic"].default_value=metal
    bsdf.inputs["Roughness"].default_value=rough
    out=mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(bsdf.outputs[0],out.inputs[0])
scene.world=bpy.data.worlds.new("Neutral studio")
scene.world.use_nodes=True
background=next(node for node in scene.world.node_tree.nodes if node.type=="BACKGROUND")
background.inputs[0].default_value=(.22,.22,.22,1)
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.resolution_x=800
scene.render.resolution_y=480
scene.render.resolution_percentage=100
target=Vector((3.2835,-2.086,.6615))
camera=bpy.data.objects.new("Lens",bpy.data.cameras.new("Lens"))
scene.collection.objects.link(camera)
scene.camera=camera
camera.data.type="ORTHO"
camera.data.clip_start=.005
for name,offset,size,power in [("Top",(-.12,.16,.23),.15,2.0),
                               ("Fill",(.23,.14,.04),.14,.6),
                               ("Bottom",(-.08,.12,-.15),.12,.2)]:
    data=bpy.data.lights.new(name,"AREA")
    data.size=size
    data.energy=power
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.location=target+Vector(offset)
    obj.rotation_euler=(-Vector(offset)).to_track_quat("-Z","Y").to_euler()
for name,offset,width in [("handle-face",(.005,.33,.016),.215),
                          ("handle-oblique",(.17,.26,.12),.215),
                          ("handle-underlip",(-.12,.24,-.11),.198)]:
    camera.location=target+Vector(offset)
    camera.rotation_euler=(-Vector(offset)).to_track_quat("-Z","Y").to_euler()
    camera.data.ortho_scale=width
    scene.render.filepath=str(OUT/(name+".png"))
    bpy.ops.render.render(write_still=True)
