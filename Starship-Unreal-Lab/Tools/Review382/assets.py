"""Create production-namespaced assets inside the isolated asset host only."""
import json,os
from pathlib import Path
import unreal as u
lab=Path(os.environ['WF382_LAB']);out=Path(os.environ['WF382_OUT']);phase=os.environ['WF382_PHASE']
lib=u.EditorAssetLibrary; folder='/Game/Wayfarer/Runtime/CargoLabels'
assert 'Release382Assets' in u.Paths.project_dir()
report={'phase':phase,'passed':False}
original=(lab/'Tools/Review380/assets.py').read_text('utf8')
assert original.count("folder='/Game/Cargo380'")==1
os.environ.update(WF380_SOURCE=str(lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-002-cargo-labels/staging'),WF380_OUT=str(out/'cargo'),WF380_PHASE=phase)
(out/'cargo').mkdir(exist_ok=True)
exec(compile(original.replace("folder='/Game/Cargo380'","folder='/Game/Wayfarer/Runtime/CargoLabels'"),str(lab/'Tools/Review380/assets.py'),'exec'),{})
if phase=='create':
 # Same accepted import/graph recipe, now in its permanent namespace.
 tex=u.load_asset(folder+'/T_CargoLabel_Atlas_BC');tex.set_editor_property('never_stream',True)
 assert lib.save_loaded_asset(tex,False)
 target='/Game/Wayfarer/Meshes/batch_010_part_01838'
 original=u.load_asset(target);assert original
 material=original.get_material(0);assert material.get_name()=='MI_mat_0202'
 settings={'allow_cpu_access':original.get_editor_property('allow_cpu_access'),'nanite_settings':original.get_editor_property('nanite_settings')}
 ui=u.FbxImportUI()
 for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():ui.set_editor_property(k,v)
 for k,v in dict(auto_generate_collision=False,combine_meshes=True,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,generate_lightmap_u_vs=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():ui.static_mesh_import_data.set_editor_property(k,v)
 task=u.AssetImportTask();task.filename=str(lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-OPT-02-model-detail-v1/candidate-p1/fbx/batch_010_part_01838.fbx');task.destination_path='/Game/Wayfarer/Meshes';task.destination_name='batch_010_part_01838';task.automated=True;task.replace_existing=True;task.replace_existing_settings=True;task.options=ui;task.factory=u.FbxFactory()
 u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task]);assert len(task.imported_object_paths)==1
 mesh=u.load_asset(target);mesh.set_material(0,material)
 for k,v in settings.items():mesh.set_editor_property(k,v)
 assert lib.save_loaded_asset(mesh,False)
mesh=u.load_asset('/Game/Wayfarer/Meshes/batch_010_part_01838')
vs,ix,ns,uv,ts=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
assert len(ix)==426,(len(ix),len(vs))
# StaticMeshEditorSubsystem is absent in a commandlet; verify both UV layers
# using the native FBX export instead of treating its sentinel count as data.
task=u.AssetExportTask();task.object=mesh;task.filename=str(out/'native-roundtrip.fbx');task.automated=True;task.prompt=False;task.replace_identical=True;task.exporter=u.StaticMeshExporterFBX();task.options=u.FbxExportOption()
assert u.Exporter.run_asset_export_task(task)
assert [str(s.material_slot_name) for s in mesh.get_editor_property('static_materials')]==['mat_0202']
assert mesh.get_material(0).get_path_name()=='/Game/Wayfarer/Materials/Instances/MI_mat_0202.MI_mat_0202'
agg=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
assert not any(len(agg.get_editor_property(k)) for k in ['box_elems','sphere_elems','sphyl_elems','convex_elems'])
for n in ['P2','P3']:
 m=u.load_asset(folder+'/SM_CargoLabel_'+n);assert m.get_material(0).get_path_name().startswith(folder+'/MI_CargoLabel_Graphic.')
 v,i,_,_,_=u.ProceduralMeshLibrary.get_section_from_static_mesh(m,0,0);assert len(i)==6
tex=u.load_asset(folder+'/T_CargoLabel_Atlas_BC')
assert tex.get_editor_property('srgb') and tex.get_editor_property('never_stream') and tex.get_editor_property('mip_gen_settings')==u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE
assert u.load_asset(folder+'/MI_CargoLabel_Graphic').get_editor_property('parent').get_path_name().startswith(folder+'/M_CargoLabel.')
deps={n:list(lib.find_package_referencers_for_asset(folder+'/'+n,False)) for n in ['T_CargoLabel_Atlas_BC','M_CargoLabel']}
report.update(passed=True,triangles=142,uvChannels='native-export-pending',material=mesh.get_material(0).get_path_name(),cargoFolder=folder,textureNeverStream=True,textureMips='SimpleAverage',references=deps)
(out/(phase+'.json')).write_text(json.dumps(report,indent=2),'utf8')
