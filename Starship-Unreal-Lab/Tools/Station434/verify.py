"""Targeted real-map station walk/services check, isolated NullRHI with rollback."""
import ctypes,datetime,json,os,shutil,sys,time,uuid
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Station434'
sys.path.insert(0,str(LAB/'Tools'));sys.path.insert(0,str(LAB/'Tools/World279'))
import native as runner
from Workflow.resource_budget import reserve,check_ubt_trace_access
from Session370.capture import read,write,sha,sources

def main():
    ctypes.windll.kernel32.SetErrorMode(0x8003);check_ubt_trace_access(['UnrealBuildTool.dll'])
    host=runner.HOST;runner.idle(host)
    source=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    template=LAB/'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp'
    harness=host/source/'Private'/template.name
    assert (host/'processing268-marker.json').is_file() and sha(harness)==sha(template)
    out=E/'native'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f');out.mkdir(parents=True)
    before_sources=sources();write(out/'source-hashes.json',before_sources)
    code=template.read_text('utf-8-sig').split('    Check(TEXT("new and static legacy')[0]
    headers=['WayfarerGameRuntime.h','WayfarerWorld.h','WayfarerCharacter.h','WayfarerMechanisms.h','WayfarerCargoPresentation.h',
        'WayfarerFreightSecurity.h','Engine/World.h','Engine/GameInstance.h','Engine/Engine.h','EngineUtils.h','GameFramework/PlayerController.h',
        'GameFramework/CharacterMovementComponent.h','Components/CapsuleComponent.h','Components/StaticMeshComponent.h','Components/BoxComponent.h','Camera/CameraComponent.h','Misc/ScopeExit.h']
    code=''.join('#include "'+h+'"\n' for h in headers)+code
    code=code.replace('auto Finish=[&]','auto Stats=Make();auto Finish=[&]')
    code=code.replace('{"task","MAIN268"}','{"task","MAIN434"},{"metrics",Stats}')
    code=code.replace('processing268-native.json','station434-native.json')
    code=code.replace('NullRHI actual gameplay/state and durable synthetic saves; collision callback only tests finite positions, not new physical art or GPU/Slate input.',
        'Actual map capsule movement and station services with isolated saves. NullRHI: no GPU, Slate input, player manual walking or production installation acceptance.')
    code=code.replace('FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits)',
        'FPlatformMisc::GetEnvironmentVariable(TEXT("WF434_FIXTURE"))')
    code+=(HERE/'native.inl').read_text('utf8')+'\n}\n'
    (out/'harness.cpp').write_bytes(code.encode('utf8'))
    asset_host=LAB/'Automation/Work/Exterior427Assets';assets=read(E/'assets/reload.json')
    assert assets['passed'] and all(sha(asset_host/p)==h for p,h in assets['assets'].items())
    release=read(LAB/'Automation/Evidence/Outer429/build-inputs.json')
    assert release['passed'] and sha(Path(release['manifest']))==release['manifestSHA256']
    # Reuse the previous successful flight endpoint only when it was produced by this test.
    campaign=read(LAB/'Automation/Evidence/Outer425/native-current.json')
    assert campaign['passed'] and campaign['hostRestored']
    input_seed=Path(campaign['fullProof'])/'final-state.json'
    assert read(input_seed)['flight']['dock']=='outer_hub'
    write(out/'seed-provenance.json',dict(path=str(input_seed),sha256=sha(input_seed),
        receipt=str(LAB/'Automation/Evidence/Outer425/native-current.json'),personalSave=False))
    if '--station-seed' in sys.argv:
        prior=Path(sys.argv[sys.argv.index('--station-seed')+1]).resolve()
        assert prior.is_relative_to((E/'native').resolve()) and prior.name=='station-start.json'
        assert read(prior)['flight']['dock']=='outer_hub';input_seed=prior
    report=host/'Automation/Evidence/station434-native.json';assert not report.exists()
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_PROCESSING268_FIXED='MAIN268',DOTNET_CLI_TELEMETRY_OPTOUT='1',
        WF434_FIXTURE=str(host/'Automation/Verification'/('save_station434_'+uuid.uuid4().hex)),
        WF434_SEED=str(input_seed),WF434_EXPECTED=str(out/'expected-reopen.json'),WF434_STATION_START=str(out/'station-start.json'))
    engine=runner.base.ENGINE;project=str(host/'HostProject.uproject')
    build=[str(engine/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(engine/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
        'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-MaxParallelActions=3','-log='+str(out/'ubt.log')]
    run=[str(engine/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerProcessing268Audit',*runner.FLAGS]
    backup=out/'host-rollback';backup.mkdir();print(out,flush=True)
    with reserve('build',timeout=60,three_action_compile=True):
        changes={};times={}
        for p in (LAB/source).rglob('*'):
            if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
            q=host/source/p.relative_to(LAB/source)
            if not q.exists() or sha(p)!=sha(q):changes[q]=p.read_bytes();times[q]=(p.stat().st_atime_ns,p.stat().st_mtime_ns)
        changes[harness]=code.encode('utf8')
        config=host/'Config/DefaultGame.ini'
        changes[config]=config.read_bytes()+b'\n[WayfarerWorld]\nOuterRegionArt=True\nStationInterior=True\n'
        changes[host/'Content/World428/Data/assembly.json']=Path(release['manifest']).read_bytes()
        changes[host/'Content/Station434/Data/assembly.json']=(E/'assets/assembly.json').read_bytes()
        for rel in assets['assets']:
            q=host/rel;p=asset_host/rel
            if not q.exists() or sha(q)!=sha(p):changes[q]=p.read_bytes()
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
            for phase in ('walk','reopen'):
                env['WF434_MODE']=phase
                result=runner.hidden(run,host,env,phase,out)
                assert report.is_file(),'Native report missing'
                shutil.copy2(report,out/(phase+'.json'));report.unlink()
                r=read(out/(phase+'.json'))
                assert result==0 and r['passed'],[x for x in r['checks'] if not x['passed']]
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
            write(out/'host-restored.json',dict(passed=True,binaries={str(p):sha(p) for p in binaries},changedPaths=len(changes)))
    assert sources()==before_sources
    write(E/'native-current.json',dict(passed=True,folder=str(out),sources=before_sources,hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False))
    print('Station walking, services and separate-process safe reopen passed.',flush=True)

if __name__=='__main__':main()
