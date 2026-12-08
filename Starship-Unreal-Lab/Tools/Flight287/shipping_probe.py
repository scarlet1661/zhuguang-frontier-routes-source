"""Prepare an unpublished instrumented executable without re-cooking unchanged 286 assets."""
import ctypes, importlib.util, os, shutil, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'World279'))
import package
from shipping import base, flight, LAB, E, HOST, SOURCE, guard, sha, read, write
OUT=E/'Dock287-20261101/shipping'
OLD=E/'Flight286-20261101/normal-r2'
TIMING=False
MOTION=None
EXE=Path('WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def build():
    proof_path=E/'Dock288-20261101/native.json' if TIMING or MOTION else OUT.parent/'native.json'
    assert read(proof_path)['passed']
    assert not (OUT/'ready.json').exists()
    package.native.idle(HOST)
    prior=read(E/'World279-20261101/plan.json')
    assert prior['revision']==2 and flight.hashes(HOST)==prior['hostCode'] and sha(HOST/'Config/DefaultGame.ini')==prior['config']
    revision=getattr(MOTION,'version',291)
    old=read((E/'Dock288-20261101/normal' if revision==292 else OLD)/'plan.json')['sourceChanges']
    sources=flight.hashes(LAB)
    dock='WayfarerRuntime/Private/WayfarerFlight.cpp'
    proof=read(proof_path)
    accepted={**old,dock:proof['sourceSHA']}
    if 'headerSHA' in proof:accepted['WayfarerRuntime/Public/WayfarerFlight.h']=proof['headerSHA']
    if MOTION and revision==292:
        accepted=MOTION.source_changes()
        frozen=OUT.parent/'reviewed-source'
        assert all(sha(frozen/k)==v for k,v in accepted.items())
        sources=dict(prior['code'],**accepted)
    elif MOTION:
        before=read(OUT.parent/'before.json')
        assert len(before)==5 and all(v==accepted.get(k,prior['code'][k]) for k,v in before.items())
        accepted.update({k:sources[k] for k in before})
    assert {k for k in sources if sources[k]!=prior['code'][k]}==set(accepted)
    assert all(sources[k]==digest for k,digest in accepted.items())
    module=HOST/SOURCE
    inc=module/'WayfarerRuntime/Private/FlightRuntime.inl'
    s=inc.read_text('utf-8-sig')
    s=once(s,'auto& G=*R.Game;', '''FString Locked;FParse::Value(FCommandLine::Get(),TEXT("Dock287View="),Locked);
    const bool Lock=Locked==TEXT("external")||Locked==TEXT("cockpit");
    auto& G=*R.Game;''')
    s=once(s,'if(Phase==35){R.Execute', '''if(Lock && Locked==TEXT("external"))Check(TEXT("choose actual chase viewpoint"),Press(P,EKeys::V)&&P.External);
        if(Phase==35){R.Execute''')
    s=once(s,'const FString Label=','FString Label=')
    s=once(s,'if(!T.Pending&&!T.Captured.Contains(Label)', '''const bool FinishLeg=Phase==36&&T.Step==2&&(Snapshot.Phase==TEXT("exit")||Snapshot.Phase==TEXT("orbital_arrive")||!G.Flight.State.StellarTransfer);
    if(Lock && FinishLeg){
        const double Spacing=G.Flight.Docking?.25:!G.Flight.State.StellarTransfer?.75:2.;
        Label+=FString::Printf(TEXT("-burst-%d"),FMath::FloorToInt((T.Time-T.PhaseAt)/Spacing));
    }
    if(!T.Pending&&!T.Captured.Contains(Label)''')
    s=once(s,'{"world278",ObserveWorld278(R,*PC)}','{"dockDistanceM",G.Flight.Distance()},{"speedMps",G.Flight.Speed},{"docking",G.Flight.Docking},{"flightView",Locked},{"world278",ObserveWorld278(R,*PC)}')
    s=once(s,'if(!T.Pending&&T.Time-T.ViewAt>6','if(!Lock&&!T.Pending&&T.Time-T.ViewAt>6')
    if proof['task']=='MAIN288':
        s=once(s,'if(Phase==35){\n        if(T.Step==0','''// Optional third, fixed-view pass uses the player's bound X and C actions.
    static bool BrakeIssued=false,Resumed=false;static double StopTime=0,BrakeSpeed=0;
    static FVector3f BrakeStart,ApproachDirection;
    const bool CheckBrake=Phase==36 && FParse::Param(FCommandLine::Get(),TEXT("Dock288Brake"));
    if(CheckBrake && !BrakeIssued && G.Flight.Docking && G.Flight.Distance()<30 && G.Flight.Speed>12){
        BrakeStart=G.Flight.State.Position;BrakeSpeed=G.Flight.Speed;
        ApproachDirection=(FWayfarerFlight::Port(G.Flight.Destination)-BrakeStart).GetSafeNormal();
        Check(TEXT("X while backing into berth"),P.Seated||P.External);
        Check(TEXT("player brake exits auto-docking"),Press(P,EKeys::X)&&!G.Flight.Docking);
        BrakeIssued=true;
    }else if(CheckBrake && BrakeIssued && !Resumed && G.Flight.Speed==0){
        if(StopTime==0)StopTime=T.Time;
        if(T.Time-StopTime>=1.){
            const FVector3f Travel=G.Flight.State.Position-BrakeStart;
            const double Along=Travel.Dot(ApproachDirection);
            Check(TEXT("astern brake stays on approach without premature dock"),G.Session.Dock().IsEmpty()&&FMath::Abs(Along-BrakeSpeed*BrakeSpeed/40.)<.03);
            Check(TEXT("C restores local navigation after astern stop"),Press(P,EKeys::C));Resumed=true;
        }
    }
    if(Phase==35){
        if(T.Step==0''')
        s=once(s,'Check(TEXT("complete freight settlement after in-flight process reopen")','if(CheckBrake)Check(TEXT("astern interruption and recovery both exercised"),BrakeIssued&&Resumed);Check(TEXT("complete freight settlement after in-flight process reopen")')
    if TIMING:
        s=once(s,'static FState T;', '''static FState T;
    const bool Timing=FParse::Param(FCommandLine::Get(),TEXT("WorkflowTiming"));
    static TArray<double> FrameMs; static double Prior=0;
    if(Timing){const double Now=FPlatformTime::Seconds();if(Prior>0&&T.Time>2)FrameMs.Add((Now-Prior)*1000.);Prior=Now;}
    auto Percentile=[&](double Q){if(FrameMs.IsEmpty())return 0.;FrameMs.Sort();return FrameMs[FMath::Clamp(FMath::CeilToInt(Q*FrameMs.Num())-1,0,FrameMs.Num()-1)];};''')
        s=once(s,'{"images",T.Images}','{"timingOnly",Timing},{"frameCount",FrameMs.Num()},{"p50Ms",Percentile(.50)},{"p95Ms",Percentile(.95)},{"p99Ms",Percentile(.99)},{"images",T.Images}')
        s=once(s,'if(!T.Pending&&!T.Captured.Contains(Label)','if(!Timing&&!T.Pending&&!T.Captured.Contains(Label)')
    src=frozen if MOTION and revision==292 else LAB/SOURCE
    changed={module/k:(src/k).read_bytes() for k in accepted}
    if MOTION:s=MOTION.instrument(s,changed,module,once)
    changed[inc]=s.encode('utf-8')
    prev={p:p.read_bytes() for p in changed}
    binroot=HOST/'Binaries/Win64'; files=list(binroot.glob('WayfarerCandidate-Win64-Shipping.*'))
    source_exe=binroot/EXE.name
    static=read(OLD/'static.json')
    original_exe=read(E/'Dock288-20261101/normal/static.json') if TIMING or MOTION else static
    assert files and sha(source_exe)==original_exe['hashes'][EXE.as_posix()]
    OUT.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='qa287-ship-revert-') as tmp:
        backup=Path(tmp)
        assert backup.resolve().parent==Path(tempfile.gettempdir()).resolve()
        for p in files:shutil.copy2(p,backup/p.name)
        try:
            for p,v in changed.items():p.write_bytes(v)
            buildargs=[str(base.ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(base.ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'WayfarerCandidate','Win64','Shipping','-Project='+str(HOST/'WayfarerCandidate.uproject'),'-NoHotReload','-NoXGE','-NoUBA','-MaxParallelActions=3','-log='+str(OUT/'ubt.log')]
            sys.path.insert(0,str(HERE.parent))
            from Workflow.resource_budget import reserve
            with reserve('build',timeout=30 if MOTION else 1800,three_action_compile='-MaxParallelActions=3' in buildargs):
                assert package.native.hidden(buildargs,HOST,dict(os.environ,DOTNET_CLI_TELEMETRY_OPTOUT='1'),'build',OUT)==0
            base.manifest(source_exe);data=source_exe.read_bytes()
            assert 'Dock287View='.encode('utf-16le') in data
            assert all(m.encode() not in data and m.encode('utf-16le') not in data for m in ['Control listening on port','Trace.Send','ToggleChannels','UdpMessaging','TcpMessaging'])
            shutil.copy2(source_exe,OUT/EXE.name)
        finally:
            for p,v in prev.items():p.write_bytes(v)
            for p in files:shutil.copy2(backup/p.name,p);assert sha(p)==sha(backup/p.name)
    assert flight.hashes(HOST)==prior['hostCode']
    write(OUT/'ready.json',dict(testOnly=True,installed=False,config=prior['config'],runtime=sources[dock],task=f'MAIN{revision}' if MOTION else proof['task'],sourceChanges=accepted,
        exeSHA=sha(OUT/EXE.name),assetManifestSHA=sha(OLD/'static.json'),gpuVerified=False,views=['cockpit','external']))
def render(view,height,brake=False,replay=False):
    assert view in ('cockpit','external') and height in (1080,720)
    plan=read(OUT/'ready.json')
    assert not brake or plan.get('task') in ('MAIN288','MAIN291','MAIN292')
    assert plan['testOnly'] and sha(OUT/EXE.name)==plan['exeSHA'] and sha(OLD/'static.json')==plan['assetManifestSHA']
    players=guard.player_activity(guard.processes())
    if players:
        write(OUT/'gpu-deferred.json',dict(players=players,clientStarted=False,requestedView=view,height=height))
        print('GPU deferred: player active. No test started.');return
    # Copy only the release program whitelist to a disposable, unique sandbox.
    static=read(OLD/'static.json');root=Path(static['root'])
    if plan.get('task')=='MAIN292':
        assert root==LAB/'Builds/Wayfarer-Desktop-292/Windows' and static['version']==292 and not static['testOnly'] and static['sourceMaterial']==read(OUT.parent/'material/installed.json')['installed']
    else:
        assert root==LAB/('Builds/Wayfarer-Playable-288/Windows' if MOTION else 'Builds/Wayfarer-Playable-286-r2/Windows') and len(static['hashes'])==32
    # Launch auditing accepts only executable paths under Builds. Keep evidence
    # separate from the temporary program and its synthetic user directory.
    builds=LAB/'Builds'
    with tempfile.TemporaryDirectory(prefix='Dock287-test-',dir=builds) as unique:
        d=Path(unique)
        assert d.resolve().parent==builds.resolve() and d.name.startswith('Dock287-test-')
        dest=d/'Windows'; h={}
        for k,v in static['hashes'].items():
            rel=Path(k);assert not rel.is_absolute() and '..' not in rel.parts and 'playerdata' not in k.lower()
            if k in ('逐光.exe','开始游玩.txt','WayfarerCandidate.exe'):continue
            a=OUT/EXE.name if rel==EXE else root/rel;b=dest/rel
            assert sha(a)==(plan['exeSHA'] if rel==EXE else v)
            b.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(a,b);h[k]=sha(b)
        audit=OUT/(view+'-'+str(height)+('-brake' if brake else ''));audit.mkdir(exist_ok=True)
        write(audit/'static.json',dict(passed=True,root=str(dest),exe=str(dest/EXE),hashes=h,testOnly=True))
        write(audit/'plan.json',dict(task=plan.get('task','MAIN287')))
        spec=importlib.util.spec_from_file_location('capture287',HERE.parent/'Flight275/render.py')
        runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
        runner.OUT=audit;runner.paths=lambda:(None,d)
        try:runner.run(height,view,brake,replay,timing=TIMING,processing_seed=MOTION.seed() if MOTION else None)
        finally:
            receipt=audit/f'shipping-{height}.json'
            if receipt.is_file() and Path(read(receipt)['candidate'])==d:
                f=Path(read(receipt)['fixture'])
                assert f.parent==dest/'WayfarerCandidate/Automation/Verification'
                if f.is_dir():
                    archive=audit/f.name;archive.mkdir()
                    for p in f.rglob('*'):
                        if not p.is_file():continue
                        if p.suffix.lower()=='.png':
                            retained=Path(read(receipt)['output'])/p.name
                            if retained.is_file() and sha(retained)==sha(p):continue
                        copy=archive/p.relative_to(f);copy.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,copy)
    final=read(Path(read(receipt)['output'])/'phase-36.json')
    if TIMING:
        m=final['presentationMetrics']
        assert m['timingOnly'] and m['frameCount']>100 and 0<m['p50Ms']<=m['p95Ms']<=m['p99Ms'] and not m['images']
        image_run=read(E/f'Dock288-20261101/shipping/{view}-1080-brake/shipping-1080.json')
        timing_run=read(receipt)
        seed=read(E/'Dock288-20261101/shipping/midflight/receipt.json')
        assert image_run['lockedView']==timing_run['lockedView'] and image_run['resolution']==timing_run['resolution']
        assert read(Path(seed['phase35']))['passed'] and timing_run['replayedPhase35']==seed['phase35']
        if image_run.get('replayedPhase35'):assert image_run['replayedPhase35']==seed['phase35']
        assert any(c['pass'] and 'freight settlement' in c['name'] for c in final['checks'])
        save_metrics={k:m[k] for k in ('timingOnly','frameCount','p50Ms','p95Ms','p99Ms')}
        write(OUT/'timing.json',dict(save_metrics,seed=seed['hashes'],view=view,resolution=timing_run['resolution'],
            timingOutput=timing_run['output'],pictureOutput=image_run['output'],rawCaptures=len(m['images']),passed=True))
        return
    frames=[f for f in final['presentationMetrics']['images'] if f['docking']]
    assert len(frames)>=12 and all(f['external']==(view=='external') for f in frames)
    assert max(f['speedMps'] for f in frames)>21 and min(f['dockDistanceM'] for f in frames)<2
if __name__=='__main__':
    if sys.argv[1:2]==['--timing']:
        TIMING=True;OUT=E/'Workflow290/shipping';del sys.argv[1]
    if sys.argv[1:2]==['--takeover']:
        OUT=E/'Dock288-20261101/shipping';del sys.argv[1]
    if sys.argv[1:]==['build']:build()
    elif len(sys.argv)>=4 and sys.argv[1]=='render' and set(sys.argv[4:])<={'brake','replay'}:
        render(sys.argv[2],int(sys.argv[3]),'brake' in sys.argv[4:],'replay' in sys.argv[4:])
    else:raise SystemExit('[--takeover] build | render cockpit|external 1080|720 [brake] [replay]')
