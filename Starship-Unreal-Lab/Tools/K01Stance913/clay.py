"""Render both real mesh sets with identical lenses, lights, and fixed ship cameras."""
from pathlib import Path
import json
import math
import re
import sys

import bpy
import numpy as np
from mathutils import Vector,Matrix

sys.path.insert(0,str(Path(__file__).resolve().parent))
import sample as s

dest=s.OUT/'review'
dest.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=10
scene.cycles.use_denoising=True
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Workshop')
scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.28,.33,.38,1)
bg.inputs[1].default_value=.47
origin=np.array([561.,180.,-105.])
flip=np.diag([1.,-1.,1.])
def world(p):return (np.asarray(p)-origin)*[.01,-.01,.01]

def mat(name,rgb,metal=0,rough=.43):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    shader=m.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value=(*rgb,1)
    shader.inputs['Metallic'].default_value=metal
    shader.inputs['Roughness'].default_value=rough
    return m

housing=mat('Main casting',(.48,.50,.51),.48)
bright=mat('Polished pin',(.56,.61,.63),.74,.29)
frame=mat('Gunmetal',(.25,.28,.29),.46)
sole=mat('Ground pad',(.095,.10,.10),.12,.62)
hull=mat('Belly panels',(.32,.34,.34),.20)
control=mat('Centre actuator jacket',(.30,.34,.35),.40)
all_mats=[housing,bright,frame,sole,hull]
def mesh(name,verts,slots,mats):
    # Rigid objects are authored about their original moving pivots.
    pts,ix=np.unique(verts.reshape(-1,3).round(5),axis=0,return_inverse=True)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata((pts*[.01,-.01,.01]).tolist(),[],ix.reshape(-1,3)[:,::-1].tolist())
    mesh.update()
    for m in mats:mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',np.asarray(slots,dtype=np.int32))
    ob=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(ob)
    return ob

assets={}
for tag,groups in [('before',s.baseline()),('after',s.build())]:
    assets[tag]={}
    for k,(t,idx) in groups.items():
        mats=all_mats
        if k=='Brace':mats=[control,bright,control,sole,hull]
        if k.startswith('Door'):mats=[hull,hull,frame,sole,hull]
        assets[tag][k]=mesh(tag+'_'+k,t,idx,mats)
context=[]
for k,t in s.bay.surroundings().items():
    if k not in ('part_02484','part_00726','part_00735'):continue
    o=mesh(k,t,np.zeros(len(t)),[hull])
    o.location=world([0,0,0])
    context.append(o)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,(-163.55-origin[2])*.01))
ground=bpy.context.object
ground.name='Landing floor'
ground.data.materials.append(mat('Deck',(.105,.125,.14),.13,.56))
def face(ob,direction):ob.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()
for pos,power,size in [((2.1,-3,.4),255,2.4),((-2,1,.1),160,2.3),((1,2.8,-.25),120,1.6),((0,-.7,3.2),90,2.2)]:
    d=bpy.data.lights.new('Softbox','AREA')
    d.energy=power;d.shape='DISK';d.size=size
    o=bpy.data.objects.new(d.name,d);scene.collection.objects.link(o)
    o.location=pos;face(o,-Vector(pos))
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
scene.collection.objects.link(cam);scene.camera=cam
cam.data.sensor_fit='HORIZONTAL'
record=json.loads((s.OUT.parent/'K01Carrier912/result.json').read_bytes())
samples=json.loads((Path(record['directory'])/'phase-110.json').read_bytes())['presentationMetrics']['samples']
def configure(view):
    if view in ('front','rear','cycle'):
        row=next(v for v in samples if v['file']==view+'-000.png')
        numbers=lambda key:[float(n[1:]) for n in re.findall(r'=[-+.0-9]+',row[key])]
        x,y,z=numbers('camera')
        pitch,yaw,_=map(math.radians,numbers('rotation'))
        cam.location=world([x,y,z]);cam.data.type='PERSP'
        face(cam,[math.cos(pitch)*math.cos(yaw),-math.cos(pitch)*math.sin(yaw),math.sin(pitch)])
        cam.data.angle=math.radians(row['fov'])
    else:
        at=np.array([563.,180.,-102.]) if view!='stowed' else np.array([561.,180.,-52.])
        pos=at+({'symmetry':[260,0,15],'mounts':[122,130,94],
                  'stowed':[85,140,-120]}[view])
        cam.location=world(pos);face(cam,world(at)-world(pos))
        cam.data.type='ORTHO';cam.data.ortho_scale={'symmetry':1.62,'mounts':1.85,'stowed':1.92}[view]
    # Remove only the hull and doors for the explicitly marked mechanical cutaways.
    cut=view in ('symmetry','mounts')
    for ob in context:ob.hide_render=cut
    ground.hide_render=view=='stowed'
    return cut

def render(tag,view,t,name,w=960,h=540):
    cut=configure(view)
    poses=(s.motion if tag=='after' else s.plate.motion)(t)
    for label,objects in assets.items():
        for k,o in objects.items():
            o.hide_render=(label!=tag or (cut and k.startswith('Door')))
            if label==tag:
                r,p=poses[k]
                m=Matrix((flip@r@flip).tolist()).to_4x4()
                m.translation=Vector(world(p));o.matrix_world=m
    scene.render.resolution_x,scene.render.resolution_y=(800,760) if cut else (w,h)
    scene.render.filepath=str(dest/(name+'.png'))
    bpy.ops.render.render(write_still=True)

def save_editable():
    configure('cycle')
    scene.frame_start=1;scene.frame_end=101
    scene.render.fps=24
    for k,o in assets['before'].items():
        o.hide_render=True;o.hide_set(True)
    for k,o in assets['after'].items():
        o.hide_render=False
        o.rotation_mode='QUATERNION'
    for frame in range(1,102):
        pose=s.motion(1-(frame-1)/100)
        for k,o in assets['after'].items():
            r,p=pose[k]
            quat=Matrix((flip@r@flip).tolist()).to_quaternion()
            quat.make_compatible(o.rotation_quaternion)
            o.location=world(p);o.rotation_quaternion=quat
            o.keyframe_insert(data_path='location',frame=frame)
            o.keyframe_insert(data_path='rotation_quaternion',frame=frame)
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(s.OUT/'balanced-gear.blend'))

if __name__=='__main__' and 'detail' in sys.argv:
    for tag in ('before','after'):render(tag,'symmetry',1,tag+'-symmetry')
    render('after','mounts',1,'after-mounts')
    save_editable()
elif __name__=='__main__':
    for tag in ('before','after'):
        for view in ('front','rear','symmetry'):render(tag,view,1,tag+'-'+view)
    render('after','mounts',1,'after-mounts')
    render('after','stowed',0,'after-closed')
    if 'cycle' in sys.argv:
        for i in range(31):
            render('after','cycle',1-i/30,'cycle-%02d'%i,640,360)
    save_editable()
