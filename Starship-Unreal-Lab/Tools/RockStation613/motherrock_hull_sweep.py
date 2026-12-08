"""Compare source triangles and isolated Chaos queries with both measured ship envelopes."""
import json
import os
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
evidence = lab / 'Automation/Evidence'
folder = evidence / 'DriftCut719/whole-motherrock/right-wall-query/native'
old_asset = '/Game/World428/RockStation613/LaunchChannel/SM_W14_MotherRock'
trial_asset = '/Game/WholeRockContactTrial/SM_MineRock_Foreground719'


def prepare():
    import numpy as np
    from shoulder_transit import scene
    from notch680_paths import swept_box, xyz
    from motherrock_contact_probe import fbx

    comparison = json.loads((folder.parent / 'comparison.json').read_bytes())
    models = {
        old_asset: (evidence / 'RockStation613/author-p0/launch-channel/SM_W14_MotherRock.fbx', comparison['querySHA']),
        trial_asset: (fbx, comparison['candidateSHA']),
    }
    receipts = {
        'K01': 'DriftCut719/whole-motherrock/single-component/shipping720/phase-108.json',
        'C03': 'RockStation614/snowowl/720/phase-108.json',
    }
    paths = [
        ('outer-lip', [360, -90, -35], [150, -90, -35], 180),
        ('wall-nose', [420, -85, -8], [190, -85, -8], 180),
        ('wall-side', [420, -85, -8], [190, -85, -8], 90),
        ('channel', [450, 0, 12], [40, 0, 12], 180),
    ]
    cases = []
    for asset, (source, sha) in models.items():
        triangles = scene.loadfbx(str(source), sha) * 100
        for ship, receipt in receipts.items():
            metrics = json.loads((evidence / receipt).read_bytes())['presentationMetrics']
            half = (xyz(metrics['hullMax']) - xyz(metrics['hullMin'])) / 2
            for name, start, end, yaw in paths:
                start_cm, end_cm = np.array(start) * 100, np.array(end) * 100
                extent = half[[1,0,2]] if name == 'wall-side' else half
                expected = swept_box(triangles, start_cm, end_cm, extent)
                assert (expected is None) == (name == 'channel'), (ship, name, expected)
                cases.append(dict(asset=asset, meshSHA=sha, ship=ship, path=name,
                                  hullSource=receipt, halfCm=half.tolist(), yaw=yaw,
                                  startCm=start_cm.tolist(), endCm=end_cm.tolist(), expectedM=expected))
    (folder / 'hull-paths.json').write_text(json.dumps(cases, indent=2), encoding='utf8')
    print([(r['ship'], r['path'], r['expectedM']) for r in cases])


def prepare_whole_rock(directory):
    """Use the source mesh as the oracle for the rear entrance and two accessible flanks."""
    import numpy as np
    from shoulder_transit import scene
    from notch680_paths import swept_box, xyz

    imported = json.loads((directory/'reopen.json').read_bytes())
    info = json.loads((directory/'source.json').read_bytes())
    assert directory.name == imported['sourceSHA'] == info['sha256']
    assert imported['asset'] == info['asset'] and imported['complexAsSimple']
    triangles = scene.loadfbx(info['source'], info['sha256']) * 100
    # Sweep a 2 cm slab through the entire protected volume, including its end faces.
    obstruction = swept_box(triangles, [-49999,0,1500], [49999,0,1500], np.array([1.,4500.,2000.]))
    if obstruction is not None:
        raise ValueError(f'Rock intersects protected flight corridor at {obstruction} m along its X axis')
    receipts = {'K01':'DriftCut719/whole-motherrock/single-component/shipping720/phase-108.json',
                'C03':'RockStation614/snowowl/720/phase-108.json'}
    rows=[]
    for ship, receipt in receipts.items():
        metrics=json.loads((evidence/receipt).read_bytes())['presentationMetrics']
        half=(xyz(metrics['hullMax'])-xyz(metrics['hullMin']))/2
        # Back-to-front travel. Roof and shoulder targets come from rear-passage.json.
        for name,y,z,x1 in [('through-channel',0,15,500),('rear-roof',0,90,0),('rear-shoulder',130,15,0)]:
            start=[-50000,y*100,z*100]
            end=[x1*100,y*100,z*100]
            expected=swept_box(triangles,start,end,half)
            if name=='through-channel' and expected is not None:
                raise ValueError(f'{ship} cannot clear corridor, contact after {expected} m')
            rows.append(dict(asset=info['asset'],meshSHA=info['sha256'],ship=ship,path=name,
                hullSource=receipt,halfCm=half.tolist(),yaw=0,startCm=start,endCm=end,expectedM=expected))
    # Witnesses for the whole-rock FBX, when available: the old collision either
    # lets a ship into a protrusion or blocks it over the recessed underface.
    source_probe=directory.parents[1]/'fbx-clearance'/info['sha256']/'comparison.json'
    if source_probe.is_file():
        probe=json.loads(source_probe.read_bytes())
        assert probe['fbxSHA']==info['sha256'] and probe['triangles']==len(triangles)
        for ship,sample in probe['shipSweeps'].items():
            reference=next(r for r in rows if r['ship']==ship)
            assert sample['halfCm']==reference['halfCm'] and sample['hullSource']==receipts[ship]
            for name in ('rear-lip','front-buttress','front-underface'):
                path=sample['cases'][name]
                start=np.array(path['startM'])*100
                end=np.array(path['endM'])*100
                assert start[1:].tolist()==end[1:].tolist() and start[0]!=end[0]
                rows.append(dict(asset=info['asset'],meshSHA=info['sha256'],ship=ship,path=name,
                    hullSource=receipts[ship],halfCm=sample['halfCm'],yaw=0 if end[0]>start[0] else 180,
                    startCm=start.tolist(),endCm=end.tolist(),expectedM=path['candidate']))
    target=directory/'rear-hull-clearance'
    target.mkdir(exist_ok=True)
    (target/'hull-paths.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
    return target


def measure(u, case_dir):
    assert Path(u.Paths.project_dir()).resolve() == lab / 'Automation/Work/Release382Assets'
    assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
    cases = json.loads((case_dir / 'hull-paths.json').read_bytes())
    world = u.EditorLoadingAndSavingUtils.new_blank_map(False)
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    for asset in dict.fromkeys(c['asset'] for c in cases):
        actor = actors.spawn_actor_from_class(u.StaticMeshActor, u.Vector(), u.Rotator(yaw=90), transient=True)
        try:
            mesh = u.load_asset(asset)
            part = actor.static_mesh_component
            part.set_mobility(u.ComponentMobility.MOVABLE)
            assert mesh and part.set_static_mesh(mesh)
            part.set_collision_profile_name('BlockAll')
            part.set_collision_object_type(u.CollisionChannel.ECC_WORLD_STATIC)
            part.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
            u.SystemLibrary.execute_console_command(world, 'Editor.AsyncAssetCompilationFinishAll')
            for row in (c for c in cases if c['asset'] == asset):
                hit = u.SystemLibrary.box_trace_single_for_objects(world, u.Vector(*row['startCm']),
                    u.Vector(*row['endCm']), u.Vector(*row['halfCm']), u.Rotator(yaw=row['yaw']),
                    [u.ObjectTypeQuery.ECC_WORLD_STATIC], False, [], u.DrawDebugTrace.NONE, False)
                fields = hit.to_tuple() if hit is not None else None
                if row['expectedM'] is None:
                    assert not fields or not fields[0], row
                    row['travelToHitM'] = None
                else:
                    assert fields and fields[0] and not fields[1] and part in fields, row
                    row['travelToHitM'] = fields[3] / 100
                    row['impactSiteM'] = [v / 100 for v in fields[5].to_tuple()]
                    assert abs(row['travelToHitM'] - row['expectedM']) < .25, row
        finally:
            actors.destroy_actor(actor)
    report = dict(scope='Fixed ship orientations, centre trajectories in isolated mother rock only, UE Chaos.', cases=cases)
    (case_dir / 'hull-sweep.json').write_text(json.dumps(report, indent=2), encoding='utf8')


if os.environ.get('WF_MOTHERROCK_HULL') == '1':
    import unreal
    measure(unreal, Path(os.environ.get('WF_HULL_CASE_DIR', str(folder))))
elif __name__ == '__main__':
    import sys
    if '--whole-rock' in sys.argv:
        import re
        sha=sys.argv[sys.argv.index('--whole-rock')+1]
        assert re.fullmatch('[0-9a-f]{64}',sha)
        folder=prepare_whole_rock(folder.parents[1]/'private-import'/sha)
    else:
        prepare()
    if '--prepare-only' not in sys.argv:
        from candidate_review import game, observe_stop_request
        from Workflow.resource_budget import reserve
        observe_stop_request()
        game.guard.idle(game.host)
        with reserve('texture', timeout=60):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript',
                           '-script='+str(Path(__file__).resolve()), *game.guard.FLAGS], game.host, 'hull-sweep', folder,
                          dict(os.environ, WF_MOTHERROCK_HULL='1', WF_HULL_CASE_DIR=str(folder), WAYFARER_COMMANDLET='1'))
