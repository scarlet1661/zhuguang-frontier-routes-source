"""Prepare Claude's one-case sample in the isolated art host."""
import os
import sys
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
out = lab/'Automation/Evidence/K01CargoBuckle'
asset = '/Game/K01CargoBuckle/SM_CargoS1_StrapTensioner_Sample'
package = lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-OPT-01-cargo-surfaces-v1/sample-tensioner-p0'
fbx = package/'fbx/SM_CargoS1_StrapTensioner_Sample.fbx'


def editor(phase):
    import json
    import unreal as u
    assert Path(u.Paths.project_dir()).resolve() == lab/'Automation/Work/Release382Assets'
    assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
    lib = u.EditorAssetLibrary
    sub = u.get_default_object(u.StaticMeshEditorSubsystem)
    if phase == 'import' and not lib.does_asset_exist(asset):
        options = u.FbxImportUI()
        options.automated_import_should_detect_type = False
        options.import_as_skeletal = options.import_materials = options.import_textures = False
        options.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        data = options.static_mesh_import_data
        data.combine_meshes = data.convert_scene = data.convert_scene_unit = data.transform_vertex_to_absolute = True
        data.remove_degenerates = data.generate_lightmap_u_vs = data.auto_generate_collision = False
        data.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        task = u.AssetImportTask()
        task.filename, task.destination_path, task.destination_name = str(fbx), *asset.rsplit('/', 1)
        task.automated, task.options, task.factory = True, options, u.FbxFactory()
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh = u.load_asset(asset)
    if phase == 'import':
        mesh.set_editor_property('allow_cpu_access', True)
        settings = sub.get_lod_build_settings(mesh, 0)
        settings.remove_degenerates = False
        sub.set_lod_build_settings(mesh, 0, settings)
        assert lib.save_loaded_asset(mesh, False)
    slots = [str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert slots == ['cmat_0004','cmat_0000','cmat_0001'], slots
    assert mesh.get_num_lods() == 1 and sub.get_num_uv_channels(mesh, 0) == 2
    assert sub.get_simple_collision_count(mesh) == 0
    counts, points = [], []
    for section in range(mesh.get_num_sections(0)):
        vertices, indices, *_ = u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, section)
        counts.append(len(indices)//3)
        points.extend(v.to_tuple() for v in vertices)
    assert counts == [484,252,96], counts
    bounds = [[fn(v[i] for v in points) for i in range(3)] for fn in (min,max)]
    ref = json.loads((package/'data/fbx-check.json').read_bytes())['boundsUE']
    assert all(abs(a-b)<.02 for xyz,key in zip(bounds,('min','max')) for a,b in zip(xyz,ref[key])),bounds
    (out/(phase+'.json')).write_text(json.dumps(dict(asset=asset,counts=counts,slots=slots,bounds=bounds),indent=2),'utf8')


def stage():
    sys.path.insert(0,str(lab/'Tools/RockStation613'))
    from candidate_review import game, observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    assert game.digest(fbx) == 'c69a7e488df0723ba05de0c8f637f9e6ee4438708acb41a0edde76dbc1b7b771'
    for phase in ('import','reopen'):
        if not (out/(phase+'.json')).exists():
            with reserve('texture'):
                game.guard.idle(game.host)
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                               '-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],game.host,phase,out,
                              dict(os.environ,WF_BUCKLE_PHASE=phase,WAYFARER_COMMANDLET='1'))
            assert (out/(phase+'.json')).exists(),out/(phase+'.log')
    assert game.read(out/'reopen.json')==game.read(out/'import.json')
    game.write(out/'asset.json',dict(asset=asset,cookSinglePackageNoRefs=True))
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(asset[6:]),'K01CargoBuckleCook',assets_only=True,container_name='K01CargoBuckle_7_P')


if os.environ.get('WF_BUCKLE_PHASE'):
    editor(os.environ['WF_BUCKLE_PHASE'])
elif __name__ == '__main__':
    stage()
