"""Matched clay views of the actual mesh actors and their articulated open poses."""
from pathlib import Path
import json
import math
import bpy
from mathutils import Matrix,Vector

LAB=Path(__file__).resolve().parents[2]
STUDY=LAB/'Automation/Evidence/K01BeddingStudy'
BASE=STUDY/'galley-dining-b'
OUT=BASE/'open-doors/grey'
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.device='CPU';sc.cycles.samples=12;sc.cycles.use_denoising=True
sc.render.resolution_x,sc.render.resolution_y=1000,790;sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Galley studio');sc.world.color=(.35,.35,.35)
colors={'mat_0130':.68,'mat_0131':.65,'mat_0001':.47,'mat_0000':.06,'mat_0031':.21,'mat_0018':.30,
        'mat_0230':.075,'mat_0233':.14,'mat_0002':.40,'mat_0116':.58}
materials={};loaded={}

def clay(key):
    if key in materials:return materials[key]
    m=bpy.data.materials.new('Grey '+key);m.use_nodes=True;tree=m.node_tree
    shader=tree.nodes.get('Principled BSDF');k=colors.get(key,.42)
    shader.inputs['Base Color'].default_value=(k,k,k,1);shader.inputs['Roughness'].default_value=.49
    if key=='OvenGlass':
        glass=tree.nodes.new('ShaderNodeBsdfTransparent');glass.inputs[0].default_value=(.90,.90,.90,1)
        mix=tree.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=.92
        tree.links.new(shader.outputs[0],mix.inputs[1]);tree.links.new(glass.outputs[0],mix.inputs[2])
        tree.links.new(mix.outputs[0],tree.nodes.get('Material Output').inputs[0])
    materials[key]=m
    return m

def load(path,keep):
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        names=[n for n in src.objects if keep(n)]; dst.objects=names[:]
    for n,obj in zip(names,dst.objects,strict=True):
        sc.collection.objects.link(obj);loaded[n]=obj
        obj.matrix_world=Matrix.Scale(.01,4)@obj.matrix_world
        for slot in obj.material_slots:
            name=slot.name.split('.')[0];slot.link='OBJECT';slot.material=clay(name)

spec=json.loads((BASE/'open-doors/model/geometry.json').read_bytes())
load(BASE/'open-doors/model/K01-Galley-operable-doors.blend',lambda n:True)
load(BASE/'finish/model/K01-Galley-Ceramic-and-Spun-Finish.blend',lambda n:True)
load(BASE/'galley/model/K01-Galley-Dining-B.blend',lambda n:n.startswith(('B11 ','B12 ','B13 ')))
sink=STUDY.parent/'K01GalleySinkStudy'
load(sink/'lower-cabinets/unified-worktop/K01-Galley-Unified-Worktop.blend',lambda n:n=='part_00167')
load(sink/'lower-cabinets/inset-a/narrow-reveal/K01-Galley-Inset-A-Narrow.blend',lambda n:n in {'part_00170','part_01334','part_00169'})
load(sink/'fixed-a/fit-r2/K01-Galley-Fixed-Tap-A.blend',lambda n:n in {'part_01331','part_01332','part_01333'})
load(STUDY/'galley-upper-locker-a/K01-Galley-Overhead-A.blend',
     lambda n:n in {'part_00172','part_00173','part_00174','part_00175','part_00176','part_01340','part_01341','part_00177_installed_reference'})
camera=bpy.data.cameras.new('Orthographic lens');camera.type='ORTHO';camera.clip_start=.01
cam=bpy.data.objects.new('Inspection camera',camera);sc.collection.objects.link(cam);sc.camera=cam
lights=[]
for i in range(3):
    data=bpy.data.lights.new('Softbox '+str(i),'AREA');data.shape='DISK'
    o=bpy.data.objects.new(data.name,data);sc.collection.objects.link(o);lights.append(o)

def render(name,focus,offset,width):
    pt=Vector(focus);back=Vector(offset).normalized();cam.location=pt+2.8*width*back
    cam.rotation_euler=(-back).to_track_quat('-Z','Y').to_euler();camera.ortho_scale=width
    for light,where,power,size in zip(lights,[(-.75,-1.6,1.15),(.98,-1.65,.14),(.3,.7,1.43)],
                                     [190,115,50],[1.07,1.26,.64]):
        light.location=pt+width*Vector(where);light.rotation_euler=(pt-light.location).to_track_quat('-Z','Y').to_euler()
        light.data.energy=power*width**2;light.data.size=size*width
    sc.render.filepath=str(OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)

def open_at(fridge,oven):
    for n,owner in spec['objectToActor'].items():
        if owner not in spec['hingesShipCm']:continue
        pivot,axis,end=spec['hingesShipCm'][owner]
        p=Vector((pivot[0],-pivot[1],pivot[2]))*.01
        axis=Vector((axis[0],-axis[1],axis[2]))
        angle=fridge if owner=='part_01335' else oven
        # Reflection at ship-to-Blender Y reverses the sense of all rotations.
        pose=Matrix.Translation(p)@Matrix.Rotation(math.radians(angle),4,axis)@Matrix.Translation(-p)
        loaded[n].matrix_world=pose@Matrix.Scale(.01,4)

def main():
    render('01-closed-front',(-1.25,2.02,1.055),(-.39,-1.75,.25),2.67)
    open_at(88,87)
    render('02-open-front',(-1.25,2.02,1.055),(-.39,-1.75,.25),2.67)
    render('03-fridge-liner-and-door-racks',(-1.705,2.09,.983),(-.65,-2.0,.16),1.63)
    render('04-oven-open-trays',(-1.015,1.912,.53),(.66,-1.65,1.25),1.48)
    visible={'Door F3 insulated inner skin and two dished racks','Door F4 returnable bottle',
             'B02 Insulated leaf, perimeter seal and handle'}
    for name,obj in loaded.items():obj.hide_render=name not in visible
    render('05-isolated-door-bins',(-1.60,1.80,.975),(-1.7,-.72,.23),1.43)

if __name__=='__main__':main()
