"""Offline Cycles study of the actual recessed optic and adjoining P3 ceiling liner."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

folder=Path(bpy.data.filepath).parent
out=folder/'optic-reference'
out.mkdir(exist_ok=True)
source=json.loads((folder/'changes.json').read_bytes())
objects=[r['object'] for r in source['changes'] if r['object'].startswith('H20 | Downlight |')]
parts={name.rsplit(' | ',1)[-1] for name in objects}
fixed={'can','trim ring','lens','glare baffle','flange fixings'}
assert parts in (fixed, fixed|{'moulded optical cover'})
objects.append('H02 | ceiling | liner panel P3 inboard')
samples={}
for name in objects:
    obj=bpy.data.objects[name]
    mesh=obj.data
    mesh.calc_loop_triangles()
    # Model coordinates in centimetres; physically sized Cycles scene in metres.
    samples[name]=([tuple((obj.matrix_world@v.co)*.01) for v in mesh.vertices],
                   [tuple(t.vertices) for t in mesh.loop_triangles])
scene=bpy.data.scenes.new('K01 reclipped fixture reference')
bpy.context.window.scene=scene
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=64
scene.cycles.max_bounces=8
scene.cycles.use_denoising=False
scene.render.threads_mode='FIXED'
scene.render.threads=4
scene.world=bpy.data.worlds.new('Constant diffuse incident field')
scene.world.use_nodes=True
world=scene.world.node_tree.nodes['Background']
world.inputs['Color'].default_value=(.9,.94,1.,1.)
world.inputs['Strength'].default_value=.045
# Neutral comparative BRDFs, not measured on the actual ship or consumer luminaires.
properties={'can':((.08,.085,.086),.68,.43),'trim ring':((.56,.57,.55),.9,.3),
            'glare baffle':((.032,.035,.035),0.,.58),'lens':((.73,.71,.67),0.,.41),
            'flange fixings':((.17,.18,.18),.78,.34),'liner panel P3 inboard':((.50,.47,.42),0.,.55),
            'moulded optical cover':((.965,.97,.95),0.,.18)}
if source.get('flange67'):
    properties['can']=((.44,.45,.42),.73,.36)
for name,(vertices,triangles) in samples.items():
    part=name.split(' | ')[-1]
    mesh=bpy.data.meshes.new(part)
    mesh.from_pydata(vertices,[],triangles)
    mesh.update()
    obj=bpy.data.objects.new(part,mesh)
    scene.collection.objects.link(obj)
    material=bpy.data.materials.new('offline '+part)
    material.use_nodes=True
    node=material.node_tree.nodes['Principled BSDF']
    colour,metal,rough=properties[part]
    node.inputs['Base Color'].default_value=(*colour,1)
    node.inputs['Metallic'].default_value=metal
    node.inputs['Roughness'].default_value=rough
    if part=='moulded optical cover':
        node.inputs['Transmission Weight'].default_value=1.
        node.inputs['IOR'].default_value=1.48
    mesh.materials.append(material)
    if part=='lens':
        emitter=node.inputs['Emission Strength']
        node.inputs['Emission Color'].default_value=(1.,.92,.81,1.)
        # Lambertian disk: axial intensity equals radiance times projected area.
        radiance=1.45/(math.pi*.0368**2*683)
eye=Vector((1,.95,1.68))
aim=Vector((1,1.40,2.54))
cam=bpy.data.cameras.new('Shipping eye 20 degrees')
cam.type='PERSP'
cam.sensor_fit='HORIZONTAL'
cam.angle=math.radians(20)
cam.clip_start=.005
camera=bpy.data.objects.new('player close',cam)
scene.collection.objects.link(camera)
camera.location=eye
camera.rotation_euler=(aim-eye).to_track_quat('-Z','Y').to_euler()
scene.camera=camera
w,h=512,288
scene.render.resolution_x=w
scene.render.resolution_y=h
scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
# Pixel-centre classifications for material statistics. Sample every fourth pixel.
mask={}
for y in range(2,h,4):
    for x in range(2,w,4):
        scale=math.tan(cam.angle/2)
        direction=camera.rotation_euler.to_matrix()@Vector(((2*(x+.5)/w-1)*scale,(2*(y+.5)/h-1)*scale*h/w,-1))
        hit,_,_,_,obj,_=scene.ray_cast(deps,eye,direction.normalized(),distance=4.)
        if hit:
            mask.setdefault(obj.name.split('.')[0],[]).append((y,x))
metrics={}
for mode in ('dark','lit'):
    emitter.default_value=radiance if mode=='lit' else 0.
    scene.render.image_settings.file_format='OPEN_EXR'
    scene.render.image_settings.color_depth='32'
    file=out/'scratch.exr'
    scene.render.filepath=str(file)
    img=None
    try:
        bpy.ops.render.render(write_still=True)
        img=bpy.data.images.load(str(file),check_existing=False)
        pixels=np.empty(w*h*4,dtype='f4')
        img.pixels.foreach_get(pixels)
        lum=pixels.reshape(h,w,4)[:,:,:3]@np.array([.2126,.7152,.0722])
        metrics[mode]={}
        for name,ids in mask.items():
            ys,xs=np.array(ids).T
            values=lum[ys,xs]
            metrics[mode][name]=dict(samples=len(values),median=float(np.median(values)),mean=float(values.mean()))
        if mode=='lit':
            scene.render.image_settings.file_format='PNG'
            scene.render.image_settings.color_depth='8'
            img.save_render(str(out/'fixture.png'),scene=scene)
    finally:
        if img:bpy.data.images.remove(img)
        file.unlink(missing_ok=True)
report=dict(model=source['modelSHA256'],cameraCm=dict(eye=[100,-95,168],aim=[100,-140,254],hfov=20),
            renderer='Cycles CPU',samples=64,bounces=8,radiance=radiance,worldStrength=.045,
            limits='Local geometry only. Neutral comparative surface properties, fixed ambient incident field; not a full-cabin photometric match.',
            readings=metrics)
(out/'comparison.json').write_text(json.dumps(report,indent=1),encoding='utf8')
print('OPTIC REFERENCE',metrics)
