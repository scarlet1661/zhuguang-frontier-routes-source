"""Normalized diffuse transfer, by CPU path tracing. No editing or exposure matching of UE pictures.
Use the actual visible panels inside the cabin and their measured diffuser apertures.
Reject direct fixture intensity fit as a source of truth: the diffuse albedos are bounded estimates.
"""
from pathlib import Path
import sys,math,os,json
import bpy,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from hab1072 import load,read
from surface1030 import transforms,load_meshes
src,m,rows=load()
base=src.parent.parent
tmp=src.parent/'indirect-study'
tmp.mkdir(exist_ok=True)
d=load_meshes(base.with_name('K01Interior1030'))
for s in ['cookmap','cookmap2','utensil']:
    for it in read(base/(s+'-M02R2-H07R2-C02/geometry.json'))['items']:
        if it.get('visible') and it.get('lod0Indices'):
            d[it['queryId']]=(transforms(it),np.array(it['lod0Indices']).reshape(-1,3))
scene=bpy.data.scenes.new('Indoor transfer')
scene.render.engine='CYCLES'
scene.cycles.samples=16
scene.cycles.max_bounces=6
scene.cycles.device='CPU'
scene.cycles.diffuse_bounces=5
scene.cycles.use_denoising=False
scene.cycles.use_adaptive_sampling=False
scene.cycles.use_light_tree=True
scene.render.threads_mode='FIXED'
scene.render.threads=min(4,max(1,(os.cpu_count() or 4)//4))
scene.render.resolution_x,scene.render.resolution_y=384,216
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Black hangar')
scene.world.color=(0,0,0)
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0.
scene.render.image_settings.file_format='OPEN_EXR'
scene.render.image_settings.color_mode='RGB'
scene.render.image_settings.color_depth='32'
scene.render.film_transparent=False
materials={}
def albedo(name):
    if name in ('mat_0027','mat_0230','graphite','Touch1045','Tread1037','Seal1038'):return .079
    if name in ('Twill1036','Deck1036','mat_0233','Anodic1036','mat_0032','Walk1045','mat_0081'):return .23
    if name in ('Ivory1036','Coat1035','Percale1041','Frost1037','Reeded1065','mat_0232'):return .62
    if name in ('Satin1033','Basin1032','mat_0238'):return .29
    return .42
def matte(k):
    a=albedo(k)
    if a not in materials:
        mat=bpy.data.materials.new('Diffuse %.3f'%a)
        mat.use_nodes=True
        nt=mat.node_tree
        nt.nodes.clear()
        bsdf=nt.nodes.new('ShaderNodeBsdfDiffuse')
        bsdf.inputs[0].default_value=(a,a,a,1)
        nt.links.new(bsdf.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
        materials[a]=mat
    return materials[a]
def geo(n,g,mat):
    ob=bpy.data.objects.new(n,g)
    scene.collection.objects.link(ob)
    ob.data.materials.clear()
    ob.data.materials.append(matte(mat))
    return ob
for name,r in rows.items():
    o=bpy.data.objects[name]
    if not o.data.polygons:continue
    ob=geo(name,o.data.copy(),r['finish'])
    ob.matrix_world=o.matrix_world
    ob.location*=.01
    ob.scale*=.01
# The measured tables do not include all parts of the outer pressure liner.
# Use the exact surrounding solid from the edit file when it is not in the mesh table.
surround=set()
for ob in bpy.context.scene.objects:
    code=ob.name.partition(' | ')[0]
    if ob.type!='MESH' or code in m['retire'] or not code.startswith('part_') or code in d:continue
    bounds=[ob.matrix_world@Vector(q) for q in ob.bound_box]
    if min(p.z for p in bounds)>309. or min(p.x for p in bounds)>610. or max(p.x for p in bounds)<-265.:continue
    shell=geo(ob.name,ob.data.copy(),ob.data.materials[0].name if ob.data.materials else 'stock')
    shell.matrix_world=ob.matrix_world
    shell.location*=.01
    shell.scale*=.01
    surround.add(code)
assert {'part_02259','part_02239','part_02343'} <= (surround|set(d))
for k,(v,ix) in d.items():
    if k in m['retire'] or not k.startswith('part_'):continue
    if np.any(v.min(0)>[610,390,305]) or np.any(v.max(0)<[-253,-390,-5]):continue
    g=bpy.data.meshes.new(k)
    g.from_pydata((v*[.01,-.01,.01]).tolist(),[],ix.tolist())
    g.update()
    geo(k,g,'stock')
def xyz(p):return Vector((p[0]*.01,-p[1]*.01,p[2]*.01))
def lamp(p,d,wh,rate):
    l=bpy.data.lights.new('Softbox','AREA')
    l.shape='RECTANGLE';l.size=wh[0]/100;l.size_y=wh[1]/100
    # Only ratios will be compared, not candelas or absolute luminance.
    l.energy=rate*10.
    node=bpy.data.objects.new('Aperture',l)
    node.location=xyz(p)
    node.rotation_euler=xyz(d).to_track_quat('-Z','Y').to_euler()
    scene.collection.objects.link(node)
for x in [50,300]:
    for y in [-62,62]:lamp([x,y,248.95],[0,0,-1],[130.8,6.3],1.3)
lamp([0,253,256.3],[0,0,-1],[152.8,10.8],1.54)
lamp([204.5,283.5,173.4],[0,-.54,-1],[104,7.1],.98)
lamp([-65,-224,153.7],[0,-.22,-1],[119,6.3],1.46)
lamp([100,-140,252.36],[0,0,-1],[7,7],1.45)
lamp([113.65,-289,121.6],[0,.35,-1],[9,7],.45)
camera=bpy.data.cameras.new('Witness')
camera.sensor_fit='HORIZONTAL'
camera.clip_start=.004
ob=bpy.data.objects.new('Witness',camera)
scene.collection.objects.link(ob)
scene.camera=ob
targets={
    'entry-context':([0,164,162],[0,249,250],70),
    'pocket-port':([-90,270,224],[-118,308,274.5],30),
    'aft-throat':([214,176,34],[209.4,158.15,26.3],40),
    'dining':([125,42,160],[226,255,120],74),
    'galley':([26,-9,158],[-184,-614,53],77)}
summary={}
for key,(eye,aim,fov) in targets.items():
    ob.location=xyz(eye)
    ob.rotation_euler=(xyz(aim)-ob.location).to_track_quat('-Z','Y').to_euler()
    camera.angle_x=math.radians(fov)
    f=tmp/(key+'.exr')
    scene.render.filepath=str(f)
    try:
        bpy.ops.render.render(scene=scene.name,write_still=True)
        frame=bpy.data.images.load(str(f))
        pix=np.empty(384*216*4,dtype=np.float32)
        frame.pixels.foreach_get(pix)
        bpy.data.images.remove(frame)
        lum=pix.reshape(216,384,4)[::-1,:,:3]@np.array([.2126,.7152,.0722])
        assert np.isfinite(lum).all() and float(lum.mean())>0.
        grid=lum.reshape(9,24,16,24).mean(axis=(1,3))
        summary[key]=dict(eye=eye,target=aim,hfov=fov,mean=float(lum.mean()),
            tileMeans=np.round(grid,5).tolist(),q10_50_90=np.percentile(lum,[10,50,90]).round(6).tolist())
    finally:f.unlink(missing_ok=True)
(tmp/'path-transfer.json').write_text(json.dumps(dict(model=m['modelSHA256'],samples=scene.cycles.samples,
    engine='Cycles CPU',purpose='relative gradients; estimated matte albedos, no actual UE shader, no emissive or display calibration',
    actors=len(scene.objects),addedStock=len(surround),views=summary),indent=1))
print('TRANSFER',len(scene.objects),{k:round(v['mean'],5) for k,v in summary.items()})
