"""Isolate the C00 query in the asset host. Never replace the shared rock or its visual mesh."""
import os
import sys
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
out = lab / 'Automation/Evidence/Environment669/contact-fit'
display = '/Game/Inspection669/SM_W04_Mine_RockMain_C00Notch'
query = '/Game/Inspection669Contact/SM_C00Notch_Query'


def editor(phase):
    import unreal as ue
    import json
    assert Path(ue.Paths.project_dir()).resolve() == lab / 'Automation/Work/Release382Assets'
    assert '-nullrhi' in ue.SystemLibrary.get_command_line().lower()
    api = ue.EditorAssetLibrary
    sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
    visual = ue.load_asset(display)
    assert visual and not sub.is_section_collision_enabled(visual, 0, 0)
    if phase == 'create' and not api.does_asset_exist(query):
        mesh = api.duplicate_asset(display, query)
        mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag', ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        sub.enable_section_collision(mesh, True, 0, 0)
        assert api.save_loaded_asset(mesh, False)
    mesh = ue.load_asset(query)
    assert mesh and mesh != visual and sub.is_section_collision_enabled(mesh, 0, 0)
    assert mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag') == ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    assert sub.get_simple_collision_count(mesh) == 0
    def topology(asset):
        verts, indices, *_ = ue.ProceduralMeshLibrary.get_section_from_static_mesh(asset, 0, 0)
        return [v.to_tuple() for v in verts], list(indices)
    v, i = topology(mesh)
    assert (v, i) == topology(visual) and len(i) == 1318 * 3
    (out / (phase+'.json')).write_text(json.dumps(dict(asset=query, display=display, triangles=len(i)//3,
        queryFaces=True, sameTopology=True, visualCollision=False), indent=2), 'utf8')


if os.environ.get('WF_TEST_C00_CONTACT'):
    editor(os.environ['WF_TEST_C00_CONTACT'])
elif __name__ == '__main__':
    from candidate_review import game, observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    out.mkdir(parents=True,exist_ok=True)
    if sys.argv[1]=='asset':
        for phase in ('create','reopen'):
            game.guard.idle(game.host)
            with reserve('texture'):
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                    '-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],game.host,phase,out,
                    dict(os.environ,WF_TEST_C00_CONTACT=phase,WAYFARER_COMMANDLET='1'))
        assert game.read(out/'create.json') == game.read(out/'reopen.json')
        game.write(out/'asset.json',game.read(out/'reopen.json'))
    elif sys.argv[1]=='cook':
        game.bundle(out,Path(query[6:]),'C00ContactFitCook',assets_only=True,extra_assets=[display])
    else:
        raise SystemExit('asset | cook')
