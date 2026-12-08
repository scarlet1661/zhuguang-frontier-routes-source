"""Bind accepted texture instances to private copies; no source mesh edits."""
import json,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF482_LAB']);E=Path(os.environ['WF482_OUT'])
H=L/'Automation/Work/Release382Assets';assert Path(u.Paths.project_dir()).resolve()==H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
lib=u.EditorAssetLibrary;editor=u.get_default_object(u.StaticMeshEditorSubsystem);rows={}
for name in ('SM_C03_Hull','SM_C03_CargoDoor_Fore','SM_C03_CargoDoor_Aft'):
 old=u.load_asset('/Game/Wayfarer/Inspection471/C03Exterior/Meshes/'+name)
 path='/Game/Wayfarer/Inspection482/Wear/Meshes/'+name
 assert old
 new=u.load_asset(path) if lib.does_asset_exist(path) else lib.duplicate_asset(old.get_path_name(),path);assert new
 for i,s in enumerate(new.static_materials):
  new.set_material(i,u.load_asset('/Game/Wayfarer/Inspection482/Wear/MI_C03_Exterior_'+str(s.material_slot_name)))
 assert lib.save_loaded_asset(new,False)
 assert [str(s.material_slot_name) for s in new.static_materials]==[str(s.material_slot_name) for s in old.static_materials]
 assert editor.get_num_uv_channels(new,0)==editor.get_num_uv_channels(old,0)==2
 assert new.get_num_sections(0)==old.get_num_sections(0)
 for i in range(old.get_num_sections(0)):
  a=u.ProceduralMeshLibrary.get_section_from_static_mesh(old,0,i);b=u.ProceduralMeshLibrary.get_section_from_static_mesh(new,0,i)
  def values(x):
   vs,indices,ns,uv,ts=x
   return ([(v.x,v.y,v.z) for v in vs],list(indices),[(v.x,v.y,v.z) for v in ns],[(v.x,v.y) for v in uv],[(t.tangent_x.x,t.tangent_x.y,t.tangent_x.z,t.flip_tangent_y) for t in ts])
  assert values(a)==values(b), 'Duplicate changed geometry/normals/UVs'
 rows[name]=dict(source=old.get_path_name(),target=new.get_path_name(),geometryEqual=True,
   materials=[new.get_material(i).get_path_name() for i in range(new.get_num_sections(0))])
(E/'bindings.json').write_bytes(json.dumps(dict(passed=True,meshes=rows,privateCopies=True,sourceUnchanged=True),indent=2).encode())
