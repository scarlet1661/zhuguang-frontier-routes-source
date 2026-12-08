"""Create/reopen one private mother-rock mesh and a fixed two-scale material."""
import hashlib,json,os,sys
from pathlib import Path
import unreal as u
L=Path(os.environ['WF561_LAB']);H=L/'Automation/Work/Release382Assets';E=L/'Automation/Evidence/RockMaterial578'
phase=os.environ['WF561_PHASE'];run=os.environ['WF561_RUN'];creating=phase=='create'
assert phase in ('create','reload') and Path(u.Paths.project_dir()).resolve()==H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
sys.path.insert(0,str(L/'Tools/RockMaterial578'))
from material_graph import build
read=lambda p:json.loads(p.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=read(E/'native-input.json');assert r['passed'];F='/Game/World428/RockMaterial578'
lib,edit=u.EditorAssetLibrary,u.MaterialEditingLibrary;tools=u.AssetToolsHelpers.get_asset_tools();sub=u.get_default_object(u.StaticMeshEditorSubsystem)
def save(a):assert lib.save_loaded_asset(a,False)
def load(p):
    a=u.load_asset(p);assert a,p;return a
textures={};texrows=[]
for item in r['textures']:
    src=Path(item['path']);assert sha(src)==item['sha256'];key=item['key'];path=F+'/Textures/'+item['name']
    settings={'Macro':u.TextureCompressionSettings.TC_BC7,'DetailBC':u.TextureCompressionSettings.TC_DEFAULT,
              'DetailN':u.TextureCompressionSettings.TC_NORMALMAP,'DetailORM':u.TextureCompressionSettings.TC_MASKS}
    if creating and not lib.does_asset_exist(path):
        task=u.AssetImportTask();task.filename=str(src);task.destination_path=F+'/Textures';task.destination_name=item['name'];task.automated=True
        tools.import_asset_tasks([task]);a=load(path)
        props=dict(srgb=key=='DetailBC',compression_no_alpha=key!='Macro',compression_settings=settings[key],flip_green_channel=False,
                   address_x=u.TextureAddress.TA_CLAMP if key=='Macro' else u.TextureAddress.TA_WRAP,
                   address_y=u.TextureAddress.TA_CLAMP if key=='Macro' else u.TextureAddress.TA_WRAP)
        for k,v in props.items():a.set_editor_property(k,v)
        save(a)
    a=load(path)
    assert a.srgb==(key=='DetailBC') and a.compression_settings==settings[key] and not a.flip_green_channel
    assert a.compression_no_alpha==(key!='Macro')
    textures[key]=a;texrows.append(dict(key=key,path=path,srgb=a.srgb,compression=str(a.compression_settings),alphaKept=not a.compression_no_alpha))
recipe=read(Path(r['recipe']));assert sha(Path(r['recipe']))==r['recipeSHA256']
if creating and not lib.does_asset_exist(r['parent']):
    assert not lib.does_asset_exist(r['parent']) and not lib.does_asset_exist(r['instance'])
    m=tools.create_asset('M_W14_RockTwoScale',F+'/Materials',u.Material,u.MaterialFactoryNew())
    graph=build(m,recipe,textures);save(m)
    mi=tools.create_asset('MI_W14_RockPhoto',F+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    edit.set_material_instance_parent(mi,m);edit.update_material_instance(mi);save(mi)
m,mi=load(r['parent']),load(r['instance']);assert mi.parent==m
nodes={}
def walk(n):
    if n is None or n.get_path_name() in nodes:return
    nodes[n.get_path_name()]=n
    for c in edit.get_inputs_for_material_expression(m,n):walk(c)
for prop in (u.MaterialProperty.MP_BASE_COLOR,u.MaterialProperty.MP_NORMAL,u.MaterialProperty.MP_ROUGHNESS,u.MaterialProperty.MP_METALLIC,u.MaterialProperty.MP_AMBIENT_OCCLUSION):
    n=edit.get_material_property_input_node(m,prop);assert n;walk(n)
samples=[n for n in nodes.values() if isinstance(n,u.MaterialExpressionTextureSample)]
assert len(samples)==7 and {n.texture for n in samples}==set(textures.values())
assert m.get_editor_property('blend_mode')==u.BlendMode.BLEND_OPAQUE and not m.get_editor_property('two_sided') and m.get_editor_property('tangent_space_normal')
assert not edit.get_material_property_input_node(m,u.MaterialProperty.MP_WORLD_POSITION_OFFSET)
assert not edit.get_material_property_input_node(m,u.MaterialProperty.MP_EMISSIVE_COLOR)
item=r['part'];path=item['candidate'];src=Path(item['source']);assert sha(src)==item['sourceSHA'];cut=load(r['sharedCut'])
if creating:
    assert not lib.does_asset_exist(path)
    opt=u.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
    for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,import_uniform_scale=1.,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():opt.static_mesh_import_data.set_editor_property(k,v)
    task=u.AssetImportTask();task.filename=str(src);task.destination_path=F+'/Meshes';task.destination_name='SM_W14_MotherRock';task.automated=True;task.options=opt;task.factory=u.FbxFactory()
    tools.import_asset_tasks([task]);mesh=load(path);mesh.set_editor_property('allow_cpu_access',True)
    mesh.set_material(0,mi);mesh.set_material(1,cut);sub.remove_collisions(mesh)
    mesh.set_editor_property('distance_field_self_shadow_bias',500.)
    bs=sub.get_lod_build_settings(mesh,0);bs.use_full_precision_u_vs=True;sub.set_lod_build_settings(mesh,0,bs)
    mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);save(mesh)
mesh=load(path);slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
assert slots==item['slots'] and mesh.get_material(0)==mi and mesh.get_material(1)==cut
bs=sub.get_lod_build_settings(mesh,0)
assert bs.use_full_precision_u_vs and not bs.recompute_normals and bs.recompute_tangents
assert mesh.get_num_lods()==1 and mesh.get_num_sections(0)==2 and sub.get_num_uv_channels(mesh,0)==1
assert mesh.get_editor_property('distance_field_self_shadow_bias')==500. and not mesh.get_editor_property('nanite_settings').enabled
assert mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom');assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
sections=[]
for section in range(2):
    vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,section)
    sections.append(dict(slot=section,vertices=[[v.x,v.y,v.z] for v in vs],indices=list(ix),normals=[[v.x,v.y,v.z] for v in ns],uv=[[v.x,v.y] for v in uv]))
assert sum(len(s['indices'])//3 for s in sections)==9920
result=dict(passed=True,phase=phase,parts=[dict(asset=path,triangles=9920,slots=slots,sections=sections)],
            textures=texrows,graphNodes=len(nodes),textureSamples=len(samples),fullPrecisionUV=True,
            importedNormals=True,computedTangents=True,noSimpleCollision=True,complexQueryUnchangedByExactGeometry=True,
            installed=False,gpuVerified=False)
(E/run/(phase+'.json')).write_bytes((json.dumps(result)+'\n').encode())
