"""Compare the actual C00 query and the visible surface using the flight hull in isolated Chaos."""
import json
import math
import os
import re
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
evidence = lab / 'Automation/Evidence/Environment669'
out = evidence / 'manual-clearance'


def read(path):
    return json.loads(path.read_bytes())


def measure(u):
    assert Path(u.Paths.project_dir()).resolve() == lab / 'Automation/Work/Release382Assets'
    assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
    row, = (r for r in read(evidence/'environment-candidate.json')['instances'] if r['id']=='C00')
    folder = lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1/candidate-c00-rim-notch-p0'
    deepest = u.Vector(*(100*x for x in read(folder/'data/build-report.json')['cut']['deepestPointSiteM']))
    centre = u.Vector(*row['locationUeCm'])
    rot = u.MathLibrary.make_rot_from_xz(u.Vector(*row['yAxisUe']), u.Vector(*row['zAxisUe']))
    metrics = read(evidence/'terminal/shipping/720/phase-108.json')['presentationMetrics']
    def xyz(value):
        return [float(x) for x in re.findall(r'[XYZ]=([-\d.]+)', value)]
    half = [(b-a)/2 for a,b in zip(xyz(metrics['hullMin']),xyz(metrics['hullMax']))]
    radial = (deepest-centre).normal()
    tests = {'notch': (deepest+radial*26000, deepest-radial*7000),
             'oppositeUncut': (centre-radial*45000, centre)}
    for key,(a,b) in read(out/'paths.json')['boxCentrePathsSiteCm'].items():
        tests[key]=(u.Vector(*a),u.Vector(*b))
    world = u.EditorLoadingAndSavingUtils.new_blank_map(False)
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    old_path = '/Game/World428/Placed/SM_W04_Mine_RockMain'
    def vec(v):
        return [v.x,v.y,v.z]
    def trace(a,b):
        orientation = u.MathLibrary.make_rot_from_x(b-a)
        hit = u.SystemLibrary.box_trace_single_for_objects(world,a,b,u.Vector(*half),orientation,
            [u.ObjectTypeQuery.ECC_WORLD_STATIC],False,[],u.DrawDebugTrace.NONE,False)
        if hit is None:
            return None
        blocking,penetrating,time,_,location,impact,*_ = hit.to_tuple()
        assert blocking and not penetrating and 0 < time < 1, (blocking,penetrating,time)
        return dict(travelM=math.dist(vec(a),vec(location))/100, centreCm=vec(location), contactCm=vec(impact))
    measurements = {}
    diagnostics = {}
    for role,path in [('retainedQuery',old_path),('controlMesh',old_path),('visibleMesh',row['visualAsset'])]:
        mesh = u.load_asset(path)
        assert mesh, path
        u.SystemLibrary.execute_console_command(world,'Editor.AsyncAssetCompilationFinishAll')
        native = role == 'retainedQuery'
        actor = actors.spawn_actor_from_class(u.StaticMeshActor if native else u.DynamicMeshActor,centre,rot,transient=True)
        try:
            component = actor.static_mesh_component if native else actor.get_dynamic_mesh_component()
            component.set_mobility(u.ComponentMobility.MOVABLE)
            actor.set_actor_scale3d(u.Vector(*([row['scale']]*3)))
            if native:
                component.set_static_mesh(mesh)
            else:
                dynamic = component.get_dynamic_mesh()
                _,ok = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(mesh,dynamic,
                    u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
                assert ok == u.GeometryScriptOutcomePins.SUCCESS
                assert dynamic.get_triangle_count() == (1318 if role=='visibleMesh' else 1280)
                component.set_complex_as_simple_collision_enabled(True,True)
                component.update_collision(False)
            component.set_collision_profile_name('BlockAll')
            component.set_collision_object_type(u.CollisionChannel.ECC_WORLD_STATIC)
            component.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
            measurements[role] = {k:trace(*segment) for k,segment in tests.items()}
            origin, extent = actor.get_actor_bounds(False)
            a,b = tests['oppositeUncut']
            diagnostics[role] = dict(location=vec(actor.get_actor_location()),bounds=[vec(origin),vec(extent)],
                radial=vec(radial), opposite=[vec(a),vec(b)], objectType=str(component.get_collision_object_type()),
                lineHits=[u.SystemLibrary.line_trace_single(world,a,b,u.TraceTypeQuery.TRACE_TYPE_QUERY1,flag,[],
                    u.DrawDebugTrace.NONE,False) is not None for flag in (False,True)])
            (out/'trace-diagnostics.json').write_text(json.dumps(dict(diagnostics=diagnostics,hits=measurements),indent=2),'utf8')
        finally:
            actors.destroy_actor(actor)
    assert all(trace(*ab) is None for ab in tests.values()), 'unexpected contact in empty world'
    expected=read(out/'mesh-sweep.json')['firstContactAlongCentrePathM']
    # A missing editor static collision body invalidates that control; the packaged
    # runtime is sampled separately. Do not silently substitute its dynamic copy.
    def matches(hits,distances):
        return all((hits[k] is None if d is None else hits[k] is not None and
                    abs(hits[k]['travelM']-d)<.10) for k,d in distances.items())
    assert matches(measurements['controlMesh'],expected['old']),measurements['controlMesh']
    assert matches(measurements['visibleMesh'],expected['visible']),measurements['visibleMesh']
    editor_control=matches(measurements['retainedQuery'],expected['old'])
    report = dict(method='Isolated Unreal Editor Chaos swept box, WorldStatic, fixed attitude aligned to motion. '
                       'The original query uses its native BodySetup; the visual A/B use temporary complex collision.',
                  ordinaryManualFlight=False, queryAsset=old_path, displayAsset=row['visualAsset'],
                  halfExtentsCm=half, siteBoxCentreSegmentsCm={k:[vec(a),vec(b)] for k,(a,b) in tests.items()},
                  measurements=measurements,editorStaticControlValid=editor_control)
    (out/'chaos.json').write_text(json.dumps(report,indent=2),'utf-8')


if os.environ.get('WF_NOTCH680_NATIVE') == '1':
    import unreal
    measure(unreal)
elif __name__=='__main__':
    from candidate_review import game, observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    game.guard.idle(game.host)
    out.mkdir(exist_ok=True)
    cmd = [str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
           '-script='+str(Path(__file__).resolve()),*game.guard.FLAGS]
    with reserve('texture',timeout=60):
        game.run_tool(cmd,game.host,'chaos-query',out,dict(os.environ,WF_NOTCH680_NATIVE='1',WAYFARER_COMMANDLET='1'))
    print('Editor static control valid:',read(out/'chaos.json')['editorStaticControlValid'])
