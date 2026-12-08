"""Sample the source shader graphs in Cycles, in ship centimetres, without lighting.

An eight-centimetre coupon preserves each coating's pore or weave frequency.
Bitmap graphics and published part-specific PBR sets retain their own UVs.
"""
import hashlib
import json
from pathlib import Path
import sys
import bpy
import numpy as np

OUT=Path(sys.argv[-1]).resolve()
WIDTH,TILE=2048,128
slots=json.loads((OUT/'materials-source.json').read_text(encoding='utf8'))
texture_dir=OUT/'textures';texture_dir.mkdir(exist_ok=True)

def image_file(im):
    name='T_'+hashlib.sha1(im.name.encode()).hexdigest()[:10]
    packed=im.packed_file
    if packed:
        data=packed.data
        suffix='.png' if data.startswith(b'\x89PNG') else '.jpg' if data[:2]==b'\xff\xd8' else ''
        if suffix:
            path=texture_dir/(name+suffix)
            if not path.exists() or path.read_bytes()!=data:path.write_bytes(data)
            return path.name
    path=texture_dir/(name+'.png')
    im.filepath_raw=str(path);im.file_format='PNG';im.save()
    return path.name

def copy_input(tree, src, dst):
    if src.is_linked:
        tree.links.new(src.links[0].from_socket,dst)
    else:
        v=src.default_value
        if not isinstance(v,(int,float)):
            try:dst.default_value=v
            except (TypeError, ValueError):dst.default_value=float(v[0])
        else:
            try:dst.default_value=float(v)
            except (TypeError, ValueError):dst.default_value=(v,v,v,1)

def upstream_images(sock):
    nodes=[k.from_node for k in sock.links];seen=set();result=[]
    while nodes:
        node=nodes.pop(0)
        if node.name in seen:continue
        seen.add(node.name)
        if node.type=='TEX_IMAGE' and node.image:result.append(node.image)
        for s in node.inputs:nodes.extend(k.from_node for k in s.links)
    return result

scene=bpy.data.scenes.new('Independent native material coupons');bpy.context.window.scene=scene
scene.render.engine='CYCLES';scene.cycles.samples=1;scene.cycles.device='CPU'
vertices=[];faces=[];source_mats=[];records={};program=[]
for i,(k,slot) in enumerate(slots.items()):
    orig=bpy.data.materials.get(k)
    mat=orig.copy() if orig else bpy.data.materials.new('Unpainted')
    mat.use_nodes=True;tree=mat.node_tree
    p=next((n for n in tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    out=next((n for n in tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None) or tree.nodes.new('ShaderNodeOutputMaterial')
    transparent=any(n.type in ('BSDF_TRANSPARENT','BSDF_REFRACTION') for n in tree.nodes)
    rec={'source':k,'tile':i,'glass':transparent,'metal':p.inputs['Metallic'].default_value if p else 0.,
         'specular':p.inputs['Specular IOR Level'].default_value if p else .25,'ior':p.inputs['IOR'].default_value if p else 1.5,
         'roughness':p.inputs['Roughness'].default_value if p else .2,'emissionStrength':p.inputs['Emission Strength'].default_value if p else 0.,
         'base':list(p.inputs['Base Color'].default_value)[:3] if p else list(mat.diffuse_color)[:3],
         'emit':list(p.inputs['Emission Color'].default_value)[:3] if p else [0.,0.,0.]}
    records[slot['code']]=rec
    if p:
        for key,sname in [('baseMap','Base Color'),('emitMap','Emission Color')]:
            sock=p.inputs[sname];imgs=upstream_images(sock)
            if imgs and (sock.links[0].from_node.type=='TEX_IMAGE' or key=='emitMap'):
                rec[key]=image_file(imgs[0])
        # Actual normal and packed roughness/metal maps on individually UV'd
        # authored equipment, including the cast seat base and throttle overmould.
        for nd in tree.nodes:
            if nd.type=='NORMAL_MAP':
                imgs=upstream_images(nd.inputs['Color'])
                if imgs:rec['normalMapGL']=image_file(imgs[0])
            if nd.type=='TEX_IMAGE' and nd.image and '_ORM' in nd.image.name:rec['ormMap']=image_file(nd.image)
    # Screen laminates transmit; the shell's black ink and narrow glass edge
    # are distinct material slots and remain opaque.
    if k.startswith('Optics | cover laminate') or 'adhesive exit' in k or 'exterior hardcoat' in k:rec['glass']=True
    rec['coated']=bool(p and (any(p.inputs[x].is_linked for x in ['Base Color','Roughness','Normal','Metallic'])))
    source_mats.append(mat)
    c=np.array(slot['representative']);start=len(vertices)
    # Different unconnected swatches may overlap in world coordinates; emission
    # baking is surface-local with no light transport.
    vertices.extend(tuple(c+(x,y,0)) for x,y in [(-4,-4),(4,-4),(4,4),(-4,4)]);faces.append(tuple(range(start,start+4)))
    emitter=tree.nodes.new('ShaderNodeEmission');tree.links.new(emitter.outputs[0],out.inputs['Surface'])
    target=tree.nodes.new('ShaderNodeTexImage')
    program.append((mat,p,emitter,target,rec))
mesh=bpy.data.meshes.new('Material coupon UV atlas');mesh.from_pydata(vertices,[],faces);mesh.update()
obj=bpy.data.objects.new('Material coupons',mesh);scene.collection.objects.link(obj)
for m in source_mats:mesh.materials.append(m)
uv=mesh.uv_layers.new(name='UVMap');atlas=mesh.uv_layers.new(name='BakeAtlas')
for i,poly in enumerate(mesh.polygons):
    poly.material_index=i;x=i%16;y=i//16
    for j,(u,v) in zip(poly.loop_indices,[(0,0),(1,0),(1,1),(0,1)]):
        uv.data[j].uv=(u,v);atlas.data[j].uv=((x+u)/16,1-(y+1-v)/16)
uv.active_render=True;mesh.uv_layers.active=atlas
bpy.context.view_layer.objects.active=obj;obj.select_set(True)
for channel in ('base','ormheight'):
    img=bpy.data.images.new(channel,width=WIDTH,height=WIDTH,alpha=False,float_buffer=True)
    img.colorspace_settings.name='Non-Color'
    for mat,p,em,target,rec in program:
        tree=mat.node_tree;socket=em.inputs['Color']
        for edge in list(socket.links):tree.links.remove(edge)
        if channel=='base':
            if p:copy_input(tree,p.inputs['Base Color'],socket)
            else:socket.default_value=(*rec['base'],1.)
        else:
            pack=tree.nodes.new('ShaderNodeCombineColor')
            if p:
                copy_input(tree,p.inputs['Roughness'],pack.inputs[0])
                copy_input(tree,p.inputs['Metallic'],pack.inputs[1])
            else:pack.inputs[0].default_value=.22
            bump=next((n for n in tree.nodes if n.type=='BUMP' and n.inputs['Height'].is_linked),None)
            if bump:
                copy_input(tree,bump.inputs['Height'],pack.inputs[2])
                rec['bumpCm']=min(.30,max(0.,bump.inputs['Distance'].default_value*bump.inputs['Strength'].default_value))
            tree.links.new(pack.outputs[0],socket)
        target.image=img;tree.nodes.active=target
    bpy.ops.object.bake(type='EMIT',target='IMAGE_TEXTURES',uv_layer='BakeAtlas',margin=0,use_clear=True)
    pixels=np.empty(WIDTH*WIDTH*4,'f4');img.pixels.foreach_get(pixels)
    np.save(OUT/(channel+'.npy'),pixels.reshape(WIDTH,WIDTH,4)[::-1,:,:3])
    print('Baked',channel,flush=True)
(OUT/'material-plan.json').write_text(json.dumps(records,ensure_ascii=False,indent=1),encoding='utf8')
