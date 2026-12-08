"""Measure the selected approach against two loaded static meshes in an empty isolated UE world."""
import json
import os
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
root = lab/'Automation/Evidence/Notch713/rock-group'
out = root/'isolated/shoulder'


def measure(u):
    assert Path(u.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
    assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
    plan=json.loads((out/'stale-query-control.json').read_bytes())
    path=plan['faceApproach']
    layout=json.loads((root/'isolated/uv3/environment-candidate.json').read_bytes())
    row,=(r for r in layout['instances'] if r['id']=='C02')
    half=json.loads((root/'contact-constraints.json').read_bytes())['hullHalfCm']
    loc=u.Vector(*row['locationUeCm'])
    rot=u.MathLibrary.make_rot_from_xz(u.Vector(*row['yAxisUe']),u.Vector(*row['zAxisUe']))
    start,end=(u.Vector(*path[k]) for k in ('startSiteCm','endSiteCm'))
    flight=u.MathLibrary.make_rot_from_x(end-start)
    world=u.EditorLoadingAndSavingUtils.new_blank_map(False)
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    queries=[('/Game/World428/Placed/'+row['asset'].rsplit('/',1)[1],path['baselineContactM']),
             (row['visualAsset'],path['newContactM'])]
    hits=[]
    for asset,expected in queries:
        mesh=u.load_asset(asset)
        assert mesh and mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
        u.SystemLibrary.execute_console_command(world,'Editor.AsyncAssetCompilationFinishAll')
        actor=actors.spawn_actor_from_class(u.StaticMeshActor,loc,rot,transient=True)
        try:
            component=actor.static_mesh_component
            component.set_mobility(u.ComponentMobility.MOVABLE)
            component.set_static_mesh(mesh)
            actor.set_actor_scale3d(u.Vector(*([row['scale']]*3)))
            component.set_collision_profile_name('BlockAll')
            component.set_collision_object_type(u.CollisionChannel.ECC_WORLD_STATIC)
            component.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
            hit=u.SystemLibrary.box_trace_single_for_objects(world,start,end,u.Vector(*half),flight,
                [u.ObjectTypeQuery.ECC_WORLD_STATIC],False,[],u.DrawDebugTrace.NONE,False)
            assert hit is not None,asset
            blocking,inside,time,distance,*_=hit.to_tuple()
            assert blocking and not inside and 0<time<1 and component in hit.to_tuple(),asset
            hits.append(dict(asset=mesh.get_path_name(),travelM=distance/100,sourceSweepM=expected))
        finally:
            actors.destroy_actor(actor)
    report=dict(pixel720=path['pixel720'],hullHalfCm=half,hits=hits,
                actualSeparationM=hits[0]['travelM']-hits[1]['travelM'],
                scope='UE editor Chaos, isolated transient actors, source poses and flight hull. No manual flight.')
    (out/'c02-native-sweep.json').write_text(json.dumps(report,indent=2),'utf-8')
    assert all(abs(hit['travelM']-hit['sourceSweepM'])<.25 for hit in hits),report


if os.environ.get('WF_CLUSTER713_CONTACT')=='1':
    import unreal
    measure(unreal)
elif __name__=='__main__':
    from candidate_review import game,observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    game.guard.idle(game.host)
    with reserve('texture',timeout=60):
        game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                       '-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],
                      game.host,'c02-native-sweep',out,dict(os.environ,WF_CLUSTER713_CONTACT='1',WAYFARER_COMMANDLET='1'))
    print((out/'c02-native-sweep.json').read_text('utf-8'))
