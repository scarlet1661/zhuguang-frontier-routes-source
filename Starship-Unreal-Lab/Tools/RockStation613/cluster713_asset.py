"""UE commandlet: preserve published materials and use imported P1 triangles for query and display."""
import hashlib
import json
import os
from pathlib import Path
import unreal as ue

lab = Path(__file__).resolve().parents[2]
out = lab/'Automation/Evidence/Notch713/rock-group/isolated'
variant = os.environ.get('WF_CLUSTER_UV','0')
uv_variant = variant in ('1','all')
if uv_variant:
    out = out/('uv3' if variant=='all' else 'uv2')
assert Path(ue.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in ue.SystemLibrary.get_command_line().lower()
phase = os.environ['WF_CLUSTER_PHASE']
assert phase in ('import','reopen')
lib = ue.EditorAssetLibrary
sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
folder = '/Game/Inspection713ClusterUV/Meshes' if uv_variant else '/Game/Inspection713Cluster/Meshes'
records = {}
for key, record in json.loads((out/'admission.json').read_bytes())['assets'].items():
    if variant=='1' and key not in ('C00','C02'):
        continue
    if variant=='all' and key in ('C00','C02'):
        continue
    src = Path(record['fbx'])
    assert hashlib.sha256(src.read_bytes()).hexdigest()==record['sha256']
    asset = record['asset']
    assert asset==folder+'/SM_'+key
    ref = ue.load_asset(record['reference'])
    material = ref.get_material(0)
    assert len(ref.static_materials)==1 and material
    if phase=='import' and not lib.does_asset_exist(asset):
        options = ue.FbxImportUI()
        options.automated_import_should_detect_type = False
        options.import_as_skeletal = options.import_materials = options.import_textures = False
        options.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
        data = options.static_mesh_import_data
        data.combine_meshes = data.convert_scene = data.convert_scene_unit = data.transform_vertex_to_absolute = True
        data.auto_generate_collision = data.generate_lightmap_u_vs = data.force_front_x_axis = data.remove_degenerates = False
        data.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        task = ue.AssetImportTask()
        lib.make_directory(folder)
        task.filename, task.destination_path, task.destination_name = str(src), folder, 'SM_'+key
        task.automated, task.options, task.factory = True, options, ue.FbxFactory()
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh = ue.load_asset(asset)
        mesh.set_material(0,material)
        mesh.set_editor_property('allow_cpu_access',True)
        mesh.set_editor_property('distance_field_self_shadow_bias',ref.get_editor_property('distance_field_self_shadow_bias'))
        settings = sub.get_lod_build_settings(mesh,0)
        settings.use_full_precision_u_vs = sub.get_lod_build_settings(ref,0).use_full_precision_u_vs
        sub.set_lod_build_settings(mesh,0,settings)
        sub.remove_collisions(mesh)
        sub.enable_section_collision(mesh,True,0,0)
        mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        lib.set_metadata_tag(mesh,'ClusterSourceSHA',record['sha256'])
        assert lib.save_loaded_asset(mesh,False)
    mesh = ue.load_asset(asset)
    assert str(lib.get_metadata_tag(mesh,'ClusterSourceSHA'))==record['sha256']
    assert Path(mesh.get_editor_property('asset_import_data').get_first_filename()).resolve()==src.resolve()
    assert mesh.get_num_lods()==1 and mesh.get_material(0)==material and len(mesh.static_materials)==1
    slot_property = 'imported_material_slot_name'
    assert mesh.static_materials[0].get_editor_property(slot_property)==ref.static_materials[0].get_editor_property(slot_property)
    assert sub.get_simple_collision_count(mesh)==0 and sub.is_section_collision_enabled(mesh,0,0)
    assert mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    vertices,indices,*_ = ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
    bounds = [[fn(getattr(v,axis) for v in vertices) for axis in 'xyz'] for fn in (min,max)]
    assert len(indices)==record['triangles']*3
    assert all(abs(a-b)<.06 for low,high in zip(record['bounds'],bounds) for a,b in zip(low,high)), (key,record['bounds'],bounds)
    records[key] = dict(asset=asset, triangles=len(indices)//3, bounds=bounds, material=material.get_path_name(),
                        source=record['sha256'],queryUsesDisplayTriangles=True)
(out/(phase+'.json')).write_text(json.dumps(records,indent=2),'utf8')
