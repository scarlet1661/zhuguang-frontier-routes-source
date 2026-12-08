"""Import C-prime into an isolated namespace and export both native UV channels."""
import json,os
from pathlib import Path
import unreal as u
lab=Path(os.environ['WF381_LAB']);out=Path(os.environ['WF381_OUT']);phase=os.environ['WF381_PHASE']
pkg=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-OPT-02-model-detail-v1/candidate-p1'
folder='/Game/Struts381';path=folder+'/batch_010_part_01838'
if phase=='create' and not u.EditorAssetLibrary.does_asset_exist(path):
 ui=u.FbxImportUI()
 for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():ui.set_editor_property(k,v)
 for k,v in dict(auto_generate_collision=False,combine_meshes=True,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,generate_lightmap_u_vs=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():ui.static_mesh_import_data.set_editor_property(k,v)
 task=u.AssetImportTask();task.filename=str(pkg/'fbx/batch_010_part_01838.fbx');task.destination_path=folder;task.destination_name='batch_010_part_01838';task.automated=True;task.replace_existing=False;task.options=ui;task.factory=u.FbxFactory()
 u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task]);assert len(task.imported_object_paths)==1 and task.imported_object_paths[0].split('.')[0]==path
mesh=u.load_asset(path);assert mesh
slots=mesh.get_editor_property('static_materials');assert [str(s.material_slot_name) for s in slots]==['mat_0202']
if phase=='create':mesh.set_editor_property('allow_cpu_access',True);u.EditorAssetLibrary.save_loaded_asset(mesh,False)
vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
assert len(ix)==426
body=mesh.get_editor_property('body_setup');agg=body.get_editor_property('agg_geom')
collision={k:len(agg.get_editor_property(k)) for k in ['box_elems','sphere_elems','sphyl_elems','convex_elems']};assert not any(collision.values())
report=dict(phase=phase,passed=True,triangles=len(ix)//3,slots=['mat_0202'],uvChannels='verify-native-export',collision=collision,
 positions=[[v.x,v.y,v.z] for v in vs],indices=list(ix),normals=[[n.x,n.y,n.z] for n in ns],uv0=[[v.x,v.y] for v in uv])
if phase=='reload':
 task=u.AssetExportTask();task.object=mesh;task.filename=str(out/'native-roundtrip.fbx');task.automated=True;task.prompt=False;task.replace_identical=True;task.exporter=u.StaticMeshExporterFBX();task.options=u.FbxExportOption()
 assert u.Exporter.run_asset_export_task(task)
(out/(phase+'.json')).write_text(json.dumps(report,indent=2),'utf8')
