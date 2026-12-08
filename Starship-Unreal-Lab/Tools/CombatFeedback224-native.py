from pathlib import Path
import os,json,traceback,unreal as U
R=Path(U.Paths.project_dir()).resolve();assert os.environ.get('WAYFARER_GP008_FIXED')=='MAIN224'
assert json.loads((R/'gp008-marker.json').read_text())['task']=='MAIN224'
P=json.loads((R/'Input/plan.json').read_text('utf-8'));B='/Game/CombatFeedback224';EA=U.EditorAssetLibrary;AT=U.AssetToolsHelpers.get_asset_tools();ME=U.MaterialEditingLibrary
reload=(R/'import-result.json').exists();phase='reload' if reload else 'import';out=dict(task='MAIN224',phase=phase,checks=[],completed=False,gpu=False,installed=False)
def ck(n,b,d=None):out['checks'].append(dict(name=n,passed=bool(b),detail=d))
def save(a):assert EA.save_loaded_asset(a,False)
try:
 for row in P['textures']:
  key=row['id'];tier=row['tier'];name='T_GP008_'+key+'_'+tier;path=B+'/Textures/'+name
  if not reload:
   t=U.AssetImportTask();t.filename=str(R/'Input'/row['file']);t.destination_path=B+'/Textures';t.destination_name=name;t.automated=True;t.save=False;t.replace_existing=False;AT.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
  tex=U.load_asset(path);assert isinstance(tex,U.Texture2D)
  if not reload:
   tex.set_editor_property('srgb',True);tex.set_editor_property('compression_settings',U.TextureCompressionSettings.TC_BC7)
   tex.set_editor_property('compression_no_alpha',False);tex.set_editor_property('mip_gen_settings',U.TextureMipGenSettings.TMGS_NO_MIPMAPS)
   tex.set_editor_property('address_x',U.TextureAddress.TA_CLAMP);tex.set_editor_property('address_y',U.TextureAddress.TA_CLAMP);save(tex)
  ck(name+' colour alpha compression and isolated atlas filtering',tex.srgb and not tex.compression_no_alpha and tex.compression_settings==U.TextureCompressionSettings.TC_BC7 and tex.mip_gen_settings==U.TextureMipGenSettings.TMGS_NO_MIPMAPS)
  matname='M_GP008_'+key+'_'+tier;mp=B+'/Materials/'+matname
  if not reload:
   mat=AT.create_asset(matname,B+'/Materials',U.Material,U.MaterialFactoryNew());mat.set_editor_property('blend_mode',U.BlendMode.BLEND_ADDITIVE);mat.set_editor_property('shading_model',U.MaterialShadingModel.MSM_UNLIT);mat.set_editor_property('two_sided',True);mat.set_editor_property('disable_depth_test',False)
   def node(c):return ME.create_material_expression(mat,c)
   def connect(a,ch,b,pin):assert ME.connect_material_expressions(a,ch,b,pin)
   uv=node(U.MaterialExpressionTextureCoordinate);uv.set_editor_property('u_tiling',1. if key=='tracer' else .25);uv.set_editor_property('v_tiling',1. if key=='tracer' else .25)
   offset=node(U.MaterialExpressionVectorParameter);offset.set_editor_property('parameter_name','AtlasOffset');offset.set_editor_property('default_value',U.LinearColor(0,0,0,0))
   mask=node(U.MaterialExpressionComponentMask);mask.set_editor_property('r',True);mask.set_editor_property('g',True);connect(offset,'',mask,'')
   add=node(U.MaterialExpressionAdd);connect(uv,'',add,'A');connect(mask,'',add,'B')
   sample=node(U.MaterialExpressionTextureSample);sample.set_editor_property('texture',tex);sample.set_editor_property('sampler_type',U.MaterialSamplerType.SAMPLERTYPE_COLOR);connect(add,'',sample,'')
   tint=node(U.MaterialExpressionVectorParameter);tint.set_editor_property('parameter_name','Tint');tint.set_editor_property('default_value',U.LinearColor(1,1,1,1))
   intensity=node(U.MaterialExpressionScalarParameter);intensity.set_editor_property('parameter_name','Intensity');intensity.set_editor_property('default_value',1.)
   enabled=node(U.MaterialExpressionScalarParameter);enabled.set_editor_property('parameter_name','Enabled');enabled.set_editor_property('default_value',0.)
   rgb=node(U.MaterialExpressionMultiply);gain=node(U.MaterialExpressionMultiply);alpha=node(U.MaterialExpressionMultiply)
   connect(sample,'RGB',rgb,'A');connect(tint,'',rgb,'B');connect(rgb,'',gain,'A');connect(intensity,'',gain,'B');connect(sample,'A',alpha,'A');connect(enabled,'',alpha,'B')
   assert ME.connect_material_property(gain,'',U.MaterialProperty.MP_EMISSIVE_COLOR);assert ME.connect_material_property(alpha,'',U.MaterialProperty.MP_OPACITY)
   ME.recompile_material(mat);save(mat)
  mat=U.load_asset(mp);ck(matname+' additive depth-aware and disabled',mat.get_editor_property('blend_mode')==U.BlendMode.BLEND_ADDITIVE and mat.get_editor_property('shading_model')==U.MaterialShadingModel.MSM_UNLIT and not mat.get_editor_property('disable_depth_test') and ME.get_material_default_scalar_parameter_value(mat,'Enabled')==0.)
 if not reload:
  opt=U.FbxImportUI()
  for k,v in dict(automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False,import_animations=False,mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
  for k,v in dict(combine_meshes=False,auto_generate_collision=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,import_uniform_scale=1.,normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():opt.static_mesh_import_data.set_editor_property(k,v)
  t=U.AssetImportTask();t.filename=str(R/'Input/fbx/SM_GP008_ThrustCone.fbx');t.destination_path=B+'/Meshes';t.destination_name='SM_GP008_ThrustCone';t.automated=True;t.options=opt;t.factory=U.FbxFactory();t.save=False;AT.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
  mesh=U.load_asset(t.imported_object_paths[0]);mesh.set_material(0,U.load_asset(B+'/Materials/M_GP008_thrust_standard'));mesh.set_editor_property('allow_cpu_access',True);save(mesh)
 mesh=U.load_asset(B+'/Meshes/SM_GP008_ThrustCone');bounds=mesh.get_bounds();lo=bounds.origin-bounds.box_extent;hi=bounds.origin+bounds.box_extent
 ck('cone 96 triangles 240cm emission axis no collision',mesh.get_num_triangles(0)==96 and abs(lo.x)<.001 and abs(hi.x-240)<.001 and U.get_default_object(U.StaticMeshEditorSubsystem).get_simple_collision_count(mesh)==0)
 out['completed']=True
except BaseException as ex:out.update(error=str(ex),traceback=traceback.format_exc())
finally:
 out['passed']=out['completed'] and all(c['passed'] for c in out['checks']);(R/(phase+'-result.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf-8')
print('MAIN224 '+phase+' '+str(out['passed']))
if not out['completed']:raise RuntimeError(out.get('error'))
