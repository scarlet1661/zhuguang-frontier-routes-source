"""Fixed B3 import/reopen in an isolated NullRHI project, never production."""
from pathlib import Path
import os,json,traceback,unreal as U
R=Path(U.Paths.project_dir()).resolve();assert os.environ.get('WAYFARER_UI227_FIXED')=='MAIN227'
assert json.loads((R/'ui227-marker.json').read_text())['task']=='MAIN227'
assert '-nullrhi' in U.SystemLibrary.get_command_line().lower()
P=json.loads((R/'Input/plan.json').read_text('utf-8'));B='/Game/Wayfarer/Runtime/FreightArt132'
EA=U.EditorAssetLibrary;AT=U.AssetToolsHelpers.get_asset_tools();SM=U.get_default_object(U.StaticMeshEditorSubsystem)
reload=(R/'import-result.json').exists();phase='reload' if reload else 'import';out=dict(task='MAIN227',phase=phase,checks=[],gpu=False,installed=False)
def arr(v):return [v.x,v.y,v.z]
def ck(n,b,d=None):out['checks'].append(dict(name=n,passed=bool(b),detail=d))
try:
 for s in P['signs']:
  name=s['name'];path=B+'/Signs/'+name
  if not reload:
   opt=U.FbxImportUI()
   for k,v in dict(automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False,import_animations=False,mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
   for k,v in dict(combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=True,normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,import_uniform_scale=1.).items():opt.static_mesh_import_data.set_editor_property(k,v)
   assert not EA.does_asset_exist(path),'Candidate imports must start fresh'
   t=U.AssetImportTask();t.filename=str(R/'Input'/s['fbx']);t.destination_path=B+'/Signs';t.destination_name=name;t.automated=True;t.save=False;t.replace_existing=False;t.options=opt;t.factory=U.FbxFactory();AT.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
  m=U.load_asset(path);assert isinstance(m,U.StaticMesh)
  names=[str(x.get_editor_property('imported_material_slot_name')) for x in m.static_materials]
  if not reload:
   # Set the complete struct array: MAIN138 showed set_material alone losing slot bindings.
   slots=list(m.static_materials)
   for i,n in enumerate(names):
    assert n in s['slots'];mat=U.load_asset(B+'/Materials/'+n);assert isinstance(mat,U.MaterialInstanceConstant),n
    slots[i].set_editor_property('material_interface',mat)
   m.set_editor_property('static_materials',slots);m.set_editor_property('allow_cpu_access',True)
   ns=m.get_editor_property('nanite_settings');ns.set_editor_property('enabled',False);m.set_editor_property('nanite_settings',ns)
   assert EA.save_loaded_asset(m,False)
  ck(name+' material slots and bindings',names==s['slots'] and all(m.get_material(i).get_path_name().split('.')[-1]==n for i,n in enumerate(names)),names)
  bounds=m.get_bounds();bb=[arr(bounds.origin-bounds.box_extent),arr(bounds.origin+bounds.box_extent)]
  err=max(abs(a-b) for x,y in zip(bb,[s['boundsMinLocal_ue_cm'],s['boundsMaxLocal_ue_cm']]) for a,b in zip(x,y))
  ck(name+' cm bounds triangles no collision no Nanite',err<.01 and m.get_num_triangles(0)==s['triangles'] and SM.get_simple_collision_count(m)==0 and not m.get_editor_property('nanite_settings').enabled,dict(errorCm=err,triangles=m.get_num_triangles(0),expected=s['triangles']))
  vertices=[];indices=[];normals=[];sections=[]
  for i,n in enumerate(names):
   v,t,no,uv,ta=U.ProceduralMeshLibrary.get_section_from_static_mesh(m,0,i);off=len(vertices);vertices.extend(arr(x) for x in v);indices.extend(int(x)+off for x in t);normals.extend(arr(x) for x in no);sections.append(dict(material=n,triangles=len(t)//3))
  (R/(phase+'-'+name+'-render.json')).write_text(json.dumps(dict(verticesCm=vertices,triangles=indices,normals=normals,sections=sections)),'utf-8')
 out['passed']=len(out['checks'])==46 and all(x['passed'] for x in out['checks'])
except Exception as ex:out.update(passed=False,error=str(ex),traceback=traceback.format_exc())
(R/(phase+'-result.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf-8')
assert out['passed'],out
