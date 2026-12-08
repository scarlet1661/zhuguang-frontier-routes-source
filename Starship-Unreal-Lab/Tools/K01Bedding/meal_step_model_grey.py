"""Closed, open and shoulder studio views of the exact private dining meshes."""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Matrix, Vector

flush="--" in sys.argv and "flush" in sys.argv[sys.argv.index("--")+1:]
ROOT=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy/galley-dining-b"/("flush-cabinet" if flush else "stepped-cabinet")
OUT=ROOT/"grey"
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model"/("K01-Mess-Flush-Cabinet-B.blend" if flush else "K01-Mess-Stepped-Cabinet-B.blend")))
sc=bpy.context.scene
models=[o for o in sc.objects if o.type=="MESH"]
greys={"mat_0031":.32,"mat_0233":.18,"mat_0000":.085,"mat_0002":.39,
       "mat_0020":.50,"mat_0019":.48,"mat_0012":.23,"mat_0023":.45,
       "mat_0130":.65,"mat_0132":.20,"mat_0025":.70,"mat_0116":.49}
for m in bpy.data.materials:
    m.use_nodes=True
    m.node_tree.nodes.clear()
    s=m.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    g=greys.get(m.name,.38)
    s.inputs["Base Color"].default_value=(g,g,g,1)
    s.inputs["Roughness"].default_value=.57
    o=m.node_tree.nodes.new("ShaderNodeOutputMaterial")
    m.node_tree.links.new(s.outputs[0],o.inputs[0])
scale=Matrix.Scale(.01,4)
for o in models:o.matrix_world=scale@o.matrix_world
world=bpy.data.worlds.new("Room fill")
sc.world=world
world.use_nodes=True
bg=world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value=(.125,.14,.15,1)
bg.inputs["Strength"].default_value=.7
sc.render.engine="CYCLES"
sc.cycles.device="CPU"
sc.cycles.samples=16
sc.cycles.use_denoising=True
sc.render.resolution_x,sc.render.resolution_y=1000,620
sc.render.resolution_percentage=100
data=bpy.data.cameras.new("Orthographic review")
data.type="ORTHO";data.clip_start=.01
cam=bpy.data.objects.new("Camera",data);sc.collection.objects.link(cam);sc.camera=cam
lights=[]
for i in range(3):
    lamp=bpy.data.lights.new("Studio softbox "+str(i),"AREA")
    lamp.shape="DISK"
    obj=bpy.data.objects.new(lamp.name,lamp)
    sc.collection.objects.link(obj)
    lights.append(obj)


def xyz(p):
    return Vector((p[0],-p[1],p[2]))*.01


def render(name,center,away,width):
    p=xyz(center)
    v=xyz(away).normalized()
    cam.location=p+v*width*3
    cam.rotation_euler=(-v).to_track_quat("-Z","Y").to_euler()
    data.ortho_scale=width
    for light,offset,power,size in zip(lights,[(.45,1.05,1.5),(-.65,1.65,.35),(-.20,-.93,1.3)],
                                        [135,88,84],[1.18,1.,.76],strict=True):
        light.location=p+width*Vector(offset)
        light.rotation_euler=(p-light.location).to_track_quat("-Z","Y").to_euler()
        light.data.energy=power*width**2
        light.data.size=size*width
    sc.render.filepath=str(OUT/(name+".png"))
    bpy.ops.render.render(write_still=True)


render("01-closed-three-quarter",(275,252,49),(35,-180,65 if flush else 84),3.25)
if flush:
    render("02-front-edge",(272,243,62),(78,-223,17),2.69)
else:
    render("02-shoulder-and-grip",(318,219,66),(-101,-160,75),1.68)
p=xyz((388.4,208.2,6.))
leaf=bpy.data.objects["part_01362"]
leaf.matrix_world=Matrix.Translation(p)@Matrix.Rotation(math.radians(-84),4,"Z")@Matrix.Translation(-p)@scale
render("03-open-shelves",(346,222,46 if flush else 37),(-91,-190,67),2.18)
render("04-open-full",(278,235,52),(-102,-190,104),3.40)
