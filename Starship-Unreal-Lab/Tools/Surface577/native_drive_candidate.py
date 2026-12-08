"""Isolated engine import; only seven new private assets may be saved."""
import json, os, hashlib
from pathlib import Path
import unreal as u

L=Path(os.environ['WF577_LAB']);H=L/'Automation/Work/Release382Assets'
E=L/'Automation/Evidence/Surface577/drive-material';O=Path(os.environ['WF577_OUTPUT'])
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-drive-material-p3'
F='/Game/Wayfarer/Inspection577/K01DriveMaterials'
phase=os.environ['WF577_PHASE'];assert phase in ('create','reload')
assert Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
read=lambda p:json.loads(p.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
cpu=read(E/'cpu.json');assert cpu['passed'] and sha(P/'SHA256SUMS.txt')==cpu['package']['sha256']
b=read(P/'binding.json');lib=u.EditorAssetLibrary;edit=u.MaterialEditingLibrary
tools=u.AssetToolsHelpers.get_asset_tools();sub=u.get_default_object(u.StaticMeshEditorSubsystem)
parent=u.load_asset(b['parent']);assert isinstance(parent,u.Material)
assert not edit.get_material_property_input_node(parent,u.MaterialProperty.MP_NORMAL)
assert not edit.get_material_property_input_node(parent,u.MaterialProperty.MP_EMISSIVE_COLOR)

if phase=='create':
    recovering=O.name in ('native-r2','native-r3')
    assert recovering or not lib.does_directory_exist(F)
    for name,row in b['textures'].items():
        assert sha(P/row['file'])==row['sha256']
        if recovering:
            assert isinstance(u.load_asset(F+'/Textures/'+name),u.Texture2D)
            continue
        t=u.AssetImportTask();t.filename=str(P/row['file']);t.destination_path=F+'/Textures';t.destination_name=name;t.automated=True
        tools.import_asset_tasks([t]);texture=u.load_asset(F+'/Textures/'+name);assert isinstance(texture,u.Texture2D)
        texture.set_editor_property('srgb',name.endswith('_BC'))
        texture.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_DEFAULT if name.endswith('_BC') else u.TextureCompressionSettings.TC_MASKS)
        texture.set_editor_property('compression_no_alpha',True)
        assert lib.save_loaded_asset(texture,False)
    for name in b['privateInstances']:
        if O.name=='native-r3':
            assert isinstance(u.load_asset(F+'/Materials/'+name),u.MaterialInstanceConstant)
            continue
        mi=tools.create_asset(name,F+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        edit.set_material_instance_parent(mi,parent)
        for param,suffix in (('BaseColor','BC'),('ORM','ORM')):
            value=u.load_asset(F+'/Textures/T_K01Drive_'+suffix)
            # UE 5.8 MaterialEditingLibrary.cpp:1507-1515 leaves bResult false.
            # Verify the actual assigned value instead of trusting that return.
            edit.set_material_instance_texture_parameter_value(mi,param,value)
            assert edit.get_material_instance_texture_parameter_value(mi,param)==value
        for param in ('MetallicScale','RoughnessScale'):
            edit.set_material_instance_scalar_parameter_value(mi,param,1.)
            assert edit.get_material_instance_scalar_parameter_value(mi,param)==1.
        edit.update_material_instance(mi);assert lib.save_loaded_asset(mi,False)
    for pid,row in b['parts'].items():
        assert sha(P/row['fbx'])==row['fbxSha256']
        old=u.load_asset(row['rollback']['nativeAsset']);assert isinstance(old,u.StaticMesh)
        opt=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
        for k,v in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,import_uniform_scale=1.,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():opt.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=str(P/row['fbx']);t.destination_path=F+'/Meshes';t.destination_name=pid;t.automated=True;t.options=opt;t.factory=u.FbxFactory()
        tools.import_asset_tasks([t]);mesh=u.load_asset(F+'/Meshes/'+pid);assert isinstance(mesh,u.StaticMesh)
        mesh.set_editor_property('allow_cpu_access',True)
        assert [str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]==[s['slot'] for s in row['slots']]
        for slot in row['slots']:mesh.set_material(slot['index'],u.load_asset(F+'/Materials/'+slot['privateInstance']))
        sub.remove_collisions(mesh)
        mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',old.get_editor_property('body_setup').get_editor_property('collision_trace_flag'))
        settings=sub.get_lod_build_settings(mesh,0);settings.use_full_precision_u_vs=sub.get_lod_build_settings(old,0).use_full_precision_u_vs
        sub.set_lod_build_settings(mesh,0,settings);assert lib.save_loaded_asset(mesh,False)

textures={};instances={};meshes={}
for name,row in b['textures'].items():
    t=u.load_asset(F+'/Textures/'+name);bc=name.endswith('_BC')
    assert t.srgb==bc and t.compression_settings==(u.TextureCompressionSettings.TC_DEFAULT if bc else u.TextureCompressionSettings.TC_MASKS)
    assert t.blueprint_get_size_x()==t.blueprint_get_size_y()==1024
    textures[name]=dict(path=t.get_path_name(),srgb=t.srgb,compression=str(t.compression_settings),size=[1024,1024])
for name in b['privateInstances']:
    m=u.load_asset(F+'/Materials/'+name);assert m.parent==parent
    tex={k:edit.get_material_instance_texture_parameter_value(m,k).get_path_name() for k in ('BaseColor','ORM')}
    assert tex=={k:F+'/Textures/T_K01Drive_'+s+'.T_K01Drive_'+s for k,s in (('BaseColor','BC'),('ORM','ORM'))}
    assert all(edit.get_material_instance_scalar_parameter_value(m,k)==1 for k in ('MetallicScale','RoughnessScale'))
    instances[name]=dict(path=m.get_path_name(),parent=parent.get_path_name(),textures=tex,metallicScale=1,roughnessScale=1)
for pid,row in b['parts'].items():
    mesh=u.load_asset(F+'/Meshes/'+pid);sections=[]
    for i in range(mesh.get_num_sections(0)):
        vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
        sections.append(dict(slot=i,positions=[[v.x,v.y,v.z] for v in vs],indices=list(ix),normals=[[v.x,v.y,v.z] for v in ns],uv0=[[v.x,v.y] for v in uv]))
    slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert slots==[s['slot'] for s in row['slots']]
    mats=[mesh.get_material(i).get_path_name() for i in range(3)]
    assert mats==[F+'/Materials/'+s['privateInstance']+'.'+s['privateInstance'] for s in row['slots']]
    assert sum(len(s['indices'])//3 for s in sections)==1728 and sub.get_num_uv_channels(mesh,0)==2
    body=mesh.get_editor_property('body_setup');agg=body.get_editor_property('agg_geom')
    collision={k:len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems')}
    assert not any(collision.values())
    settings=sub.get_lod_build_settings(mesh,0);assert not settings.recompute_normals and settings.recompute_tangents
    meshes[pid]=dict(path=mesh.get_path_name(),slots=slots,materials=mats,triangles=1728,uvChannels=2,
        fullPrecisionUV=bool(settings.use_full_precision_u_vs),collision=collision,sections=sections)
result=dict(passed=True,phase=phase,meshes=meshes,textures=textures,instances=instances,installed=False,gpuVerified=False)
(O/(phase+'.json')).write_bytes((json.dumps(result,indent=2)+'\n').encode())
