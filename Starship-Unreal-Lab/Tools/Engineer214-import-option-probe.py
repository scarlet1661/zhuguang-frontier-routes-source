"""A single diagnostic to rule out importer local-transform preservation as the cause."""
from pathlib import Path
import os,json,unreal as U
R=Path(U.Paths.project_dir()).resolve();assert os.environ.get('WAYFARER_ENGINEER214_FIXED')=='MAIN214' and (R/'engineer214-marker.json').exists()
assert not (R/'option-probe.json').exists()
mesh=U.load_asset('/Game/Engineer214/Meshes/SK_Engineer_LOD0');sk=mesh.get_editor_property('skeleton')
o=U.FbxImportUI()
for k,v in dict(automated_import_should_detect_type=False,import_mesh=False,import_as_skeletal=True,import_materials=False,import_textures=False,import_animations=True,create_physics_asset=False,mesh_type_to_import=U.FBXImportType.FBXIT_ANIMATION,skeleton=sk).items():o.set_editor_property(k,v)
d=o.anim_sequence_import_data
for k,v in dict(convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,import_uniform_scale=1.0,use_default_sample_rate=True,preserve_local_transform=True).items():d.set_editor_property(k,v)
t=U.AssetImportTask();t.filename=str(R/'Input/engineer_walk.fbx');t.destination_path='/Game/Engineer214/Diagnostic';t.destination_name='walk_preserve_local';t.automated=True;t.save=False;t.replace_existing=False;t.options=o;t.factory=U.FbxFactory();U.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
a=U.load_asset('/Game/Engineer214/Diagnostic/walk_preserve_local');assert isinstance(a,U.AnimSequence)
options=U.AnimPoseEvaluationOptions();options.optional_skeletal_mesh=mesh;options.evaluation_type=U.AnimDataEvalType.COMPRESSED
p=U.AnimPoseExtensions.get_anim_pose_at_time(a,0,options)
def vals(bone):
 tr=U.AnimPoseExtensions.get_bone_pose(p,bone,U.AnimPoseSpaces.WORLD);return dict(position=[tr.translation.x,tr.translation.y,tr.translation.z],scale=[tr.scale3d.x,tr.scale3d.y,tr.scale3d.z])
(R/'option-probe.json').write_text(json.dumps(dict(task='MAIN214',preserveLocalTransform=True,root=vals('root'),head=vals('head'),saved=False,gpu=False),indent=2),encoding='utf-8')
