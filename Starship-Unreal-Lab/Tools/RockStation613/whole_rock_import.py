"""Import a checksum-pinned whole rock as one display/query mesh in the isolated host."""
import hashlib
import json
import os
from pathlib import Path
import sys

lab = Path(__file__).resolve().parents[2]
host = lab / 'Automation/Work/Release382Assets'
evidence = lab / 'Automation/Evidence/DriftCut719/whole-motherrock/private-import'
stock = '/Game/Inspection660/SM_MineRock_Foreground'


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def prepare(fbx, sha):
    from shoulder_transit import scene
    import numpy as np
    tris = scene.loadfbx(str(fbx), sha)
    bounds = [op(tris, axis=(0, 1)).tolist() for op in (np.min, np.max)]
    return dict(source=str(fbx), sha256=sha, triangles=len(tris), boundsSiteM=bounds,
                asset='/Game/World428/WholeMotherRock/R' + sha[:16] + '/SM_MotherRock')


def editor(folder, phase):
    import unreal as u
    assert Path(u.Paths.project_dir()).resolve() == host and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
    info = json.loads((folder / 'source.json').read_bytes())
    assert folder.resolve() == evidence / info['sha256'] and digest(Path(info['source'])) == info['sha256']
    target = info['asset']
    assert target == '/Game/World428/WholeMotherRock/R' + info['sha256'][:16] + '/SM_MotherRock'
    lib = u.EditorAssetLibrary
    sub = u.get_default_object(u.StaticMeshEditorSubsystem)
    ref = u.load_asset(stock)
    if phase == 'import' and not lib.does_asset_exist(target):
        options = u.FbxImportUI()
        options.automated_import_should_detect_type = False
        options.import_as_skeletal = options.import_materials = options.import_textures = False
        options.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        data = options.static_mesh_import_data
        data.combine_meshes = data.convert_scene = data.convert_scene_unit = data.transform_vertex_to_absolute = True
        data.remove_degenerates = data.generate_lightmap_u_vs = data.auto_generate_collision = False
        data.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        task = u.AssetImportTask()
        task.filename = info['source']
        task.destination_path, task.destination_name = target.rsplit('/', 1)
        task.automated, task.options, task.factory = True, options, u.FbxFactory()
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    names = [slot.get_editor_property('imported_material_slot_name') for slot in ref.static_materials]
    if phase == 'import':
        mesh = u.load_asset(target)
        assert mesh and len(mesh.static_materials) == len(ref.static_materials) == 2
        for i in range(2):
            assert mesh.static_materials[i].get_editor_property('imported_material_slot_name') == names[i]
            mesh.set_material(i, ref.get_material(i))
            sub.enable_section_collision(mesh, True, 0, i)
        settings = sub.get_lod_build_settings(mesh, 0)
        settings.use_full_precision_u_vs = sub.get_lod_build_settings(ref, 0).use_full_precision_u_vs
        sub.set_lod_build_settings(mesh, 0, settings)
        mesh.set_editor_property('allow_cpu_access', True)
        mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag', u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        assert lib.save_loaded_asset(mesh, False)
    mesh = u.load_asset(target)
    assert mesh and mesh.get_num_lods() == 1 and sub.get_simple_collision_count(mesh) == 0
    assert mesh.get_editor_property('allow_cpu_access')
    assert mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag') == u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    full_uv = sub.get_lod_build_settings(mesh, 0).use_full_precision_u_vs
    assert full_uv == sub.get_lod_build_settings(ref, 0).use_full_precision_u_vs
    points, sections = [], []
    for i, slot in enumerate(mesh.static_materials):
        assert slot.get_editor_property('imported_material_slot_name') == names[i]
        assert mesh.get_material(i) == ref.get_material(i) and sub.is_section_collision_enabled(mesh, 0, i)
        vertices, indices, *_ = u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, i)
        points.extend([(-v.y / 100, v.x / 100, v.z / 100) for v in vertices])
        sections.append(dict(slot=str(names[i]), triangles=len(indices) // 3,
                             material=mesh.get_material(i).get_path_name()))
    assert len(sections) == 2 and sum(s['triangles'] for s in sections) == info['triangles']
    bounds = [[op(v[d] for v in points) for d in range(3)] for op in (min, max)]
    assert all(abs(a-b) < .011 for row, expected in zip(bounds, info['boundsSiteM']) for a, b in zip(row, expected)), bounds
    result = dict(asset=target, sourceSHA=info['sha256'], sections=sections, boundsSiteM=bounds,
                  fullPrecisionUV=full_uv, complexAsSimple=True)
    (folder / (phase + '.json')).write_text(json.dumps(result, indent=2), encoding='utf8')


def run(fbx, sha):
    from candidate_review import game, observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    info = prepare(fbx.resolve(), sha)
    folder = evidence / sha
    folder.mkdir(parents=True, exist_ok=True)
    game.write(folder / 'source.json', info)
    with reserve('texture', timeout=60):
        for phase in ('import', 'reopen'):
            game.guard.idle(host)
            receipt = folder / (phase + '.json')
            receipt.unlink(missing_ok=True)
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript',
                           '-script='+str(Path(__file__).resolve()), *game.guard.FLAGS], host, phase, folder,
                          dict(os.environ, WF_WHOLE_ROCK_DIR=str(folder), WF_WHOLE_ROCK_PHASE=phase,
                               WAYFARER_COMMANDLET='1', PYTHONDONTWRITEBYTECODE='1'))
            assert receipt.is_file(), folder / (phase + '.log')
    assert game.read(folder/'import.json') == game.read(folder/'reopen.json')
    print((folder/'reopen.json').read_text(encoding='utf8'))


if os.environ.get('WF_WHOLE_ROCK_DIR'):
    editor(Path(os.environ['WF_WHOLE_ROCK_DIR']), os.environ['WF_WHOLE_ROCK_PHASE'])
elif __name__ == '__main__':
    run(Path(sys.argv[1]), sys.argv[2])
