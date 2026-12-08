"""Thin fixture plus two boarding material assets in the isolated asset host."""
import os,json,math
from pathlib import Path
import unreal as u
L=Path(os.environ['WF483_LAB']);E=Path(os.environ['WF483_OUT']);phase=os.environ['WF483_PHASE'];H=L/'Automation/Work/Release382Assets'
assert Path(u.Paths.project_dir()).resolve()==H.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1';F='/Game/Wayfarer/Inspection483'
tools=u.AssetToolsHelpers.get_asset_tools();lib=u.EditorAssetLibrary;edit=u.MaterialEditingLibrary;editor=u.get_default_object(u.StaticMeshEditorSubsystem)
def save(o):assert lib.save_loaded_asset(o,False)
def expr(mat,cls,**props):
 x=edit.create_material_expression(mat,cls)
 for k,v in props.items():x.set_editor_property(k,v)
 return x
names=['SM_C03_Fixture_PanelThin','SM_C03_AirlockStair','SM_C03_AirlockStair_Lower']
if phase=='create':
 assert not lib.does_asset_exist(F+'/M_C03_Stair')
 for suffix in ('BC','ORM'):
  n='T_C03_Stair_'+suffix;t=u.AssetImportTask();t.filename=str(P/'candidate-p13-boarding-material/textures'/f'{n}.png');t.destination_path=F;t.destination_name=n;t.automated=True
  tools.import_asset_tasks([t]);tex=u.load_asset(F+'/'+n)
  for k,v in dict(srgb=suffix=='BC',compression_settings=u.TextureCompressionSettings.TC_DEFAULT if suffix=='BC' else u.TextureCompressionSettings.TC_MASKS,compression_no_alpha=True,never_stream=False).items():tex.set_editor_property(k,v)
  save(tex)
 mat=tools.create_asset('M_C03_Stair',F,u.Material,u.MaterialFactoryNew())
 for suffix,prop in [('BC',u.MaterialProperty.MP_BASE_COLOR),('ORM',None)]:
  tex=expr(mat,u.MaterialExpressionTextureSampleParameter2D,parameter_name='BaseColor' if suffix=='BC' else 'ORM',texture=u.load_asset(F+'/T_C03_Stair_'+suffix),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR if suffix=='BC' else u.MaterialSamplerType.SAMPLERTYPE_MASKS)
  if suffix=='BC':
   par=expr(mat,u.MaterialExpressionVectorParameter,parameter_name='Tint',default_value=u.LinearColor(1,1,1,1));mul=expr(mat,u.MaterialExpressionMultiply)
   assert edit.connect_material_expressions(tex,'RGB',mul,'A') and edit.connect_material_expressions(par,'RGB',mul,'B') and edit.connect_material_property(mul,'',prop)
  else:
   assert edit.connect_material_property(tex,'R',u.MaterialProperty.MP_AMBIENT_OCCLUSION)
   for channel,param,prop in [('G','RoughnessScale',u.MaterialProperty.MP_ROUGHNESS),('B','MetallicScale',u.MaterialProperty.MP_METALLIC)]:
    par=expr(mat,u.MaterialExpressionScalarParameter,parameter_name=param,default_value=1.);mul=expr(mat,u.MaterialExpressionMultiply)
    assert edit.connect_material_expressions(tex,channel,mul,'A') and edit.connect_material_expressions(par,'',mul,'B') and edit.connect_material_property(mul,'',prop)
 edit.recompile_material(mat);save(mat)
 for slot in ('0028','0003'):
  mi=tools.create_asset('MI_C03_Stair_mat_'+slot,F,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());edit.set_material_instance_parent(mi,mat);save(mi)
 for name in names:
  pack='candidate-p12-airlock-thin' if 'Thin' in name else 'candidate-p13-boarding-material'
  options=u.FbxImportUI()
  for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():options.set_editor_property(k,v)
  for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,normal_generation_method=u.FBXNormalGenerationMethod.MIKK_T_SPACE).items():options.static_mesh_import_data.set_editor_property(k,v)
  t=u.AssetImportTask();t.filename=str(P/pack/'fbx'/f'{name}.fbx');t.destination_path=F;t.destination_name=name;t.automated=True;t.options=options;t.factory=u.FbxFactory();tools.import_asset_tasks([t])
  mesh=u.load_asset(F+'/'+name);mesh.set_editor_property('allow_cpu_access',True)
  if 'Thin' in name:
   mesh.set_material(0,u.load_asset('/Game/Wayfarer/Materials/Instances/MI_mat_0004'));mesh.set_material(1,u.load_asset('/Game/Wayfarer/Inspection482/Fixtures/M_C03_FixtureLens'))
  else:mesh.set_material(0,u.load_asset(F+'/MI_C03_Stair_'+str(mesh.static_materials[0].material_slot_name)))
  save(mesh)
rows={}
for name in names:
 mesh=u.load_asset(F+'/'+name);assert mesh and editor.get_num_uv_channels(mesh,0)==2
 tris=0;points=[]
 for i in range(mesh.get_num_sections(0)):
  vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i);tris+=len(ix)//3
  points.extend((v.x,v.y,v.z) for v in vs);assert all(math.isfinite(x) for v in ns for x in (v.x,v.y,v.z))
 slots=[str(s.material_slot_name) for s in mesh.static_materials]
 if 'Thin' in name:
  assert tris==200 and slots==['mat_0004','C03_FixtureLens']
  bounds=[max(p[j] for p in points)-min(p[j] for p in points) for j in range(3)]
  assert all(abs(x-y)<.01 for x,y in zip(bounds,[16,10,.9]))
 else:
  old=u.load_asset('/Game/Wayfarer/Inspection452/C03P0/'+name);assert slots==[str(s.material_slot_name) for s in old.static_materials]
  ov,oi,on,ou,ot=u.ProceduralMeshLibrary.get_section_from_static_mesh(old,0,0)
  assert tris==len(oi)//3
  # UV seam duplication can change render vertices; compare geometric triangles and imported corner normals.
  def corners(vs,ix,ns):return sorted(tuple(round(x,4) for x in (vs[i].x,vs[i].y,vs[i].z,ns[i].x,ns[i].y,ns[i].z)) for i in ix)
  assert corners(vs,ix,ns)==corners(ov,oi,on),name
 agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom');assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
 rows[name]=dict(triangles=tris,slots=slots,uvChannels=2,noCollision=True)
for suffix in ('BC','ORM'):
 tex=u.load_asset(F+'/T_C03_Stair_'+suffix);assert tex.srgb==(suffix=='BC') and tex.compression_no_alpha
(E/(phase+'.json')).write_bytes(json.dumps(dict(passed=True,meshes=rows,installed=False),indent=2).encode())
