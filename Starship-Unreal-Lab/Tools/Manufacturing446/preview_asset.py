"""Executed by Unreal NullRHI in the isolated asset host."""
import json,os
from pathlib import Path
import unreal as u
assert 'Release382Assets' in u.Paths.project_dir()
lab=Path(os.environ['WF446_LAB']);out=Path(os.environ['WF446_OUT']);phase=os.environ['WF446_PHASE']
folder='/Game/Wayfarer/Runtime/Manufacturing';path=folder+'/SM_ColdChainComponent';lib=u.EditorAssetLibrary
if phase=='create':
 assert not lib.does_asset_exist(path)
 ui=u.FbxImportUI()
 for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():ui.set_editor_property(k,v)
 for k,v in dict(auto_generate_collision=False,combine_meshes=True,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,generate_lightmap_u_vs=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():ui.static_mesh_import_data.set_editor_property(k,v)
 t=u.AssetImportTask();t.filename=str(lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-16-module-manufacturing-v1/candidate-preview-p0/fbx/SM_ColdChainComponent.fbx');t.destination_path=folder;t.destination_name='SM_ColdChainComponent';t.automated=True;t.options=ui;t.factory=u.FbxFactory()
 u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]);assert len(t.imported_object_paths)==1
 mesh=u.load_asset(path);mat=u.load_asset('/Game/Wayfarer/Materials/Instances/MI_mat_0028');assert mesh and mat
 mesh.set_material(0,mat);mesh.set_editor_property('allow_cpu_access',True);assert lib.save_loaded_asset(mesh,False)
mesh=u.load_asset(path);assert mesh
assert [str(s.material_slot_name) for s in mesh.get_editor_property('static_materials')]==['mat_0028']
assert mesh.get_material(0).get_path_name()=='/Game/Wayfarer/Materials/Instances/MI_mat_0028.MI_mat_0028'
vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0);assert len(ix)==1492*3
bounds=[[min(getattr(v,a) for v in vs) for a in ('x','y','z')],[max(getattr(v,a) for v in vs) for a in ('x','y','z')]]
assert max(abs(a-b) for a,b in zip(bounds[0],[-81,-42,-50]))<.01 and max(abs(a-b) for a,b in zip(bounds[1],[81,42,50]))<.01
agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom');collision={k:len(agg.get_editor_property(k)) for k in ('box_elems','sphere_elems','sphyl_elems','convex_elems')};assert not any(collision.values())
report=dict(passed=True,phase=phase,triangles=1492,boundsCm=bounds,material=mesh.get_material(0).get_path_name(),collision=collision,positions=[[v.x,v.y,v.z] for v in vs],indices=list(ix),normals=[[v.x,v.y,v.z] for v in ns],installed=False,gpuVerified=False)
if phase=='reload':
 t=u.AssetExportTask();t.object=mesh;t.filename=str(out/'native-roundtrip.fbx');t.automated=True;t.prompt=False;t.replace_identical=False;t.exporter=u.StaticMeshExporterFBX();t.options=u.FbxExportOption();assert u.Exporter.run_asset_export_task(t)
(out/(phase+'.json')).write_text(json.dumps(report,indent=2),'utf8')
