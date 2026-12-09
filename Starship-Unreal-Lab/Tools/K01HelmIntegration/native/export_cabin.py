"""Export editable K-01 source geometry in ship cm, grouped by installable assembly.

No world, other deck, stage, or camera is part of the payload. Raw Blender nodes
remain authoritative; the object table maps every emitted face range back to them.
"""
import collections
import hashlib
import json
import os
import re
import struct
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

OUT = Path(sys.argv[-1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
SCREEN = {'K01 flight | LCD on recessed bonded layer': 'flight',
          'K01 berth | LCD on recessed bonded layer': 'berth',
          'Optics | recessed active matrix | systems': 'systems',
          'Optics | recessed active matrix | nav': 'nav'}
CHANGED_STOCK = {'part_00122','part_00124','part_02241','part_02242','part_00064','part_00069'}
GEOMETRY = {'MESH','FONT','CURVE','SURFACE'}

def code(s):
    return re.sub('[^A-Za-z0-9]+','_',s).strip('_')[:36]+'_'+hashlib.sha1(s.encode()).hexdigest()[:7]

def write(name, data):
    (OUT/name).write_text(json.dumps(data, ensure_ascii=False,indent=1), encoding='utf8')

def classification(o):
    if o.type not in GEOMETRY or o.hide_render or not o.visible_camera:return None
    groups=[c.name for c in o.users_collection]
    if os.environ.get('K01_DETAIL_EXPORT'):
        prefix = os.environ.get('K01_DETAIL_COLLECTION_PREFIX','R7 |')
        return next((g for g in groups if g.startswith(prefix)),None)
    detail=next((g for g in groups if re.match(r'^R[0-9]+ \| ',g)),None)
    if detail:return detail
    if any(c.startswith('Photographic stage') for c in groups):return None
    stock=o.get('source_part') or (o.name if re.fullmatch(r'part_\d+',o.name) else None)
    if stock:
        if stock not in CHANGED_STOCK:return None
        return 'Stock fitting '+stock
    if o.name.startswith(('Transparency | front laminated pane','Side transparency | laminate')):
        return None
    if o.name in SCREEN:return 'Screen '+SCREEN[o.name]
    if o.name.startswith(('Sidewall entry | pressure leaf','Sliding leaves |','Meeting stile | twin-lip compressible seal')):return None
    ignore=('K01 reading lamp |','K01 local LCD exitance |','K01 working lights |','Optics | omit','K01 berth glass |')
    group=next((c for c in groups if not c.startswith(ignore)), 'Scene Collection')
    if group=='Scene Collection':
        if o.name=='Reference rack, pedal shaft and side stations':return 'Instrument rack and side tables'
        if o.name in ('stick','throttle'):return 'Control '+o.name
        return 'Retained cockpit fittings'
    return group

def arr(coll, prop, n, dtype):
    v=np.empty(len(coll)*n,dtype=dtype)
    coll.foreach_get(prop,v)
    return v.reshape(-1,n)

def bounds(x):
    return [x.min(axis=0).round(4).tolist(),x.max(axis=0).round(4).tolist()]

def main():
    source_root=Path(bpy.context.scene.get('k01_source_root',str(Path(bpy.data.filepath).parent)))
    map_source=source_root/'engine/textures/footwell-surfaces.json'
    foot_domains={x['material']:x['domainHullCm'] for x in json.loads(map_source.read_text(encoding='utf8'))['materials']}
    graph=bpy.context.evaluated_depsgraph_get()
    batches=collections.defaultdict(lambda:collections.defaultdict(list))
    slots={}
    objects=[]
    screens={}
    tri_total=0
    for o in bpy.context.scene.objects:
        group=classification(o)
        if not group:continue
        if len(objects)%350==0:print('sources',len(objects),flush=True)
        obj=o.evaluated_get(graph);mesh=obj.to_mesh(preserve_all_data_layers=True,depsgraph=graph)
        try:
            if not len(mesh.polygons):continue
            mesh.calc_loop_triangles()
            xform=np.array(obj.matrix_world,dtype=np.float32)
            pos=arr(mesh.vertices,'co',3,'f4')@xform[:3,:3].T+xform[:3,3]
            vi=arr(mesh.loops,'vertex_index',1,'i4').ravel()
            normal=arr(mesh.corner_normals,'vector',3,'f4')@np.linalg.inv(xform[:3,:3])
            normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1.e-12)
            uv=arr(mesh.uv_layers.active.uv,'vector',2,'f4') if mesh.uv_layers.active else np.zeros((len(vi),2),np.float32)
            tris=arr(mesh.loop_triangles,'loops',3,'i4')
            if np.linalg.det(xform[:3,:3])<0:tris=tris[:,[0,2,1]]
            polygon=arr(mesh.loop_triangles,'polygon_index',1,'i4').ravel()
            materials=arr(mesh.polygons,'material_index',1,'i4').ravel()[polygon]
            record={'object':o.name,'module':group,'sourceParent':o.parent.name if o.parent else None,'nativeBounds':bounds(pos),'triangles':len(tris),'primitiveRanges':[]}
            for slot in np.unique(materials):
                sl=obj.material_slots[int(slot)].material if slot<len(obj.material_slots) else None
                key=str(sl.get('k01_native_reuse') or sl.name) if sl else 'Unpainted'
                if key not in slots:slots[key]={'representative':pos.mean(axis=0).tolist(),'code':'M_'+code(key)}
                selected=tris[materials==slot];loops=selected.reshape(-1);coords=pos[vi[loops]]
                # Dominant-plane ship centimetres for tiled physically-scaled finish,
                # selected per face (per-corner projection would tear smooth bends).
                fp=coords.reshape(-1,3,3);face=np.cross(fp[:,1]-fp[:,0],fp[:,2]-fp[:,0])
                axis=np.repeat(np.argmax(np.abs(face),axis=1),3)
                planar=np.where((axis==2)[:,None],coords[:,[0,1]],np.where((axis==0)[:,None],coords[:,[1,2]],coords[:,[0,2]]))
                # glTF is right handed, metres, Y-up. Flip V only for artist UV.
                v=coords[:,[0,2,1]].copy()*.01; v[:,2]*=-1
                norm=normal[loops][:,[0,2,1]].copy();norm[:,2]*=-1
                base_uv=uv[loops].copy();base_uv[:,1]=1-base_uv[:,1]
                if o.name in SCREEN:
                    corner_map={tuple(np.rint(x).astype('i4')):y for x,y in zip(uv[loops],coords)}
                    if set(corner_map)!={(0,0),(1,0),(1,1),(0,1)}:raise ValueError(f'{o.name}: unrecognised screen parametrisation')
                    screens[SCREEN[o.name]]=[corner_map[p].astype(float).tolist() for p in ((0,0),(1,0),(1,1),(0,1))]
                if key in foot_domains:
                    xmin,xmax,ymin,ymax,_=foot_domains[key]
                    base_uv=np.column_stack(((coords[:,0]-xmin)/(xmax-xmin),(ymax-coords[:,1])/(ymax-ymin)))
                columns=[v,norm,base_uv,planar/8]
                if key.startswith('K01 upholstery |'):
                    tailored=mesh.uv_layers.get('Tailored cover cm')
                    if tailored:
                        coordinates=arr(tailored.uv,'vector',2,'f4')[loops] * (5.1/11.3)
                        coordinates[:,1]=1-coordinates[:,1]
                    elif o.name=='R31 | sun visor | quilted visor panel with bound edge, hinge tube and pull tab':
                        # The one non-seat part trimmed in a seat cloth; it has no seat pattern. Same centimetre
                        # scale on its dominant plane. Remove when R32 replaces R31. Everything else still fails.
                        coordinates=(planar*(5.1/11.3)).astype('f4')
                        coordinates[:,1]=1-coordinates[:,1]
                    else:raise ValueError(f'{o.name}: missing original tailored UVs')
                    columns[2]=coordinates
                    values=[]
                    for name in ('Compressed nap','Cheek return'):
                        attr=mesh.attributes.get(name)
                        values.append(arr(attr.data,'value',1,'f4').ravel()[vi[loops]] if attr else np.zeros(len(loops),'f4'))
                    columns.append(np.column_stack(values))
                row=np.column_stack(columns).astype('<f4')
                block=batches[group][key]
                record['primitiveRanges'].append([key,sum(len(a) for a in block)//3,len(selected)])
                block.append(row)
            tri_total+=len(tris)
            objects.append(record)
        finally: obj.to_mesh_clear()
    # Preserve the texture artwork and the original UV domain of affected screens,
    # labels and trim. Other procedural coatings are evaluated by bake_coatings.
    write('materials-source.json',slots)
    binary=bytearray()
    doc={'asset':{'version':'2.0','generator':'K01 editable cockpit modules'},'scene':0,'scenes':[{'nodes':[]}],
         'nodes':[],'meshes':[],'materials':[{'name':v['code'],'pbrMetallicRoughness':{'metallicFactor':0}} for v in slots.values()],
         'bufferViews':[],'accessors':[]}
    material_index={name:i for i,name in enumerate(slots)}
    def accessor(a,kind,bounds_flag=False):
        a=np.ascontiguousarray(a)
        while len(binary)%4:binary.append(0)
        offset=len(binary); data=a.tobytes();binary.extend(data)
        view=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(data)})
        entry={'bufferView':view,'componentType':5126 if a.dtype.kind=='f' else 5125,'count':len(a),'type':kind}
        if bounds_flag:entry.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
        doc['accessors'].append(entry);return len(doc['accessors'])-1
    modules=[]
    for group,by_slot in sorted(batches.items()):
        tag='SM_'+code(group);parts=[];count=0
        for key,blocks in by_slot.items():
            a=np.concatenate(blocks)
            # Distinct UV seams, corner normals and hard edges survive compaction.
            keys=a.view(dtype=np.dtype((np.void, a.shape[1]*4))).ravel()
            _,first,ix=np.unique(keys,return_index=True,return_inverse=True)
            v=a[first]; ix=ix.reshape(-1).astype('<u4')
            attribs={'POSITION':accessor(v[:,:3],'VEC3',True),'NORMAL':accessor(v[:,3:6],'VEC3'),
                     'TEXCOORD_0':accessor(v[:,6:8],'VEC2'),'TEXCOORD_1':accessor(v[:,8:10],'VEC2')}
            if v.shape[1]==12:attribs['TEXCOORD_2']=accessor(v[:,10:12],'VEC2')
            parts.append({'attributes':attribs,'indices':accessor(ix,'SCALAR'),'material':material_index[key]});count+=len(ix)//3
        idx=len(doc['meshes']);doc['meshes'].append({'name':tag,'primitives':parts})
        doc['nodes'].append({'name':tag,'mesh':idx});doc['scenes'][0]['nodes'].append(idx)
        asset='/Game/K01HelmNative/Meshes/'+tag+'.'+tag
        modules.append({'name':group,'asset':asset,'triangles':count,'role':group[7:] if group.startswith('Screen ') else ''})
    doc['buffers']=[{'byteLength':len(binary)}]
    txt=json.dumps(doc,separators=(',',':')).encode();txt+=b' '*((-len(txt))%4);binary+=b'\0'*((-len(binary))%4)
    with (OUT/'K01-helm.glb').open('wb') as f:
        f.write(struct.pack('<4sII',b'glTF',2,28+len(txt)+len(binary)));f.write(struct.pack('<I4s',len(txt),b'JSON'));f.write(txt)
        f.write(struct.pack('<I4s',len(binary),b'BIN\0'));f.write(binary)
    runtime={'units':'native ship cm; glTF (X,Z,-Y)/100, original K01 actor-relative anchor','modules':modules}
    if any(row['name']=='R7 | Glare shield and demist' for row in modules):
        runtime['retiredLegacyLights']=['light_part_01239']
    write('runtime.json',runtime)
    if not os.environ.get('K01_DETAIL_EXPORT') and set(screens)!=set(SCREEN.values()):raise ValueError(f'Missing screen in source: {list(screens)}')
    if not modules:raise ValueError('No visible cockpit objects selected')
    write('screen-planes.json',screens)
    lights=[]
    for obj in bpy.context.scene.objects:
        if obj.type!='LIGHT' or obj.hide_render:continue
        lamp=obj.data
        position=obj.matrix_world.translation
        direction=obj.matrix_world.to_quaternion() @ Vector((0,0,-1))
        receiver=obj.light_linking.receiver_collection
        lights.append({'name':obj.name,'collection':[c.name for c in obj.users_collection],
                       'nativePositionCm':[position.x,-position.y,position.z],
                       'nativeDirection':[direction.x,-direction.y,direction.z],'type':lamp.type,
                       'rgb':list(lamp.color),'blenderEnergy':lamp.energy,'sizeCm':getattr(lamp,'size',0.0),
                       'sizeYCm':getattr(lamp,'size_y',0.0),'receiverCollection':receiver.name if receiver else None})
    write('source-lights.json',lights)
    write('source-map.json',{'sourceFile':bpy.data.filepath,'sha256':hashlib.file_digest(open(bpy.data.filepath,'rb'),'sha256').hexdigest(),
                            'objects':objects,'triangles':tri_total,'replacedStockGeometry':sorted(CHANGED_STOCK)})
    print('EXPORTED',len(objects),len(modules),tri_total,flush=True)

if __name__=='__main__':main()
