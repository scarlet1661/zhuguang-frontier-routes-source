"""Real Unreal geometry checks in the existing isolated NullRHI host; no player profiles."""
import ctypes, datetime, json, os, shutil, sys, time, uuid
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;TOOLS=LAB/'Tools'
sys.path.insert(0,str(TOOLS/'World279'));sys.path.insert(0,str(TOOLS))
import native as runner
from Workflow.resource_budget import reserve, check_ubt_trace_access
from Session370.capture import sha, read, write, sources

def main():
    sun='--sun' in sys.argv
    journey='--journey' in sys.argv
    resume='--resume-journey' in sys.argv
    startup='--outer-startup' in sys.argv
    outer='--outer-art' in sys.argv or startup
    horizon='--horizon' in sys.argv
    manual_arrival='--manual-arrival' in sys.argv
    manual='--manual' in sys.argv or manual_arrival
    assert sum((journey,resume,outer,horizon,manual,sun))<=1
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host)
    source=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    template=TOOLS/'Processing268/WayfarerProcessing268AuditCommandlet.cpp'
    harness=host/source/'Private'/template.name
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(template)
    out=LAB/('Automation/Evidence/Sun431/native' if sun else 'Automation/Evidence/Planet428/native')/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    out.mkdir(parents=True);before_sources=sources();write(out/'source-hashes.json',before_sources)
    code=template.read_text('utf-8-sig').split('    Check(TEXT("new and static legacy')[0]
    code='#include "ProceduralMeshComponent.h"\n#include "WayfarerWorldReference.h"\n#include "WayfarerPlanetSurface.h"\n#include "WayfarerPlanetTerrain.h"\n#include "Engine/World.h"\n#include "Components/PrimitiveComponent.h"\n#include "Components/StaticMeshComponent.h"\n'+code
    code=code.replace('auto Finish=[&]','auto Stats=Make();auto Finish=[&]')
    code=code.replace('{"task","MAIN268"}','{"task","MAIN428"},{"metrics",Stats}')
    code=code.replace('processing268-native.json','planet428-native.json')
    code=code.replace('NullRHI actual gameplay/state and durable synthetic saves; collision callback only tests finite positions, not new physical art or GPU/Slate input.',
        'NullRHI native geometry/orbital-anchor checks only; no complete planet flight, walking collision, GPU acceptance or production installation yet.')
    code=code.replace('FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)',
        'FPlatformMisc::GetEnvironmentVariable(TEXT("WF428_FIXTURE"))')
    if journey or resume or outer or manual or sun:
        code='#include "WayfarerGameRuntime.h"\n#include "WayfarerWorld.h"\n#include "WayfarerCharacter.h"\n#include "WayfarerSmoothFlight.h"\n#include "WayfarerMechanisms.h"\n#include "WayfarerCargoPresentation.h"\n#include "WayfarerFreightSecurity.h"\n#include "Engine/GameInstance.h"\n#include "Engine/Engine.h"\n#include "EngineUtils.h"\n#include "GameFramework/PlayerController.h"\n#include "Misc/ScopeExit.h"\n'+code
        code=code.replace('NullRHI native geometry/orbital-anchor checks only; no complete planet flight, walking collision, GPU acceptance or production installation yet.',
            'NullRHI actual game map, planetary candidate and synthetic freight/recovery only; no rendered visual or manual user-input acceptance, installation or general planetary free-flight claim.')
    if sun:
        code='#include "WayfarerFlightVisuals.h"\n#include "Components/DirectionalLightComponent.h"\n'+code
        code=code.replace('{"task","MAIN428"}','{"task","MAIN431"}')
        code=code.replace('NullRHI actual game map, planetary candidate and synthetic freight/recovery only; no rendered visual or manual user-input acceptance, installation or general planetary free-flight claim.',
            'NullRHI actual game map sun direction, ship attitude, frozen/free-look presentation and teardown only; no GPU or production acceptance.')
    snippet=TOOLS/'Sun431/native.inl' if sun else TOOLS/'Outer429/native.inl' if startup else HERE/('manual.inl' if manual else 'horizon.inl' if horizon else 'outer.inl' if outer else 'resume.inl' if resume else 'journey.inl' if journey else 'native.inl')
    code+=snippet.read_text('utf8')+'\n}\n'
    report=host/'Automation/Evidence/planet428-native.json';assert not report.exists()
    engine=runner.base.ENGINE;project=str(host/'HostProject.uproject')
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',
        WF428_FIXTURE=str(host/'Automation/Verification'/('save_planet428_'+uuid.uuid4().hex)),DOTNET_CLI_TELEMETRY_OPTOUT='1')
    if manual:
        from Outer425.capture import seed
        fixture=Path(env['WF428_FIXTURE']+'_manual');fixture.mkdir()
        if manual_arrival:
            previous=LAB/'Automation/Evidence/Planet428/native/20261110-155030-906093'
            result=read(previous/'manual.json')
            assert read(previous/'source-hashes.json')==before_sources
            assert [x['name'] for x in result['checks'] if not x['passed']]==['rejoin completes original colony landing and boarding mechanisms']
            prior=Path(result['fixtures']+'_manual')/'campaign-unreal.json'
            state=__import__('json').loads(read(prior)['payload'])
            assert state['flight']['dock']=='agri_surface'
            shutil.copy2(prior,fixture/prior.name);env['WF428_MANUAL_ARRIVAL_ONLY']='1'
            write(out/'manual-seed.json',dict(source=str(prior),sha256=sha(prior),fixture=str(fixture),reusedChecks=str(previous/'manual.json')))
        else:
            shutil.copy2(seed(),fixture/'seed-raw.json')
            write(out/'manual-seed.json',dict(source=str(seed()),sha256=sha(seed()),fixture=str(fixture)))
    if outer:
        ready=LAB/'Automation/Evidence/Planet428/outer-ready'
        receipt=read(ready/'receipt.json');assert receipt['passed'] and receipt['assemblySha256']==sha(ready/'assembly.json')
        assert all(sha(host/p)==h for p,h in receipt['assets'].items())
        env['WF428_OUTER_MANIFEST']=str(ready/'assembly.json')
    if sun:
        from Outer425.capture import seed
        env['WF429_SEED']=str(seed())
    if startup:
        from Outer425.capture import seed
        release=read(LAB/'Automation/Evidence/Outer429/build-inputs.json')
        assert release['passed'] and release['geometryUnchanged'] and sha(Path(release['manifest']))==release['manifestSHA256']
        env['WF429_SEED']=str(seed());env['WF429_EXPECTED']=str(out/'expected-reopen.json')
    if resume:
        # Exact synthetic failure checkpoint; never search or load user profiles.
        previous=LAB/'Automation/Evidence/Planet428/native/20261110-141735-526316'
        seed=host/'Automation/Verification/save_flight256_21AC41FC45D3FBE9B184D19EC50E72EA/campaign-unreal.json'
        assert read(previous/'journey.json')['passed'] is False
        state=json.loads(read(seed)['payload'])
        assert state['voyage']['interception']['phase']=='decision' and state['destination']=='mine_surface'
        fixture=Path(env['WF428_FIXTURE']);fixture.mkdir()
        shutil.copy2(seed,fixture/seed.name)
        write(out/'resume-source.json',dict(source=str(seed),sha256=sha(seed),previous=str(previous),fixture=str(fixture)))
    build=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
        'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    run=[str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS]
    print(out,flush=True)
    backup=out/'host-rollback';backup.mkdir()
    with reserve('build',timeout=60,three_action_compile=True):
        changes={};times={}
        for p in (LAB/source).rglob('*'):
            if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
            q=host/source/p.relative_to(LAB/source)
            if not q.is_file() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        plugin=Path('Plugins/WayfarerRuntime/WayfarerRuntime.uplugin');changes[host/plugin]=(LAB/plugin).read_bytes()
        changes[harness]=code.encode('utf8')
        if sun:
            config=host/'Config/DefaultGame.ini'
            changes[config]=config.read_bytes()+b'\n[WayfarerFlightVisuals]\nEnabled=True\n[WayfarerFlightExperience]\nWorldReferences=True\n'
        if startup:
            config=host/'Config/DefaultGame.ini';manifest=host/'Content/World428/Data/assembly.json'
            changes[config]=config.read_bytes()+b'\n[WayfarerWorld]\nOuterRegionArt=True\n'
            changes[manifest]=Path(release['manifest']).read_bytes()
        if journey:
            # Extend the existing real-map flight journey only in this host.
            # Source geometry tests above remain reused, not rerun here.
            audit=LAB/source/'Private/WayfarerSmoothFlightAudit.cpp'
            text=audit.read_text('utf-8-sig')
            old='const TArray<FString> Orders={TEXT("relief"),TEXT("surface_supply")},Targets={TEXT("haven"),TEXT("agri_surface")};'
            assert text.count(old)==1
            text=text.replace(old,'const TArray<FString> Orders={TEXT("relief"),TEXT("surface_supply"),TEXT("mine_food"),TEXT("mine_ore")},Targets={TEXT("haven"),TEXT("agri_surface"),TEXT("mine_surface"),TEXT("haven")};')
            changes[host/source/'Private/WayfarerSmoothFlightAudit.cpp']=text.encode('utf8')
        before={p:p.read_bytes() if p.exists() else None for p in changes}
        stamps={p:(p.stat().st_atime_ns,p.stat().st_mtime_ns) for p in changes if p.exists()}
        binaries=[p for p in [*(host/'Plugins/WayfarerRuntime/Binaries/Win64').glob('UnrealEditor*'),host/'Binaries/Win64/UnrealEditor.target'] if p.is_file()]
        assert len(binaries)>=3
        for p in binaries:shutil.copy2(p,backup/p.name)
        try:
            for p,data in changes.items():
                p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data)
                if p in times:os.utime(p,ns=times[p])
            if runner.hidden(build,host,env,'compile',out):raise RuntimeError('Build failed: '+str(out/'ubt.log'))
            phases=['sun'] if sun else ['disabled','malformed','startup','reopen'] if startup else ['resume','reopen'] if resume else ['manual' if manual else 'horizon' if horizon else 'outer' if outer else 'journey' if journey else 'geometry']
            for phase in phases:
                if startup:
                    env['WF429_MODE']=phase
                    config.write_bytes(changes[config]+(b'\n[WayfarerWorld]\nOuterRegionArt=False\n' if phase=='disabled' else b''))
                    data=json.loads(changes[manifest])
                    if phase=='malformed':data['pieces'][-1]['asset']='/Game/World428/Missing/Missing'
                    write(manifest,data)
                env['WF428_CONFIRM']='1' if phase=='reopen' else '0'
                result=runner.hidden(run,host,env,phase,out)
                assert report.is_file(),'Native report missing'
                shutil.copy2(report,out/(phase+'.json'));report.unlink()
                r=read(out/(phase+'.json'))
                assert result==0 and r['passed'],[x for x in r['checks'] if not x['passed']]
                if resume and phase=='resume':env['WF428_EXPECTED']=json.dumps(r['metrics']['finalState'],ensure_ascii=False,separators=(',',':'))
        finally:
            for p,data in before.items():
                if data is None:p.unlink(missing_ok=True)
                else:p.write_bytes(data);os.utime(p,ns=stamps[p])
            for p in binaries:
                for attempt in range(20):
                    try:shutil.copy2(backup/p.name,p);break
                    except OSError:
                        if attempt==19:raise
                        time.sleep(.5)
                assert sha(p)==sha(backup/p.name)
            write(out/'host-restored.json',dict(passed=True,files={str(p):sha(p) for p in binaries}))
    assert sources()==before_sources
    write(LAB/('Automation/Evidence/Sun431' if sun else 'Automation/Evidence/Planet428')/('outer-startup-current.json' if startup else 'manual-current.json' if manual else 'horizon-current.json' if horizon else 'outer-current.json' if outer else 'resume-current.json' if resume else 'journey-current.json' if journey else 'native-current.json'),dict(folder=str(out),sources=before_sources,
        passed=True,scope='native_actual_sun_alignment_and_teardown' if sun else 'native_saved_manual_arrival_only' if manual_arrival else 'native_offroute_manual_pause_save_rejoin' if manual else 'native_outer_assembly_collision' if outer else 'native_remaining_journey_and_process_reopen' if resume else 'native_full_game_journey' if journey else 'native_geometry_only',hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False))
    print('Native '+('scene sun alignment' if sun else 'outer assembly' if outer else 'remaining journey and reopen' if resume else 'full-game journey' if journey else 'planetary geometry')+' passed. GPU integration and production release remain pending.',flush=True)

if __name__=='__main__':main()
