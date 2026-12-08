"""Four isolated assets; preserve the installed five slots and collision policy."""
import json,os,hashlib
from pathlib import Path
import unreal as u
L=Path(os.environ['WF577_LAB']);H=L/'Automation/Work/Release382Assets'
O=L/'Automation/Evidence/Surface577/stern-surface/native'
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-stern-surface-p4'
F='/Game/Wayfarer/Inspection577/K01Stern';phase=os.environ['WF577_PHASE']
assert phase in ('create','reload') and Path(u.Paths.project_dir()).resolve()==H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
read=lambda p:json.loads(p.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
c=read(O.parent/'cpu.json');b=read(P/'binding.json');assert c['passed'] and sha(P/'SHA256SUMS.txt')==c['package']['sha256']
lib=u.EditorAssetLibrary;edit=u.MaterialEditingLibrary;tools=u.AssetToolsHelpers.get_asset_tools();sub=u.get_default_object(u.StaticMeshEditorSubsystem)
parent=u.load_asset('/Game/Exterior408/Materials/M_K01_Surface')
old=u.load_asset('/Game/Wayfarer/Inspection577/K01LargePanels/Meshes/part_02484')
assert isinstance(old,u.StaticMesh) and isinstance(parent,u.Material)
assert not edit.get_material_property_input_node(parent,u.MaterialProperty.MP_NORMAL)
assert not edit.get_material_property_input_node(parent,u.MaterialProperty.MP_EMISSIVE_COLOR)
path=F+'/Meshes/part_02484'
if phase=='create':
    assert not lib.does_directory_exist(F)
    for name,row in b['textures'].items():
        assert sha(P/row['file'])==row['sha256']
        t=u.AssetImportTask();t.filename=str(P/row['file']);t.destination_path=F+'/Textures';t.destination_name=name;t.automated=True
        tools.import_asset_tasks([t]);a=u.load_asset(F+'/Textures/'+name)
        a.set_editor_property('srgb',name.endswith('_BC'));a.set_editor_property('compression_no_alpha',True)
        a.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_DEFAULT if name.endswith('_BC') else u.TextureCompressionSettings.TC_MASKS)
        assert lib.save_loaded_asset(a,False)
    mi=tools.create_asset('MI_K01Stern',F+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(mi,parent)
    for name,suffix in [('BaseColor','BC'),('ORM','ORM')]:
        value=u.load_asset(F+'/Textures/T_K01Stern_'+suffix);edit.set_material_instance_texture_parameter_value(mi,name,value)
        assert edit.get_material_instance_texture_parameter_value(mi,name)==value
    for name in ('RoughnessScale','MetallicScale'):edit.set_material_instance_scalar_parameter_value(mi,name,1.)
    edit.update_material_instance(mi);assert lib.save_loaded_asset(mi,False)
    opt=u.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
    for k,v in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,import_uniform_scale=1.,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():opt.static_mesh_import_data.set_editor_property(k,v)
    t=u.AssetImportTask();t.filename=str(P/b['fbx']);t.destination_path=F+'/Meshes';t.destination_name='part_02484';t.automated=True;t.options=opt;t.factory=u.FbxFactory()
    tools.import_asset_tasks([t]);m=u.load_asset(path);assert isinstance(m,u.StaticMesh)
    assert [str(s.get_editor_property('imported_material_slot_name')) for s in m.static_materials]==c['slots']
    m.set_editor_property('allow_cpu_access',True)
    for i in range(5):m.set_material(i,old.get_material(i))
    m.set_material(5,mi);sub.remove_collisions(m)
    m.get_editor_property('body_setup').set_editor_property('collision_trace_flag',old.get_editor_property('body_setup').get_editor_property('collision_trace_flag'))
    bs=sub.get_lod_build_settings(m,0);bs.use_full_precision_u_vs=sub.get_lod_build_settings(old,0).use_full_precision_u_vs
    sub.set_lod_build_settings(m,0,bs);assert lib.save_loaded_asset(m,False)
m=u.load_asset(path);mi=u.load_asset(F+'/Materials/MI_K01Stern')
assert mi.parent==parent
textures={}
for name,row in b['textures'].items():
    t=u.load_asset(F+'/Textures/'+name);bc=name.endswith('_BC')
    assert t.srgb==bc and t.compression_settings==(u.TextureCompressionSettings.TC_DEFAULT if bc else u.TextureCompressionSettings.TC_MASKS)
    assert t.blueprint_get_size_x()==t.blueprint_get_size_y()==1024
    textures[name]=dict(path=t.get_path_name(),srgb=t.srgb,compression=str(t.compression_settings))
for name,suffix in [('BaseColor','BC'),('ORM','ORM')]:assert edit.get_material_instance_texture_parameter_value(mi,name)==u.load_asset(F+'/Textures/T_K01Stern_'+suffix)
assert all(edit.get_material_instance_scalar_parameter_value(mi,k)==1 for k in ('RoughnessScale','MetallicScale'))
slots=[str(s.get_editor_property('imported_material_slot_name')) for s in m.static_materials]
assert slots==c['slots'] and all(m.get_material(i)==old.get_material(i) for i in range(5)) and m.get_material(5)==mi
sections=[]
for i in range(m.get_num_sections(0)):
    vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(m,0,i)
    sections.append(dict(slot=i,positions=[[v.x,v.y,v.z] for v in vs],indices=list(ix),normals=[[v.x,v.y,v.z] for v in ns],uv0=[[v.x,v.y] for v in uv]))
assert sum(len(s['indices'])//3 for s in sections)==7443 and len(sections[-1]['indices'])//3==160
assert sub.get_num_uv_channels(m,0)==2 and m.get_num_lods()==1
body=m.get_editor_property('body_setup');agg=body.get_editor_property('agg_geom')
collision={k:len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems')};assert not any(collision.values())
assert body.get_editor_property('collision_trace_flag')==old.get_editor_property('body_setup').get_editor_property('collision_trace_flag')
bs=sub.get_lod_build_settings(m,0);assert not bs.recompute_normals and bs.recompute_tangents
out=dict(passed=True,phase=phase,meshes={'part_02484':dict(path=m.get_path_name(),slots=slots,materials=[m.get_material(i).get_path_name() for i in range(6)],
    triangles=7443,uvChannels=2,fullPrecisionUV=bool(bs.use_full_precision_u_vs),collision=collision,sections=sections)},textures=textures,installed=False,gpuVerified=False)
(O/(phase+'.json')).write_bytes((json.dumps(out,indent=2)+'\n').encode())
