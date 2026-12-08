"""CPU views of folded shelf A, in assembled context and as an isolated formed part."""
from pathlib import Path
import sys,json
import bpy
import numpy as np
from mathutils import Vector

study=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy"
out=study/"berth-shelf-fold-a"
bpy.ops.wm.open_mainfile(filepath=str(out/"K01-Berth-Fold-A.blend"))
scene=bpy.context.scene
revision='--correction' in sys.argv
if revision:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import berth_round_lamp_wall_seat as fb
    source=out/'fixture-correction'
    rows=json.loads((source/'geometry.json').read_bytes())['assets']
    for ident in ('part_01410','part_02647','part_02648'):
        row=rows[ident]
        gt=fb.geometry(fb.decode(source/'fbx'/(Path(row['asset']).name+'.fbx'))[0])
        xyz=np.asarray(fb.prop(gt,b'Vertices')).reshape(-1,3)*100+np.array(row['pivot'])*[1.,-1.,1.]
        raw=np.asarray(fb.prop(gt,b'PolygonVertexIndex'))
        idx=np.where(raw<0,-raw-1,raw)
        mesh=bpy.data.meshes.new(ident)
        mesh.from_pydata(xyz.tolist(),[],[idx[f].tolist() for f in fb.split(raw)])
        mesh.update()
        for name in row['slots']:
            mesh.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name))
        obj=bpy.data.objects.new(ident,mesh);scene.collection.objects.link(obj)
context=[]
for blend,names in [
    ("berth-postcard-c/K01-Berth-Postcard-C.blend",["part_00156","part_00157"]),
    ("berth-reading-lamp-c/reference-fit/K01-Berth-Reference-Fit.blend",["part_00158","part_00159","part_01314"]),
    ("bedside-wall-b/K01-Bedside-Continuous-B.blend",["part_00153","part_00152","part_00154"])]:
    with bpy.data.libraries.load(str(study/blend),link=False) as (source,load):
        load.objects=[n for n in names if n in source.objects]
    for obj in load.objects:
        scene.collection.objects.link(obj)
        context.append(obj)
parts=list(scene.objects)
for obj in parts: obj.scale=(.01,)*3
tones={"mat_0020":.35,"mat_0002":.58,"mat_0247":.33,"mat_0246":.20,"mat_0248":.105,
       "mat_0256":.68,"mat_0128":.55,"mat_0035":.13,"mat_0006":.29,"mat_0023":.23,
       "mat_0012":.38,"mat_0021":.53,"label_part_02642":.62}
for mat in bpy.data.materials:
    base=mat.name.split(".")[0]
    value=tones.get(base,.24)
    mat.use_nodes=True
    bs=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if bs is None:
        bs=mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
        target=next((n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL'),None) or mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
        mat.node_tree.links.new(bs.outputs[0],target.inputs[0])
    bs.inputs['Base Color'].default_value=(value,value,value,1)
    bs.inputs['Roughness'].default_value=.53 if base in ('mat_0002','mat_0248') else .70
    bs.inputs['Metallic'].default_value=.18 if base in ('mat_0002','mat_0247') else 0.
def point(xyz): return Vector((xyz[0]*.01,-xyz[1]*.01,xyz[2]*.01))
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x=780
scene.render.resolution_y=460
scene.render.resolution_percentage=100
scene.render.film_transparent=False
scene.view_settings.view_transform="AgX"
scene.view_settings.exposure=-.15
world=bpy.data.worlds.new("Diffuse grey background")
scene.world=world
world.use_nodes=True
node=next((n for n in world.node_tree.nodes if n.type=='BACKGROUND'),None)
if node is None:
    node=world.node_tree.nodes.new('ShaderNodeBackground')
    out_node=next((n for n in world.node_tree.nodes if n.type=='OUTPUT_WORLD'),None) or world.node_tree.nodes.new('ShaderNodeOutputWorld')
    world.node_tree.links.new(node.outputs[0],out_node.inputs[0])
node.inputs["Color"].default_value=(.13,.15,.16,1.)
node.inputs["Strength"].default_value=.6
def light(name,origin,target,energy,size):
    data=bpy.data.lights.new(name,"AREA")
    data.energy=energy;data.size=size
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.location=point(origin)
    obj.rotation_euler=(point(target)-obj.location).to_track_quat("-Z","Y").to_euler()
light("long softbox",(120,-163,310),(220,-286,172),115,1.6)
light("metal return",(361,-196,240),(289,-278,166),75,.98)
light("rear softbox",(216,-370,235),(218,-284,155),95,1.5)
data=bpy.data.cameras.new("Shelf review");data.type="ORTHO";data.clip_start=.004
cam=bpy.data.objects.new(data.name,data);scene.collection.objects.link(cam);scene.camera=cam
folder=(out/'fixture-correction' if revision else out)/'grey';folder.mkdir(exist_ok=True)
for name,origin,aim,width,mode in [
    ("01-wall-assembly",(167,-53,211),(214,-287,152),2.85,"all"),
    ("02-shelf-only",(115,-128,243),(214,-284,170),2.65,"alone"),
    ("03-fold-transition",(98,-203,210),(183,-291,162),1.28,"edge"),
    ("04-books-and-terminal",(350,-153,256),(288,-282,174),1.28,"alone")]:
    for obj in parts:
        obj.hide_render=(mode!="all" and obj in context) or (mode=="edge" and obj.name not in ("part_00155","part_01311"))
    cam.location=point(origin)
    cam.rotation_euler=(point(aim)-cam.location).to_track_quat("-Z","Y").to_euler()
    data.ortho_scale=width
    scene.render.filepath=str(folder/(name+".png"))
    bpy.ops.render.render(write_still=True)

