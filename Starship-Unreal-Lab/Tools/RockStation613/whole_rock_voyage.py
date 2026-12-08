"""Mount a reopened private whole rock in the MAIN720 Shipping mine voyage."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'UI298'))
import release
from beacon_distance671 import build
from candidate_review import game, observe_stop_request
from mouth624_review import same_view
from Workflow.resource_budget import reserve


def main(sha, height):
    observe_stop_request()
    root = game.lab / 'Automation/Evidence/DriftCut719/whole-motherrock'
    folder = root / 'private-import' / sha
    mesh = game.read(folder/'reopen.json')
    source = game.read(folder/'source.json')
    assert mesh == game.read(folder/'import.json') and mesh['sourceSHA'] == source['sha256'] == sha
    assert mesh['asset'] == '/Game/World428/WholeMotherRock/R'+sha[:16]+'/SM_MotherRock'
    count = source['triangles']
    assert mesh['complexAsSimple'] and count == sum(s['triangles'] for s in mesh['sections'])
    normal = game.lab/'Automation/Evidence/CoolingService721/normal'
    pins = game.read(normal/'acceptance-plan.json')['options']['baseline_sources']
    sources = {k:game.lab/v for k,v in pins.items()}
    expected = game.read(normal/'static.json')['sourceHashes'].copy()
    # Keep later robot work out of this comparison with the 721 stock voyage.
    for name, archive in {
        'WayfarerEngineerPawn.cpp': root/'voyage-build/baseline721/WayfarerEngineerPawn.cpp',
        'WayfarerRobotGround.cpp': game.lab/'Tools/Vessel464/candidate/Private/WayfarerRobotGround.cpp',
        'WayfarerCrew368Audit.inl': game.lab/'Automation/Evidence/Exterior411/interrupted-host/Source/WayfarerRuntime/Private/WayfarerCrew368Audit.inl',
    }.items():
        key='WayfarerRuntime/Private/'+name
        assert game.digest(archive)==expected[key]
        sources[key]=archive
    for name in ('WayfarerOuterArt.cpp','WayfarerCavern613Audit.inl'):
        key = 'WayfarerRuntime/Private/'+name
        sources[key] = game.lab/'Plugins/WayfarerRuntime/Source'/key
        expected[key] = game.digest(sources[key])
    # The ordinary flight simulation advances in discrete steps. At a long render
    # frame the previous observer could skip the photographed position by 11 m.
    # Advance at most half a simulation step when approaching either stock pose.
    key='WayfarerRuntime/Private/WayfarerCavern613Audit.inl'
    code=sources[key].read_text(encoding='utf8')
    old='const float Dt=FMath::Min(.1f,R.GetWorld()->GetDeltaSeconds());'
    trigger='if(Frame==0 && Distance>200000)return {};'
    assert code.count(old)==code.count(trigger)==1
    stock_frames=game.read(root/'desktop-stock/baseline.json')['resolutions']
    far=[float(stock_frames[str(h)]['frames']['approach-far.png']['sample']['body'].split()[0][2:]) for h in (720,1080)]
    near=[float(stock_frames[str(h)]['frames']['approach-near.png']['sample']['body'].split()[0][2:]) for h in (720,1080)]
    assert near[0]==near[1]
    code=code.replace(old,'''float Dt=FMath::Min(.1f,R.GetWorld()->GetDeltaSeconds());
    const double PreviousRange=Site->GetComponentTransform().InverseTransformPosition(FVector::ZeroVector).Size();
    if(G.LocalSceneContext()==TEXT("belt_mine") && ((Frame==0 && PreviousRange<235000.) || (Frame==1 && PreviousRange<90000.)))
        Dt=FMath::Min(Dt,.01f);''').replace(trigger,
        f'int32 Width=0, Height=0; PC->GetViewportSize(Width,Height);\n        if(Frame==0 && Distance>(Height>=1080?{far[1]+1.0:.3f}:{far[0]+1.0:.3f}))return {{}};')
    assert code.count('Frame==1 && Distance>70000')==1
    code=code.replace('Frame==1 && Distance>70000',f'Frame==1 && Distance>{near[0]+1.0:.3f}')
    isolated=root/'voyage-build/stock-positions'/sources[key].name
    isolated.parent.mkdir(parents=True,exist_ok=True)
    isolated.write_bytes(code.encode('utf8'))
    sources[key]=isolated
    expected[key]=game.digest(isolated)
    build_dir = root/'voyage-build/721'/expected['WayfarerRuntime/Private/WayfarerCavern613Audit.inl'][:10]
    if not (build_dir/'build.json').exists():
        with reserve('build'):
            build(build_dir,721,isolated_sources=sources)
    proof = game.read(build_dir/'build.json')
    binary = build_dir/proof['binary']
    assert proof['sourceHashes'] == expected and proof['hostRestored'] and game.digest(binary) == proof['sha256']

    asset = mesh['asset']
    plan = game.lab/'Content/World428/Data/assembly.json'
    assert game.digest(plan) == game.read(root/'single-component/review.json')['sourceAssemblySHA']
    table = game.read(plan)
    row, = [r for r in table['pieces'] if r['id']=='belt_mine/foundation574/rock00']
    assert row.pop('visualAsset') == '/Game/Inspection660/SM_MineRock_Foreground'
    assert row['asset'] == '/Game/World428/RockStation613/LaunchChannel/SM_W14_MotherRock'
    row.update(asset=asset,boundsUeCm=[[coord*100 for coord in end] for end in mesh['boundsSiteM']])
    folder = folder/'voyage'
    folder.mkdir(exist_ok=True)
    # Both material instances and their textures already ship in the MAIN720 base.
    game.write(folder/'asset.json',mesh | dict(cookSinglePackageNoRefs=True))
    if not (folder/'bundle/files.json').exists():
        game.bundle(folder,Path(asset[6:]),'WholeRock'+sha[:16],assembly=table,container_name='WholeMotherRock_7_P')
    assert game.read(folder/'bundle/assembly.json') == table
    # Match the clock used by the 734 m stock captures. The 60 Hz audit
    # captures the ship roughly 11 m farther along the approach.
    run = folder/proof['sha256'][:10]/'stock-clock'/str(height)
    if not (run/'captures.json').exists():
        game.capture('Cavern615',binary=binary,folder=run,bundle_dir=folder/'bundle',height=height,
                     seed=game.lab/'Automation/Evidence/BerthContact641/terminal/shipping/720/crew-seed.json',
                     base_version=721,expected_rock_triangles=count)
    record = game.read(run/'phase-108.json')
    m = record['presentationMetrics']
    assert record['passed'] and m['berthRockPath'] == asset+'.SM_MotherRock' and m['berthRockTriangles']==count
    assert not m['rimAtBerth'] and all(m[k] for k in ('photoSurface','wallAtBerth','bridgeAtBerth','arrived','outboundStarted','manualAndResume'))
    assert m['reason']=='returned to hub'
    trace = game.read(run/'captures.json')
    assert trace['clientSha256'] == proof['sha256']
    references = game.read(root/'desktop-stock/baseline.json')['resolutions'][str(height)]['frames']
    for name in ('approach-near.png', 'berth-wide.png'):
        reference = references[name]
        sample, = [s for s in m['samples'] if s['file'] == name]
        same_view(reference['sample'], sample)
        assert game.digest(game.lab/reference['path']) == reference['sha256']
        assert game.digest(run/name) == trace['images'][name]
    print(m['berthRockPath'],m['berthRockTriangles'],m['reason'],run)


if __name__=='__main__':
    main(sys.argv[1],int(sys.argv[2]))
