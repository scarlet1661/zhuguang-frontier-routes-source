"""Neutral views of the actual B-wall geometry; original UE-centimetre assembly."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

B3 = "--b3" in sys.argv
B4 = "--b4" in sys.argv or "--b4-final" in sys.argv
A1 = "--a1" in sys.argv
SAME_VIEWS = "--r2-for-b3" in sys.argv
WALL=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy/living-service-wall-b"
OUT=WALL/("b4-continuous-liner" if B4 else "b3-long-sweep" if B3 else "r2-stock-face")
if "--b4-final" in sys.argv:
    OUT=OUT/"r1-clock-fit"
assembly = "K01-Living-Service-Wall-" + ("B4" if B4 else "B3" if B3 else "B") + ".blend"
if A1:
    OUT=WALL/"a1-flush-panels"
    assembly="K01-Living-Service-Wall-A1.blend"
bpy.ops.wm.open_mainfile(filepath=str(OUT/assembly))
scene=bpy.context.scene
if B4 or A1:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from build_mattress_deck import source as source_geometry
    from service_wall_b4 import NAME, tree, mesh
    vertices, faces, _ = source_geometry("part_00156")
    clock_mesh = bpy.data.meshes.new("Clock - existing frame")
    clock_mesh.from_pydata((vertices * mesh.MIRROR).tolist(), [], faces.tolist())
    clock_mesh.materials.append(mesh.material("mat_0002"))
    clock = bpy.data.objects.new("Stock clock body", clock_mesh)
    scene.collection.objects.link(clock)
    if B4:
        assert not tree(clock).overlap(tree(bpy.data.objects[NAME]))
for obj in scene.objects:
    if obj.type=="MESH":
        obj.scale=(.01,)*3
for mat in bpy.data.materials:
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get("Principled BSDF")
    if not shader: continue
    tone={"mat_0234":.50,"mat_0133":.24,"mat_0020":.33,"mat_0002":.49}.get(mat.name,.39)
    shader.inputs["Base Color"].default_value=(tone,tone,tone,1.)
    shader.inputs["Roughness"].default_value=.58
scene.world=bpy.data.worlds.new("Indirect neutral light")
scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value=(.24,.24,.24,1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.6
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=1100,500,100
def cm(p): return Vector((p[0]/100,-p[1]/100,p[2]/100))
for name,loc,power,size in (("window",(-330,25,450),760,3.5),("wall rake",(400,-202,295),420,2.3),
                            ("front fill",(45,190,160),240,2.8)):
    lamp=bpy.data.lights.new(name,"AREA")
    lamp.energy,lamp.shape,lamp.size=power,"DISK",size
    obj=bpy.data.objects.new(name,lamp)
    scene.collection.objects.link(obj)
    obj.location=cm(loc)
    obj.rotation_euler=(cm((70,-310,145))-obj.location).to_track_quat("-Z","Y").to_euler()
camera=bpy.data.cameras.new("Wall camera")
camera.type="ORTHO"
cam=bpy.data.objects.new("Wall camera",camera)
scene.collection.objects.link(cam)
scene.camera=cam
folder=(WALL/"b3-long-sweep/clay-before") if SAME_VIEWS else OUT/"clay"
folder.mkdir(exist_ok=True)
views = (("both-bays",(-90,250,252),(79,-309,146),6.75),
                               ("sink-step",(175,-110,122),(39,-309,147),1.79),
                               ("bed-side-end",(548,-71,184),(351,-309,182),1.35))
if B3 or SAME_VIEWS:
    views = (views[0], ("sweep-from-bed",(200,100,176),(27,-307,151),2.90),
             ("sheet-return",(106,-140,126),(11,-306,141),1.14))
if B4:
    views = (("wall-and-shoe",(39,70,181),(29,-307,151),2.36),
             ("formed-liner",(39,70,181),(29,-307,151),2.36),
             ("clock-return",(-32,-136,148),(88,-308,172),1.24))
if A1:
    scene.render.resolution_x,scene.render.resolution_y=1440,650
    scene.cycles.samples=16
    panels={"part_00200","part_00199","part_00198"}
    assert panels.issubset(o.name for o in scene.objects)
    front=((-43,135,157),(-24,-307,132),3.35)
    views=(("assembled",*front),("panels-only",*front),
           ("curved-junction",(173,-65,199),(69,-307,169),1.36))
for name,eye,target,width in views:
    if B4:
        for ob in scene.objects:
            if ob.type == "MESH":
                ob.hide_render = name == "formed-liner" and ob.name != NAME
    if A1:
        for ob in scene.objects:
            if ob.type == "MESH":
                ob.hide_render = name == "panels-only" and ob.name not in panels
    cam.location=cm(eye)
    cam.rotation_euler=(cm(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    camera.ortho_scale=width
    scene.render.filepath=str(folder/(name+".png"))
    bpy.ops.render.render(write_still=True)

