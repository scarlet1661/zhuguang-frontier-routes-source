"""CPU clay study from the B gallery's actual cumulative meshes, with an inspection-only oven pose."""
from pathlib import Path
import json
import math
import sys
import bpy
from mathutils import Matrix, Vector


LAB=Path(__file__).resolve().parents[2]
STUDY=LAB/'Automation/Evidence/K01BeddingStudy'
GALLEY=STUDY.parent/'K01GalleySinkStudy'
ROOT=STUDY/'galley-dining-b/galley'; OUT=ROOT/'grey'
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=12;sc.cycles.use_denoising=True
sc.render.resolution_x,sc.render.resolution_y=900,680;sc.render.resolution_percentage=100
world=bpy.data.worlds.new('Neutral studio');world.color=(.22,.22,.22);sc.world=world
shades={'mat_0000':.065,'mat_0233':.17,'mat_0018':.34,'mat_0001':.51,'mat_0002':.55,'mat_0131':.73,
        'mat_0031':.235,'mat_0116':.49,'mat_0132':.18,'mat_0130':.49,'OvenGlass':.12}
ref={}


def gray(name):
    k='CLAY_'+name
    if k in bpy.data.materials:return bpy.data.materials[k]
    m=bpy.data.materials.new(k);m.use_nodes=True; tree=m.node_tree;shader=tree.nodes.get('Principled BSDF')
    g=shades.get(name,.38);shader.inputs['Base Color'].default_value=(g,g,g,1);shader.inputs['Roughness'].default_value=.48
    if name=='OvenGlass':
        glass=tree.nodes.new('ShaderNodeBsdfTransparent');glass.inputs[0].default_value=(.88,.88,.88,1)
        mix=tree.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=.92
        tree.links.new(shader.outputs[0],mix.inputs[1]);tree.links.new(glass.outputs[0],mix.inputs[2]);tree.links.new(mix.outputs[0],tree.nodes.get('Material Output').inputs[0])
    return m


def load(file,keep):
    with bpy.data.libraries.load(str(file),link=False) as (src,dst):
        names=[k for k in src.objects if keep(k)];dst.objects=list(names)
    for k,obj in zip(names,dst.objects,strict=True):
        sc.collection.objects.link(obj);ref[k]=obj
        obj.matrix_world=Matrix.Scale(.01,4)@obj.matrix_world
        for slot in obj.material_slots:
            name=slot.name.split('.')[0];slot.link='OBJECT';slot.material=gray(name)


load(ROOT/'model/K01-Galley-Dining-B.blend',lambda k:k.startswith('B') or k in {'part_00162','part_00199'})
load(STUDY/'living-service-wall-b/a1-flush-panels/K01-Living-Service-Wall-A1.blend',lambda k:k=='part_00200')
load(GALLEY/'lower-cabinets/unified-worktop/K01-Galley-Unified-Worktop.blend',lambda k:k=='part_00167')
load(GALLEY/'lower-cabinets/inset-a/narrow-reveal/K01-Galley-Inset-A-Narrow.blend',lambda k:k in {'part_00169','part_00170','part_01334'})
load(GALLEY/'fixed-a/fit-r2/K01-Galley-Fixed-Tap-A.blend',lambda k:k in {'part_01331','part_01332','part_01333'})
load(STUDY/'galley-upper-locker-a/K01-Galley-Overhead-A.blend',lambda k:k in {'part_00172','part_00173','part_00174','part_00175','part_00176','part_01340','part_01341','part_00177_installed_reference'})
sys.path.insert(0,str(Path(__file__).parent))
sys.path.insert(0,str(next(Path(bpy.app.binary_path).parent.glob('*/scripts/addons_core/io_scene_fbx/fbx2json.py')).parent))
from berth_fold_clearance import raw_fbx
installed={row['id']:row for row in json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['parts'] if row['id'] in {'part_00163','part_00164','part_00165','part_00166'}}
for src in {r['fbx'] for r in installed.values()}:
    for k,(points,faces) in raw_fbx(LAB/'SourceData/FBX'/src,installed):
        mesh=bpy.data.meshes.new(k);mesh.from_pydata([(x/100,-y/100,z/100) for x,y,z in points],[],faces);mesh.update()
        o=bpy.data.objects.new(k,mesh);sc.collection.objects.link(o);mesh.materials.append(gray('mat_0233'))

camera=bpy.data.cameras.new('Inspection camera'); camera.type='ORTHO';camera.clip_start=.01
cam=bpy.data.objects.new('Inspection camera',camera);sc.collection.objects.link(cam);sc.camera=cam
lights=[]
for i in range(3):
    source=bpy.data.lights.new('Studio panel '+str(i),'AREA'); source.shape='DISK'
    lamp=bpy.data.objects.new(source.name,source);sc.collection.objects.link(lamp);lights.append(lamp)


def render(label,point,offset,width):
    point=Vector(point);direction=Vector(offset).normalized();cam.location=point+direction*width*2.
    cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();camera.ortho_scale=width
    for lamp,vec,w,size in zip(lights,[(-.7,-1.6,1.6),(1.2,-1.35,.6),(.4,.65,1.62)],[160,65,48],[1.3,.92,.84]):
        lamp.location=point+Vector(vec)*width;lamp.rotation_euler=(point-lamp.location).to_track_quat('-Z','Y').to_euler()
        lamp.data.energy=w*width**2;lamp.data.size=size*width
    sc.render.filepath=str(OUT/(label+'.png'));bpy.ops.render.render(write_still=True)


render('installed-oblique',(-.864,2.31,1.13),(.38,-1.95,.26),3.22)
render('hob-wall-tools',(-.976,2.43,1.255),(.49,-1.64,.17),1.55)
render('fridge-dish-niche',(-1.68,2.08,1.59),(.37,-1.8,.39),1.24)
# The inspector opens only the real oven door; knobs, cabinet fascia and enamel tub stay fixed.
pivot=Vector((0,195.7,21.0)); hinge=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(77),4,'X')@Matrix.Translation(-pivot)
for label in ('B05 Folding oven door, viewing glass and selector fascia','B06 Oven door pull'):
    ob=ref[label]
    for v in ob.data.vertices:
        if label.startswith('B06') or v.co.z<72.54:v.co=hinge@v.co
    ob.data.update()
render('oven-open-study',(-1.03,1.986,.65),(.53,-1.4,.77),1.43)
print('B gallery multiview grey rendering complete',OUT)
