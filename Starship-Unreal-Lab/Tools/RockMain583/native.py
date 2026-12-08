"""MAIN583: three isolated assets; reuse the accepted MAIN578 material graph."""
import os,json,hashlib
from pathlib import Path
import unreal as u
L=Path(os.environ['WF561_LAB']);H=L/'Automation/Work/Release382Assets';E=L/'Automation/Evidence/RockMain583'
phase=os.environ['WF561_PHASE'];creating=phase=='create';run=os.environ['WF561_RUN']
assert phase in ('create','reload') and Path(u.Paths.project_dir()).resolve()==H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
read=lambda p:json.loads(p.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=read(E/'package-review.json');P=Path(r['package']);assert sha(P/'SHA256SUMS.txt')==r['sha256sums']
recipe=read(P/'data/instance-recipe.json');F='/Game/World428/RockMain583'
lib,edit=u.EditorAssetLibrary,u.MaterialEditingLibrary;tools=u.AssetToolsHelpers.get_asset_tools();sub=u.get_default_object(u.StaticMeshEditorSubsystem)
def load(p):
 a=u.load_asset(p);assert a,p;return a
def save(a):assert lib.save_loaded_asset(a,False)
parent=load('/Game/World428/RockMaterial578/Materials/M_W14_RockTwoScale')
texpath=F+'/Textures/T_W13_RockMain583_Macro_M';mipath=F+'/Materials/MI_W13_RockMain583_Photo';meshpath=F+'/Meshes/SM_W04_Mine_RockMain'
if creating:
 assert not any(lib.does_asset_exist(x) for x in (mipath,meshpath))
 if os.environ.get('WF561_RESUME_TEXTURE')=='1':
  assert lib.does_asset_exist(texpath);tex=load(texpath)
 else:
  assert not lib.does_asset_exist(texpath)
  t=u.AssetImportTask();t.filename=str(P/'textures/T_W13_RockMain583_Macro_M.png');t.destination_path=F+'/Textures';t.destination_name='T_W13_RockMain583_Macro_M';t.automated=True
  tools.import_asset_tasks([t]);tex=load(texpath)
  for k,v in dict(srgb=False,compression_settings=u.TextureCompressionSettings.TC_BC7,compression_no_alpha=False,address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,flip_green_channel=False).items():tex.set_editor_property(k,v)
  save(tex)
 mi=tools.create_asset('MI_W13_RockMain583_Photo',F+'/Materials',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew());edit.set_material_instance_parent(mi,parent)
 # UE 5.8 MaterialEditingLibrary setters always return false; validate the
 # actual values through the independent getters below and after reopen.
 for key,value in recipe['scalarOverrides'].items():edit.set_material_instance_scalar_parameter_value(mi,key,value)
 edit.set_material_instance_texture_parameter_value(mi,'Macro',tex)
 edit.update_material_instance(mi);save(mi)
 opt=u.FbxImportUI()
 for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
 for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,import_uniform_scale=1.,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=True,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():opt.static_mesh_import_data.set_editor_property(k,v)
 t=u.AssetImportTask();t.filename=str(P/'fbx/SM_W04_Mine_RockMain.fbx');t.destination_path=F+'/Meshes';t.destination_name='SM_W04_Mine_RockMain';t.automated=True;t.options=opt;t.factory=u.FbxFactory();tools.import_asset_tasks([t])
 mesh=load(meshpath);mesh.set_editor_property('allow_cpu_access',True);mesh.set_material(0,mi);sub.remove_collisions(mesh)
 # Preserve the existing visual mesh's shadow and query settings exactly.
 old=load('/Game/World428/Finish568/Meshes/SM_W04_Mine_RockMain')
 mesh.set_editor_property('distance_field_self_shadow_bias',old.get_editor_property('distance_field_self_shadow_bias'))
 bs=sub.get_lod_build_settings(mesh,0);bs.use_full_precision_u_vs=True;sub.set_lod_build_settings(mesh,0,bs)
 mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',old.get_editor_property('body_setup').get_editor_property('collision_trace_flag'));save(mesh)
tex,mi,mesh=load(texpath),load(mipath),load(meshpath)
assert mi.parent==parent and mesh.get_material(0)==mi
assert not tex.srgb and tex.compression_settings==u.TextureCompressionSettings.TC_BC7 and not tex.compression_no_alpha and tex.address_x==u.TextureAddress.TA_CLAMP and tex.address_y==u.TextureAddress.TA_CLAMP
scalars={k:edit.get_material_instance_scalar_parameter_value(mi,k) for k in recipe['scalarOverrides']|recipe['scalarsKeptAtParentDefault']}
assert all(abs(scalars[k]-v)<1e-4 for k,v in (recipe['scalarsKeptAtParentDefault']|recipe['scalarOverrides']).items())
assert edit.get_material_instance_texture_parameter_value(mi,'Macro')==tex
for key,suffix in [('DetailBC','BC'),('DetailN','N'),('DetailORM','ORM')]:assert edit.get_material_instance_texture_parameter_value(mi,key)==load('/Game/World428/RockMaterial578/Textures/T_W14_RockPhoto_'+suffix)
slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials];assert slots==['MI_W04_GreyRock']
bs=sub.get_lod_build_settings(mesh,0);assert bs.use_full_precision_u_vs and not bs.recompute_normals and bs.recompute_tangents
assert mesh.get_num_lods()==1 and mesh.get_num_sections(0)==1 and sub.get_num_uv_channels(mesh,0)==1 and not mesh.get_editor_property('nanite_settings').enabled
agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom');assert not any(len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems'))
vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0);assert len(ix)//3==1280
section=dict(slot=0,vertices=[[v.x,v.y,v.z] for v in vs],indices=list(ix),normals=[[v.x,v.y,v.z] for v in ns],uv=[[v.x,v.y] for v in uv])
result=dict(passed=True,phase=phase,parts=[dict(asset=meshpath,triangles=1280,slots=slots,sections=[section])],scalars=scalars,privateAssets=3,reusedParent=True,reusedPhotos=True,fullPrecisionUV=True,importedNormals=True,computedTangents=True,noSimpleCollision=True,installed=False,gpuVerified=False)
(E/run/(phase+'.json')).write_bytes((json.dumps(result)+'\n').encode())
