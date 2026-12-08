"""Private fixture and chip-delta assets, executed only by guarded NullRHI host."""
import json,os,math
from pathlib import Path
import unreal as u
L=Path(os.environ['WF482_LAB']);E=Path(os.environ['WF482_OUT']);phase=os.environ['WF482_PHASE']
H=L/'Automation/Work/Release382Assets';assert Path(u.Paths.project_dir()).resolve()==H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
F='/Game/Wayfarer/Inspection482';tools=u.AssetToolsHelpers.get_asset_tools();lib=u.EditorAssetLibrary;edit=u.MaterialEditingLibrary
editor=u.get_default_object(u.StaticMeshEditorSubsystem)
spec=json.loads((P/'candidate-p12-cabin-fixtures/data/fixtures.json').read_bytes())['meshes']
def save(x):assert lib.save_loaded_asset(x,False)
def expr(mat,cls,**props):
 x=edit.create_material_expression(mat,cls)
 for k,v in props.items():x.set_editor_property(k,v)
 return x
if phase=='create':
 assert not lib.does_asset_exist(F+'/Fixtures/M_C03_FixtureLens')
 mat=tools.create_asset('M_C03_FixtureLens',F+'/Fixtures',u.Material,u.MaterialFactoryNew())
 tint=expr(mat,u.MaterialExpressionVectorParameter,parameter_name='Tint',default_value=u.LinearColor(1,1,1,1))
 intensity=expr(mat,u.MaterialExpressionScalarParameter,parameter_name='Intensity',default_value=2.)
 mul=expr(mat,u.MaterialExpressionMultiply)
 assert edit.connect_material_expressions(tint,'RGB',mul,'A') and edit.connect_material_expressions(intensity,'',mul,'B')
 assert edit.connect_material_property(mul,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
 assert edit.connect_material_property(tint,'RGB',u.MaterialProperty.MP_BASE_COLOR)
 rough=expr(mat,u.MaterialExpressionConstant,r=.7);assert edit.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
 edit.recompile_material(mat);save(mat)
 for name in spec:
  options=u.FbxImportUI()
  for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():options.set_editor_property(k,v)
  for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,
      normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,normal_generation_method=u.FBXNormalGenerationMethod.MIKK_T_SPACE).items():options.static_mesh_import_data.set_editor_property(k,v)
  t=u.AssetImportTask();t.filename=str(P/'candidate-p12-cabin-fixtures/fbx'/f'{name}.fbx');t.destination_path=F+'/Fixtures';t.destination_name=name;t.automated=True;t.options=options;t.factory=u.FbxFactory()
  tools.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
  mesh=u.load_asset(F+'/Fixtures/'+name);mesh.set_editor_property('allow_cpu_access',True)
  mesh.set_material(0,u.load_asset('/Game/Wayfarer/Materials/Instances/MI_mat_0004'));mesh.set_material(1,mat);save(mesh)
 for suffix in ('BC','ORM'):
  name='T_C03_Exterior_'+suffix;t=u.AssetImportTask();t.filename=str(P/'candidate-p7-exterior-material-r1/textures'/f'{name}.png');t.destination_path=F+'/Wear';t.destination_name=name;t.automated=True
  tools.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
  tex=u.load_asset(F+'/Wear/'+name)
  for k,v in dict(srgb=suffix=='BC',compression_settings=u.TextureCompressionSettings.TC_DEFAULT if suffix=='BC' else u.TextureCompressionSettings.TC_MASKS,
                 compression_no_alpha=True,never_stream=False,virtual_texture_streaming=False,lod_bias=0).items():tex.set_editor_property(k,v)
  save(tex)
 for slot in ('0028','0000','0004','0003'):
  name='MI_C03_Exterior_mat_'+slot
  mi=lib.duplicate_asset('/Game/Wayfarer/Inspection471/C03Exterior/Materials/'+name,F+'/Wear/'+name);assert mi
  edit.set_material_instance_texture_parameter_value(mi,'BaseColor',u.load_asset(F+'/Wear/T_C03_Exterior_BC'))
  edit.set_material_instance_texture_parameter_value(mi,'ORM',u.load_asset(F+'/Wear/T_C03_Exterior_ORM'))
  edit.update_material_instance(mi);save(mi)
rows={}
for name,data in spec.items():
 mesh=u.load_asset(F+'/Fixtures/'+name);assert mesh and editor.get_num_uv_channels(mesh,0)==2
 slots=[str(s.material_slot_name) for s in mesh.static_materials];assert slots==['mat_0004','C03_FixtureLens']
 points=[];count=0
 for section in range(mesh.get_num_sections(0)):
  vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,section);count+=len(ix)//3
  points.extend((v.x,v.y,v.z) for v in vs)
  assert all(math.isfinite(x) for n in ns for x in (n.x,n.y,n.z))
  # One matching author vertex per imported position; catches axis/unit mistakes.
  for v in vs:assert min(sum((a-b)**2 for a,b in zip((v.x,v.y,v.z),p)) for p in data['V'])<.0001
 assert count==200
 agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
 assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
 assert mesh.get_material(1).get_path_name().split('.')[0]==F+'/Fixtures/M_C03_FixtureLens'
 rows[name]=dict(triangles=count,slots=slots,uvChannels=2,axisUnitMaxPositionErrorCm=.01,noCollision=True,
     bounds=[[min(v[j] for v in points) for j in range(3)],[max(v[j] for v in points) for j in range(3)]])
for suffix in ('BC','ORM'):
 t=u.load_asset(F+'/Wear/T_C03_Exterior_'+suffix);assert t.srgb==(suffix=='BC') and t.compression_no_alpha
 assert t.compression_settings==(u.TextureCompressionSettings.TC_DEFAULT if suffix=='BC' else u.TextureCompressionSettings.TC_MASKS)
for slot in ('0028','0000','0004','0003'):
 mi=u.load_asset(F+'/Wear/MI_C03_Exterior_mat_'+slot)
 assert edit.get_material_instance_texture_parameter_value(mi,'Normal').get_path_name().startswith('/Game/Wayfarer/Inspection471/')
 assert edit.get_material_instance_texture_parameter_value(mi,'BaseColor').get_path_name().startswith(F+'/Wear/')
(E/(phase+'.json')).write_text(json.dumps(dict(passed=True,phase=phase,meshes=rows,privateWearInstances=4,normalReused=True,installed=False,gpuVerified=False),indent=2),'utf8')
