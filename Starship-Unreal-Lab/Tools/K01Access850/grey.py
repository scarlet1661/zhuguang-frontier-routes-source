"""Two assembly views per work zone using the exported, isolated-client FBXs."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'K01FacetedShell828'))
from review_model import fbx,tri_data

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
out=LAB/'Automation/Evidence/K01Access850/review'
outer='--outer862' in sys.argv
joins='--joints865' in sys.argv
rim=joins or '--rim864' in sys.argv
heel=rim or '--heel863' in sys.argv
bend=heel or outer or '--bend861' in sys.argv
even=bend or '--even860' in sys.argv
seat=even or '--seat859' in sys.argv
fold=seat or '--fold858' in sys.argv
integral=fold or '--integral857' in sys.argv
glazing=integral or '--glazing856' in sys.argv
retainer=glazing or '--retainer855' in sys.argv
recess=retainer or '--recess854' in sys.argv
flush=recess or '--flush853' in sys.argv
if recess:
    recess_model=HERE.parent/'K01Recess854/model'
    recess_parts=json.loads((recess_model/'manifest.json').read_bytes())['parts']
brow_enabled=flush or '--brow852' in sys.argv
canopy=brow_enabled or '--canopy851' in sys.argv
new_model=HERE.parent/'K01Canopy851/model'
if canopy:
    out=LAB/'Automation/Evidence/K01Canopy851/review'
    new_parts=json.loads((new_model/'manifest.json').read_bytes())['parts']
    if brow_enabled:
        brow=HERE.parent/'K01Brow852/model'
        out=LAB/'Automation/Evidence/K01Brow852/review'
        brow_parts=json.loads((brow/'manifest.json').read_bytes())['parts']
        if flush:
            out=LAB/'Automation/Evidence'/('K01Recess854' if recess else 'K01Flush853')/'review'
if retainer:
    case='K01Joints865' if joins else 'K01Rim864' if rim else 'K01Heel863' if heel else 'K01Outer862' if outer else 'K01Bend861' if bend else 'K01Even860' if even else 'K01Seat859' if seat else 'K01Fold858' if fold else 'K01Integral857' if integral else 'K01Glazing856' if glazing else 'K01Retainer855'
    retainer_model=HERE.parent/case/'model'
    out=LAB/'Automation/Evidence'/case/'review'
out.mkdir(parents=True,exist_ok=True)
meta=json.loads((HERE/'model/manifest.json').read_bytes())
rows={r['id']:r for r in json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['parts']}
def material(name,v):
    m=bpy.data.materials.new(name);m.diffuse_color=(v,v,v,1)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(v,v,v,1);bs.inputs['Roughness'].default_value=.56
    return m
palette=[material('Shell',.31),material('Fold',.40),material('Inset',.17),material('Glazing proxy',.08)]
def add(key,raw,origin,zone):
    if canopy and zone=='stair':
        return
    if canopy and zone=='wind':
        full=next((k for k in new_parts if k==key or k.endswith('_'+key)),None)
        if full:
            source_dir=new_model
            if '--glazing851' in sys.argv and key in ('part_01821','part_01823'):
                source_dir=new_model.parent/'glass'
            raw=fbx.batch_models(source_dir/new_parts[full]['fbx'],{full})[full]
        if brow_enabled:
            full=next((k for k in brow_parts if k==key or k.endswith('_'+key)),None)
            if full:raw=fbx.batch_models(brow/brow_parts[full]['fbx'],{full})[full]
            if flush and key=='SM_K01_ForwardShell829':
                raw=fbx.batch_models(HERE.parent/'K01Flush853/model'/(key+'.fbx'),{key})[key]
            if recess:
                full=next((k for k in recess_parts if k==key or k.endswith('_'+key)),None)
                if full:raw=fbx.batch_models(recess_model/recess_parts[full]['fbx'],{full})[full]
            if retainer and key=='SM_K01_ForwardShell829':
                raw=fbx.batch_models(retainer_model/(key+'.fbx'),{key})[key]
    faces,idx=tri_data(raw)
    mesh=bpy.data.meshes.new(key)
    xyz=raw['V']+np.asarray(origin)*[.01,-.01,.01]
    mesh.from_pydata(xyz.tolist(),[],faces.tolist());mesh.update()
    for m in palette:mesh.materials.append(m)
    slots=np.repeat(raw['mat'],raw['sizes']-2)
    if zone=='stair':
        mapping=[2 if s=='mat_0034' else 1 if s in ('mat_0032','mat_0033') else 0 for s in raw['slots']]
    else:
        mapping=[3 if key in ('part_01821','part_01822','part_01823') else 2 if s in ('K01_WindowSeal','K01_Graphite') else 1 if s=='K01_PressFrame' else 0 for s in raw['slots']]
    mesh.polygons.foreach_set('material_index',np.array(mapping,dtype=np.int32)[slots])
    if raw['N'] is not None:
        mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
        mesh.normals_split_custom_set(raw['N'][idx].reshape(-1,3).tolist())
    obj=bpy.data.objects.new(key,mesh);scene.collection.objects.link(obj);obj['zone']=zone

stockdir=LAB/'SourceData/FBX'
stairs={k for k,r in rows.items() if 'BoardingCassette' in r['sourcePath'] and r['kind']=='visual' and r['fbx']=='batch_002.fbx'}
for k,v in fbx.batch_models(stockdir/'batch_002.fbx',stairs).items():
    key='batch_002_'+k
    if key in meta['parts']:
        v=fbx.batch_models(HERE/'model'/meta['parts'][key]['fbx'],{key})[key]
    add(k,v,rows[k]['origin'],'stair')
wind=json.loads((HERE.parent/'K01Windshield831/model/manifest.json').read_bytes())
hide=set(wind['hideVisualIds'])
for batch,ids in [('batch_010',range(1821,1824)),('batch_013',range(2452,2467))]:
    keys={f'part_{n:05}' for n in ids}-hide
    for k,v in fbx.batch_models(stockdir/(batch+'.fbx'),keys).items():
        add(k,v,rows[k]['origin'],'wind')
if recess:
    for batch, keys in [('batch_010', {'part_01838','part_01839','part_02241','part_02242'}), ('batch_011', {'part_02244'})]:
        for k,v in fbx.batch_models(stockdir/(batch+'.fbx'),keys).items():
            add(k,v,rows[k]['origin'],'wind')
key='SM_K01_ForwardShell829'
add(key,fbx.batch_models(HERE/'model'/(key+'.fbx'),{key})[key],[0,0,0],'wind')
for key in ['part_02484']:
    r=json.loads((HERE.parent/'K01Boarding845/model/manifest.json').read_bytes())['parts'][key]
    add(key,fbx.batch_models(HERE.parent/'K01Boarding845/model'/r['fbx'],{key})[key],rows[key]['origin'],'wind')

cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));scene.collection.objects.link(cam);scene.camera=cam
cam.data.type='ORTHO'
scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.13,.14,.15,1)
lights=[]
for i,(power,size) in enumerate([(780,4.8),(420,3.5),(630,4)]):
    data=bpy.data.lights.new(str(i),'AREA');data.energy=power;data.shape='DISK';data.size=size
    lamp=bpy.data.objects.new(str(i),data);scene.collection.objects.link(lamp);lights.append(lamp)
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=6;scene.cycles.use_denoising=True
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=760,436,100
for name,zone,aim,axis,scale in [
    ('stair-side','stair',(1.32,-4.78,-.34),(.48,-1,.42),6.55),
    ('stair-detail','stair',(2.18,-4.88,-.75),(.65,-.85,.63),2.8),
    ('wind-side','wind',(8.23,-2.63,1.8),(.33,-1,.49),5.3),
    ('wind-fore','wind',(8.83,-1.6,1.75),(.86,-.7,.46),6.2)]:
    if canopy and zone!='wind': continue
    target=Vector(aim)
    for o in scene.objects:
        if o.type=='MESH':o.hide_render=o['zone']!=zone
    for lamp,offset in zip(lights,[(1.0,-3.5,6),(-4,-2,2),(2,4,5)]):
        lamp.location=target+Vector(offset);lamp.rotation_euler=(target-lamp.location).to_track_quat('-Z','Y').to_euler()
    cam.location=target+Vector(axis).normalized()*30
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
    scene.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
