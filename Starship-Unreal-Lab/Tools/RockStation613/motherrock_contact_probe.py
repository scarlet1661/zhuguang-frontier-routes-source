"""Exercise a shared display/query mesh in the private host with two measured sightlines."""
import hashlib
import json
import os
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
evidence = lab / 'Automation/Evidence/DriftCut719/whole-motherrock/right-wall-query'
out = evidence / 'native'
old_asset = '/Game/World428/RockStation613/LaunchChannel/SM_W14_MotherRock'
private_folder = '/Game/WholeRockContactTrial'
fbx = (lab.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1'
       / 'candidate-right-wall-shoulder-p0/fbx/SM_MineRock_Foreground719.fbx')


def editor(phase):
    import unreal as u
    assert Path(u.Paths.project_dir()).resolve() == lab / 'Automation/Work/Release382Assets'
    assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
    source = json.loads((evidence/'comparison.json').read_bytes())
    assert hashlib.sha256(fbx.read_bytes()).hexdigest() == source['candidateSHA']
    path = private_folder + '/' + fbx.stem
    lib = u.EditorAssetLibrary
    sub = u.get_default_object(u.StaticMeshEditorSubsystem)
    if phase == 'create' and not lib.does_asset_exist(path):
        options = u.FbxImportUI()
        options.automated_import_should_detect_type = False
        options.import_as_skeletal = options.import_materials = options.import_textures = False
        options.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        data = options.static_mesh_import_data
        data.combine_meshes = data.convert_scene = data.convert_scene_unit = True
        data.remove_degenerates = data.auto_generate_collision = data.generate_lightmap_u_vs = False
        data.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        task = u.AssetImportTask()
        task.filename, task.destination_path, task.destination_name = str(fbx), private_folder, fbx.stem
        task.automated, task.options, task.factory = True, options, u.FbxFactory()
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh = u.load_asset(path)
        original = u.load_asset('/Game/Inspection660/SM_MineRock_Foreground')
        for i in range(2):
            mesh.set_material(i, original.get_material(i))
            sub.enable_section_collision(mesh, True, 0, i)
        mesh.set_editor_property('allow_cpu_access', True)
        mesh.get_editor_property('body_setup').set_editor_property(
            'collision_trace_flag', u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        assert lib.save_loaded_asset(mesh, False)
    mesh = u.load_asset(path)
    names = [str(slot.get_editor_property('imported_material_slot_name')) for slot in mesh.static_materials]
    assert names == ['MI_W13_RockMass','MI_W11_CutFace'], names
    counts = [len(u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, i)[1])//3 for i in range(2)]
    assert counts == [13060,1380] and all(sub.is_section_collision_enabled(mesh, 0, i) for i in range(2)), counts
    assert sub.get_simple_collision_count(mesh) == 0
    assert mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag') == u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    world = u.EditorLoadingAndSavingUtils.new_blank_map(False)
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    hits = {}
    for asset, expected_key in [(old_asset,'queryFirstHitM'),(path,'visualSiteM')]:
        actor = actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(),u.Rotator(yaw=90),transient=True)
        try:
            part = actor.static_mesh_component
            part.set_mobility(u.ComponentMobility.MOVABLE)
            assert part.set_static_mesh(u.load_asset(asset))
            part.set_collision_profile_name('BlockAll')
            part.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
            u.SystemLibrary.execute_console_command(world,'Editor.AsyncAssetCompilationFinishAll')
            results = {}
            for view, row in source['views'].items():
                old, new = [u.Vector(*(100*v for v in row[k])) for k in ('queryFirstHitM','visualSiteM')]
                direction = (new-old).normal()
                expected = u.Vector(*(100*v for v in row[expected_key]))
                for complex_trace in (False,True):
                    hit = u.SystemLibrary.line_trace_single(world,old-direction*1000,new+direction*1000,
                        u.TraceTypeQuery.TRACE_TYPE_QUERY1,complex_trace,[],u.DrawDebugTrace.NONE,False)
                    assert hit is not None, (asset,view,complex_trace,'no static body hit')
                    impact = hit.to_tuple()[5]
                    error = (impact-expected).length()
                    assert error < 3, (asset,view,impact,expected,error)
                    results[f'{view}-{complex_trace}'] = dict(siteM=[v/100 for v in impact.to_tuple()],errorCm=error)
            hits[asset] = results
        finally:
            actors.destroy_actor(actor)
    report = dict(sourceSHA=source['candidateSHA'],sectionTriangles=counts,editorStaticMeshTraces=hits,
                  displayAndQueryShareMesh=path,ordinaryClientVerified=False)
    (out/(phase+'.json')).write_text(json.dumps(report,indent=2),'utf8')


if os.environ.get('WF_MOTHERROCK_CONTACT_PHASE'):
    editor(os.environ['WF_MOTHERROCK_CONTACT_PHASE'])
elif __name__ == '__main__':
    from candidate_review import game, observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    out.mkdir(parents=True,exist_ok=True)
    for phase in ('create','reopen'):
        game.guard.idle(game.host)
        with reserve('texture',timeout=60):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                           '-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],game.host,phase,out,
                          dict(os.environ,WF_MOTHERROCK_CONTACT_PHASE=phase,WAYFARER_COMMANDLET='1'))
    assert json.loads((out/'create.json').read_bytes()) == json.loads((out/'reopen.json').read_bytes())
