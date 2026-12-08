"""Import/reopen only the reviewed mining-worksite private assets, without GPU."""
import hashlib,json,math,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF561_LAB']);H=L/'Automation/Work/Release382Assets';E=L/'Automation/Evidence/Surface577'
phase=os.environ['WF561_PHASE'];creating=phase=='create';F='/Game/World428/Surface577';run=os.environ['WF561_RUN']
assert phase in ('create','reload') and Path(u.Paths.project_dir()).resolve()==H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
read=lambda p:json.loads(p.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=read(E/'main-review.json');assert r['passed']
lib=u.EditorAssetLibrary;edit=u.MaterialEditingLibrary;tools=u.AssetToolsHelpers.get_asset_tools();sub=u.get_default_object(u.StaticMeshEditorSubsystem)
def save(a):assert lib.save_loaded_asset(a,False)
def load(p):
    a=u.load_asset(p);assert a,p;return a
settings={'BaseColor':u.TextureCompressionSettings.TC_DEFAULT,'Normal':u.TextureCompressionSettings.TC_NORMALMAP,'ORM':u.TextureCompressionSettings.TC_MASKS}
textures={}
for item in r['textures']:
    src=Path(item['path']);assert sha(src)==item['sha256'];path=F+'/Textures/'+item['name'];param=item['param']
    if creating and not lib.does_asset_exist(path):
        t=u.AssetImportTask();t.filename=str(src);t.destination_path=F+'/Textures';t.destination_name=item['name'];t.automated=True
        tools.import_asset_tasks([t]);a=load(path)
        for k,v in dict(srgb=param=='BaseColor',compression_no_alpha=True,compression_settings=settings[param],flip_green_channel=False).items():a.set_editor_property(k,v)
        save(a)
    a=load(path);assert a.srgb==(param=='BaseColor') and a.compression_settings==settings[param] and not a.flip_green_channel
    textures[item['name']]=a
materials={}
for name,item in r['materialInstances'].items():
    path=item['path'];parent=load(item['parent']);params={k:(textures[Path(v).stem] if Path(v).stem in textures else load(v)) for k,v in item['textures'].items()}
    if creating and not lib.does_asset_exist(path):
        mi=tools.create_asset(name,F,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());edit.set_material_instance_parent(mi,parent)
        for k,v in params.items():edit.set_material_instance_texture_parameter_value(mi,k,v)
        edit.set_material_instance_vector_parameter_value(mi,'Tint',u.LinearColor(*item['tint'],1))
        for k in ('RoughnessScale','MetallicScale'):edit.set_material_instance_scalar_parameter_value(mi,k,item['scalars'][k])
        edit.update_material_instance(mi);save(mi)
    mi=load(path);assert mi.parent==parent
    for k,v in params.items():assert edit.get_material_instance_texture_parameter_value(mi,k)==v
    materials[path]=mi
for path in r.get('sharedDependencies',[]):materials[path]=load(path)
rows=[]
for item in r['parts']:
    source=Path(item['source']);assert sha(source)==item['sourceSHA'];path=item['candidate']
    if creating and not lib.does_asset_exist(path):
        opt=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
        for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,import_uniform_scale=1.0,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():opt.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=str(source);t.destination_path=F+'/Meshes';t.destination_name=item['name'];t.automated=True;t.options=opt;t.factory=u.FbxFactory()
        tools.import_asset_tasks([t]);mesh=load(path);mesh.set_editor_property('allow_cpu_access',True)
        for i,m in enumerate(item['materials']):mesh.set_material(i,materials[m])
        sub.remove_collisions(mesh);save(mesh)
    mesh=load(path)
    # Retain the installed rock's validated self-shadow setting; new geometry
    # still needs normal-lighting acceptance. Do not disable shadows.
    if creating:
        mesh.set_editor_property('distance_field_self_shadow_bias',500.)
        save(mesh)
    assert mesh.get_editor_property('distance_field_self_shadow_bias')==500.
    if item.get('fullPrecisionUV', False):
        bs=sub.get_lod_build_settings(mesh,0)
        if creating and not bs.use_full_precision_u_vs:
            bs.use_full_precision_u_vs=True;sub.set_lod_build_settings(mesh,0,bs);save(mesh)
        assert sub.get_lod_build_settings(mesh,0).use_full_precision_u_vs
    slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert slots==item['slots'] and all(mesh.get_material(i)==materials[m] for i,m in enumerate(item['materials']))
    assert mesh.get_num_lods()==1 and mesh.get_num_sections(0)==len(slots) and sub.get_num_uv_channels(mesh,0)==1
    total=0;sections=[]
    for section in range(len(slots)):
        vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,section)
        total+=len(ix)//3
        sections.append(dict(slot=section,vertices=[[v.x,v.y,v.z] for v in vs],indices=list(ix),
            normals=[[v.x,v.y,v.z] for v in ns],uv=[[v.x,v.y] for v in uv]))
    assert total==item['triangles']
    bb=mesh.get_bounding_box();bounds=[bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z]
    err=max(abs(x-y) for x,y in zip(bounds,item['nativeMin']+item['nativeMax']));assert err<.002
    body=mesh.get_editor_property('body_setup')
    if creating and body.get_editor_property('collision_trace_flag')!=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE:
        body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);save(mesh)
    assert body.get_editor_property('collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
    build=sub.get_lod_build_settings(mesh,0);assert not build.recompute_normals and build.recompute_tangents
    assert not mesh.get_editor_property('nanite_settings').enabled
    rows.append(dict(asset=path,triangles=total,slots=slots,uvChannels=1,noSimpleCollision=True,normalsImported=True,tangentsComputed=True,
                     sections=sections,boundsErrorCm=err))
(E/run/(phase+'.json')).write_bytes((json.dumps(dict(passed=True,phase=phase,parts=rows,installed=False,gpuVerified=False),indent=2)+'\n').encode())
