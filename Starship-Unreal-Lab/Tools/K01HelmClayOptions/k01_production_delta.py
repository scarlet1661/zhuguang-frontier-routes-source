"""Extract only the new native bridge finish and verify the GLB after a clean re-import."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Matrix
from mathutils.kdtree import KDTree
import numpy as np


GEOMETRY={'MESH','CURVE','FONT','SURFACE'}


def file_sha(path):
    with path.open('rb') as handle:return hashlib.file_digest(handle,'sha256').hexdigest()


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')


def matrix(value):
    return [list(row) for row in value]


def plain(value):
    if isinstance(value,(int,float,bool,str)) or value is None:return value
    if isinstance(value,bpy.types.ID):return value.name
    try:return list(value)
    except TypeError:return str(value)


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def get_array(seq,attr,length,dtype):
    a=np.empty(length,dtype=dtype)
    if length:seq.foreach_get(attr,a)
    return a


def native_geometry(mesh):
    h=hashlib.sha256()
    for seq,attr,n,t in [
            (mesh.vertices,'co',len(mesh.vertices)*3,'f4'),(mesh.loops,'vertex_index',len(mesh.loops),'i4'),
            (mesh.polygons,'loop_total',len(mesh.polygons),'i4'),(mesh.polygons,'material_index',len(mesh.polygons),'i4'),
            (mesh.polygons,'use_smooth',len(mesh.polygons),'?'),(mesh.edges,'use_edge_sharp',len(mesh.edges),'?')]:
        h.update(get_array(seq,attr,n,t))
    if mesh.has_custom_normals:h.update(get_array(mesh.corner_normals,'vector',len(mesh.corner_normals)*3,'f4'))
    for uv in mesh.uv_layers:
        h.update(uv.name.encode());h.update(get_array(uv.uv,'vector',len(uv.uv)*2,'f4'))
    return h.hexdigest()


def node_info(mat,image_cache):
    if not mat:return {'name':None}
    tree=mat.node_tree
    info={'name':mat.name,'colour':list(mat.diffuse_color)}
    if not tree:return info
    nodes=[]
    for n in tree.nodes:
        data={'name':n.name,'type':n.bl_idname}
        for prop in ('operation','blend_type','vector_type','voronoi_dimensions','feature','distance','attribute_name'):
            if hasattr(n,prop):data[prop]=plain(getattr(n,prop))
        data['inputs']={s.identifier:plain(s.default_value) for s in n.inputs if hasattr(s,'default_value') and not s.is_linked}
        if hasattr(n,'color_ramp'):
            ramp=n.color_ramp;data['ramp']=[ramp.interpolation,[(x.position,list(x.color)) for x in ramp.elements]]
        if n.type=='TEX_IMAGE' and n.image:
            im=n.image
            if im.name not in image_cache:
                image_cache[im.name]={'file':Path(im.filepath).name,'size':list(im.size),
                    'packedSHA256':hashlib.sha256(im.packed_file.data).hexdigest() if im.packed_file else None}
            data['image']=image_cache[im.name]
        nodes.append(data)
    info['nodes']=sorted(nodes,key=lambda x:x['name'])
    info['links']=sorted((e.from_node.name,e.from_socket.identifier,e.to_node.name,e.to_socket.identifier) for e in tree.links)
    if tree.animation_data:
        info['drivers']=[{'target':c.data_path,'expression':c.driver.expression,
                          'sources':[t.data_path for var in c.driver.variables for t in var.targets]}
                         for c in tree.animation_data.drivers]
    return info


def light_state(obj):
    data=obj.data
    names=('type','shape','area_shape','energy','color','size','size_y','spread','cutoff_distance',
           'use_custom_distance','diffuse_factor','specular_factor','transmission_factor','volume_factor')
    out={k:plain(getattr(data,k)) for k in names if hasattr(data,k)}
    out['worldCm']=matrix(obj.matrix_world)
    out['rayVisibility']={k:bool(getattr(obj,k)) for k in ('visible_camera','visible_glossy','visible_transmission')}
    out['hide_render']=obj.hide_render
    if data.animation_data:
        out['drivers']=[{'target':c.data_path,'expression':c.driver.expression,
                        'sources':[t.data_path for v in c.driver.variables for t in v.targets]}
                        for c in data.animation_data.drivers]
    return out


def read_snapshot():
    graph=bpy.context.evaluated_depsgraph_get();states={};matcache={};imagecache={};lightlinks={}
    for obj in bpy.context.scene.objects:
        if obj.type not in GEOMETRY|{'LIGHT'}:continue
        state={'type':obj.type,'visible':not obj.hide_render}
        if obj.type=='LIGHT':
            state['light']=light_state(obj)
            collection=obj.light_linking.receiver_collection
            state['receiverCollection']=collection.name if collection else None
            if collection and collection.name not in lightlinks:
                lightlinks[collection.name]={item.name:row.light_linking.link_state for item,row in zip(collection.objects,collection.collection_objects)}
            state['linkHash']=digest(lightlinks.get(state['receiverCollection']))
        else:
            e=obj.evaluated_get(graph)
            geo=e.to_mesh()
            if geo is None:continue
            try:
                state['geometry']=native_geometry(geo)
                if obj.type=='MESH' and all(m.type in ('BEVEL','WEIGHTED_NORMAL') for m in obj.modifiers):
                    # These local modifiers depend only on their mesh and settings.
                    # An evaluated ngon's loose tessellation order may vary on load.
                    local_modifiers=[]
                    for mod in obj.modifiers:
                        local_modifiers.append({p.identifier:plain(getattr(mod,p.identifier)) for p in mod.bl_rna.properties
                                                if p.type in ('BOOLEAN','INT','FLOAT','ENUM','STRING') and not p.is_readonly})
                    state['geometry']=digest([native_geometry(obj.data),local_modifiers])
                state['transform']=matrix(e.matrix_world)
                state['slots']=[]
                for slot in e.material_slots:
                    name=slot.material.name if slot.material else None
                    if name not in matcache:matcache[name]=digest(node_info(slot.material,imagecache))
                    state['slots'].append((name,matcache[name]))
            finally:e.to_mesh_clear()
        states[obj.name]=state
    return states,lightlinks


def mesh_stats(mesh,world,scale=1):
    mesh.calc_loop_triangles()
    coords=get_array(mesh.vertices,'co',len(mesh.vertices)*3,'f4').reshape(-1,3).astype(np.float64)
    transform=np.asarray(world)
    p=(coords@transform[:3,:3].T+transform[:3,3])*scale
    f=get_array(mesh.loop_triangles,'vertices',len(mesh.loop_triangles)*3,'i4').reshape(-1,3)
    if not len(f):raise ValueError(f'No triangles in {mesh.name}')
    a=np.linalg.norm(np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]),axis=1)*.5
    slots=[x.name if x else None for x in mesh.materials]
    distribution=Counter();surface_area=Counter()
    for t,area in zip(mesh.loop_triangles,a):
        key=slots[t.material_index] if slots else 'no-material'
        distribution[key]+=1;surface_area[key]+=float(area)
    return {'triangles':len(f),'nondegenerateTriangles':int(np.count_nonzero(a>1e-7)),
            'areaCm2':round(float(a.sum()),5),'boundsCm':np.array([p.min(0),p.max(0)]).tolist(),
            'trianglesPerMaterial':dict(distribution),'areaPerMaterialCm2':dict(surface_area),'uvLayers':[x.name for x in mesh.uv_layers]}


def vertices_cm(mesh,world,scale):
    coords=get_array(mesh.vertices,'co',len(mesh.vertices)*3,'f4').reshape(-1,3)
    transform=np.asarray(world,dtype=np.float64)
    return (coords@transform[:3,:3].T+transform[:3,3])*scale


def deviation(source,target):
    tree=KDTree(len(target))
    for i,p in enumerate(target):tree.insert(p,i)
    tree.balance()
    return max(tree.find(p)[2] for p in source)


def alias(prefix,name):
    human=re.sub('[^a-zA-Z0-9]+','_',name.split('|')[-1]).strip('_')[:25]
    return f'{prefix}_{human}_{hashlib.sha1(name.encode()).hexdigest()[:8]}'


def make_proxy(mat,code,bindings,cache):
    key=mat.name if mat else 'no-material'
    if key in cache:return cache[key]
    pm=bpy.data.materials.new(code);pm.use_nodes=True;pp=next(n for n in pm.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    pm['sourceMaterial']=key
    source=mat.node_tree if mat else None
    p=next((n for n in source.nodes if n.type=='BSDF_PRINCIPLED'),None) if source else None
    info=node_info(mat,{})
    info['exportName']=code
    info['engineBinding']='PBR values in GLB. Rebuild native procedural roughness, contact attribute and normal detail from nodes as required.'
    if p:
        for name in ('Base Color','Metallic','Roughness','Specular IOR Level','Emission Strength','Emission Color'):
            pp.inputs[name].default_value=p.inputs[name].default_value
        for edge in source.links:
            if edge.to_node==p and edge.to_socket.name in ('Base Color','Emission Color') and edge.from_node.type=='TEX_IMAGE':
                tx=pm.node_tree.nodes.new('ShaderNodeTexImage');tx.image=edge.from_node.image
                pm.node_tree.links.new(tx.outputs['Color'],pp.inputs[edge.to_socket.name])
        if source.animation_data and source.animation_data.drivers:
            info['engineBinding']='Bind emissive scalar to ground power. Preserve the packed colour image and its UV mapping.'
    elif source and any(n.type in ('BSDF_TRANSPARENT','BSDF_REFRACTION') for n in source.nodes):
        pp.inputs['Base Color'].default_value=(.82,.92,.93,1);pp.inputs['Alpha'].default_value=.06
        pp.inputs['Roughness'].default_value=.06;pp.inputs['IOR'].default_value=1.51
        info['engineBinding']='Preview transparency only. Use separate front hardcoat and adhesive transmission layer, Fresnel, roughness and IOR from native graph.'
    elif mat:pp.inputs['Base Color'].default_value=mat.diffuse_color
    cache[key]=pm;bindings[key]=info
    return pm


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--before',type=Path,required=True);cli.add_argument('--after',type=Path,required=True)
    cli.add_argument('--out',type=Path,required=True)
    opts=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    out=opts.out.resolve();out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(opts.before.resolve()));before,_=read_snapshot()
    bpy.ops.wm.open_mainfile(filepath=str(opts.after.resolve()));after,links=read_snapshot()
    graph=bpy.context.evaluated_depsgraph_get()
    to_export=[];hide=[];light_edits={};light_collections={};removed=[]
    for name in sorted(before.keys()|after.keys()):
        old=before.get(name);new=after.get(name)
        if old==new:continue
        if new is None:
            if old['visible']:removed.append(name)
            continue
        if old and old['visible'] and not new['visible']:hide.append(name)
        if new['type']=='LIGHT':
            light_edits[name]=dict(new['light'],receiverCollection=new['receiverCollection'])
            if new['receiverCollection']:light_collections[new['receiverCollection']]=links[new['receiverCollection']]
            continue
        if not new['visible']:continue
        reasons=['add'] if not old else [field for field in ('geometry','transform','slots','visible') if new.get(field)!=old.get(field)]
        to_export.append((name,reasons))
    print('Delta compared',len(before),len(after),'export',len(to_export),'hide',len(hide),'lights',len(light_edits),flush=True)
    if not to_export or len(to_export)>len(after)/3:raise ValueError('Unexpected whole-cabin or empty geometry delta')
    coll=bpy.data.collections.new('Geometry for private engine inspection')
    bpy.context.scene.collection.children.link(coll)
    manifest=[];materials={};cache={};export_nodes=[];world_vertices={}
    for name,reasons in to_export:
        obj=bpy.data.objects[name];ev=obj.evaluated_get(graph)
        mesh=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=graph)
        if not mesh.polygons:
            raise ValueError(f'{name} has no evaluated mesh faces')
        code=alias('K01',name)
        tmp=bpy.data.objects.new(code,mesh);coll.objects.link(tmp)
        pose=ev.matrix_world.copy()
        origin=matrix(pose);source_slots=[s.material for s in ev.material_slots]
        mesh.materials.clear()
        for src in source_slots:
            mesh.materials.append(make_proxy(src,alias('M',src.name if src else 'no-material'),materials,cache))
        stats=mesh_stats(mesh,pose)
        world_vertices[code]=vertices_cm(mesh,pose,1)
        # Native units are cm; store node-local vertices AND node translations in
        # metres while preserving the author's pivot, rotation and scale.
        mesh.transform(Matrix.Scale(.01,4));pose.translation*=.01;tmp.matrix_world=pose
        tmp['sourceObject']=name
        tmp['sourceUnit']='cm';export_nodes.append(tmp)
        manifest.append({'sourceObject':name,'sourceType':obj.type,'node':code,'action':'add' if reasons==['add'] else 'replace',
                         'reason':reasons,'sourceParent':obj.parent.name if obj.parent else None,
                         'nativeWorldCm':origin,'materials':[s.name if s else None for s in source_slots],'geometry':stats})
    bpy.ops.object.select_all(action='DESELECT')
    for o in export_nodes:o.select_set(True)
    bpy.context.view_layer.objects.active=export_nodes[0]
    glb=out/'K01-production-delta.glb'
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',use_selection=True,export_extras=True,
                               export_yup=True,export_animations=False,export_cameras=False,export_lights=False,
                               export_tangents=True,export_materials='EXPORT')
    plan={'baseline':str(opts.before.resolve()),'baselineSHA256':file_sha(opts.before),
          'candidate':str(opts.after.resolve()),'candidateSHA256':file_sha(opts.after),
          'glb':glb.name,'glbSHA256':file_sha(glb),'unit':'glTF metres; native centimetres. Native (x,y,z) maps to glTF (x,z,-y) / 100.',
          'geometry':manifest,'hideExisting':hide,'removedFromSource':removed,
          'lights':light_edits,'receiverCollections':light_collections,
          'engineNotes':['GLB contains geometry and static material proxies, including current LCD art. Drive light energy and emissive from the listed ground_power controls inside the engine.',
                         'Area emitters, shadow exclusions, receiver links, bonded glass coatings and procedural finishes require native material/light binding. Physical units and exposure require client calibration.',
                         'Keep existing parent/authoring transform for same-name replacements. Imported GLB nodes already carry hull-root coordinates. Apply either world transform or parent-relative conversion once.']}
    write(out/'replacement.json',plan);write(out/'material-bindings.json',materials)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    loaded={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
    if set(loaded)!={r['node'] for r in manifest}:raise AssertionError('Reopened node identities differ')
    failures=[];result=[]
    for row in manifest:
        ob=loaded[row['node']];old=row['geometry'];new=mesh_stats(ob.data,ob.matrix_world,100)
        bounds=float(np.abs(np.asarray(new['boundsCm'])-old['boundsCm']).max())
        area=abs(new['areaCm2']-old['areaCm2'])
        differentMaterialSections=new['trianglesPerMaterial']!=old['trianglesPerMaterial']
        pivot=float(np.max(np.abs(np.array(ob.matrix_world.translation)*100-np.array(row['nativeWorldCm'])[:3,3])))
        area_delta=area/max(old['areaCm2'],.01)
        material_area_delta=max(abs(v-new['areaPerMaterialCm2'].get(k,0))/max(v,.01) for k,v in old['areaPerMaterialCm2'].items())
        imported=vertices_cm(ob.data,ob.matrix_world,100)
        vertex_distance=max(deviation(world_vertices[row['node']],imported),deviation(imported,world_vertices[row['node']]))
        ok=bool(bounds<.012 and pivot<.012 and area_delta<.0004 and material_area_delta<.0004 and
                vertex_distance<.012 and not differentMaterialSections and new['nondegenerateTriangles']>0)
        result.append({'node':ob.name,'boundsErrorCm':bounds,'pivotErrorCm':pivot,'areaRelativeError':area_delta,
                       'maximumMaterialAreaRelativeError':material_area_delta,'bidirectionalWorldVertexDeviationCm':vertex_distance,
                       'nativeAndGLBTriangles':[old['triangles'],new['triangles']],'reopenedNondegenerateTriangles':new['nondegenerateTriangles'],
                       'materialTrianglesMatch':not differentMaterialSections,'passed':ok})
        if not ok:failures.append(ob.name)
    report={'glbSHA256':file_sha(glb),'nodes':len(result),'nondegenerateTriangles':sum(r['reopenedNondegenerateTriangles'] for r in result),
            'failures':failures,'parts':result}
    write(out/'roundtrip.json',report)
    if failures:raise AssertionError('GLB round trip mismatch: '+str(failures))
    print('Verified private delta',len(result),report['nondegenerateTriangles'],flush=True)


if __name__=='__main__':main()
