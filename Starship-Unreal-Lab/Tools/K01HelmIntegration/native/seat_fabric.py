"""Bake the four original tailored garment graphs on their named, physical-scale UV."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

out=Path(sys.argv[-1]).resolve()
resolution=1024


def bake():
    import bpy
    mats=[m for m in bpy.data.materials if m.name.startswith('K01 upholstery |')]
    if len(mats)!=4:raise RuntimeError(f'Expected four original tailored fabrics, found {len(mats)}')
    scene=bpy.data.scenes.new('K01 original textile coupons');bpy.context.window.scene=scene
    scene.render.engine='CYCLES';scene.cycles.samples=1;scene.cycles.device='CPU'
    coupons=[];placements=[];verts=[];faces=[]
    for i,source in enumerate(mats):
        mat=source.copy();nodes=mat.node_tree.nodes;links=mat.node_tree.links
        shader=next(x for x in nodes if x.type=='BSDF_PRINCIPLED')
        visibility=next(x for x in nodes if x.type=='MAP_RANGE' and abs(x.inputs['From Min'].default_value-38)<0.001)
        # Capture resolved threads here. The native texture's filtered mip
        # chain attenuates subpixel pitches at the player's actual distance.
        visibility.inputs['To Max'].default_value=visibility.inputs['To Min'].default_value
        emission=nodes.new('ShaderNodeEmission')
        output=next(x for x in nodes if x.type=='OUTPUT_MATERIAL' and x.is_active_output)
        links.new(emission.outputs[0],output.inputs['Surface'])
        target=nodes.new('ShaderNodeTexImage')
        bump=next(x for x in nodes if x.type=='BUMP')
        coupons.append((mat,shader,bump,emission,target))
        sample=next(x.image for x in nodes if x.type=='TEX_IMAGE' and x.image and 'irregular plain weave' in x.image.name)
        placements.append({'source':source.name,'tile':i,'fibres':sample.name,'originalPixels':list(sample.size),
                           'periodCm':11.3,'sheen':shader.inputs['Sheen Weight'].default_value,
                           'bumpCm':bump.inputs['Distance'].default_value*.23*.89})
        verts.extend((i*16+x,y,0) for x,y in ((0,0),(11.3,0),(11.3,11.3),(0,11.3)));faces.append(tuple(range(i*4,i*4+4)))
    mesh=bpy.data.meshes.new('Tailored PBR coupon grid');mesh.from_pydata(verts,[],faces);mesh.update()
    obj=bpy.data.objects.new('Tailored PBR coupon grid',mesh);scene.collection.objects.link(obj)
    cloth=mesh.uv_layers.new(name='Tailored cover cm');target_uv=mesh.uv_layers.new(name='Bake')
    for i,(mat,*_) in enumerate(coupons):
        mesh.materials.append(mat);face=mesh.polygons[i];face.material_index=i
        for j,(u,v) in zip(face.loop_indices,((0,0),(1,0),(1,1),(0,1))):
            cloth.uv[j].vector=(u*(11.3/5.1),v*(11.3/5.1))
            target_uv.uv[j].vector=((i%2+u)/2,1-(i//2+1-v)/2)
    cloth.active_render=True;mesh.uv_layers.active=target_uv
    bpy.context.view_layer.objects.active=obj;obj.select_set(True)
    for channel in ('color','roughness','height'):
        img=bpy.data.images.new('True textile '+channel,width=resolution*2,height=resolution*2,alpha=False,float_buffer=True)
        img.colorspace_settings.name='Non-Color'
        for mat,shader,bump,em,target in coupons:
            inp=bump.inputs['Height'] if channel=='height' else shader.inputs['Roughness' if channel=='roughness' else 'Base Color']
            mat.node_tree.links.new(inp.links[0].from_socket,em.inputs['Color'])
            target.image=img;mat.node_tree.nodes.active=target
        bpy.ops.object.bake(type='EMIT',target='IMAGE_TEXTURES',uv_layer='Bake',margin=0,use_clear=True)
        raw=np.empty(resolution**2*16,'f4');img.pixels.foreach_get(raw)
        np.save(out/f'fabric-{channel}.npy',raw.reshape(resolution*2,resolution*2,4)[::-1,:,:3])
    (out/'seat-fabric-source.json').write_text(json.dumps(placements,indent=1),encoding='utf8')


def encode():
    from PIL import Image
    records=json.loads((out/'seat-fabric-source.json').read_text(encoding='utf8'))
    source={c:np.load(out/f'fabric-{c}.npy',mmap_mode='r') for c in ('color','roughness','height')}
    mapping={}
    for record in records:
        y,x=divmod(record['tile'],2);part=np.s_[y*resolution:(y+1)*resolution,x*resolution:(x+1)*resolution]
        color=source['color'][part];rough=source['roughness'][part][:,:,0]
        height=source['height'][part][:,:,0]
        # The original tile is periodic. Central differences include its
        # neighbour across the origin, rather than treating the seam as an edge.
        scale=record['bumpCm']*resolution/record['periodCm']/2
        dx=(np.roll(height,-1,1)-np.roll(height,1,1))*scale;dy=(np.roll(height,-1,0)-np.roll(height,1,0))*scale
        normal=np.stack((-dx,-dy,np.ones_like(dx)),axis=2);normal/=np.linalg.norm(normal,axis=2,keepdims=True)
        maps={'BaseColor':np.where(color<=.0031308,color*12.92,1.055*np.maximum(color,0)**(1/2.4)-.055),
              'ORM':np.stack((np.ones_like(rough),rough,np.zeros_like(rough)),axis=2),'Normal':normal*.5+.5}
        result={}
        for k,v in maps.items():
            b=np.round(np.clip(v,0,1)*255).astype('uint8')
            if k=='BaseColor' and int(b.max()-b.min())<5:raise ValueError('Fabric color bake is blank')
            if k=='Normal' and np.ptp(b[:,:,0])<3:raise ValueError('Fabric height bake is blank')
            path=out/'textures'/('T_CabinCutCloth_'+k+'_'+hashlib.sha256(b.tobytes()).hexdigest()[:12]+'.png')
            Image.fromarray(b).save(path);result[k]=path.name
        mapping[record['source']]=result
    (out/'seat-fabric-materials.json').write_text(json.dumps(mapping,indent=1),encoding='utf8')


if '--python-exit-code' in sys.argv:bake()
else:encode()
