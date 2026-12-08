"""MAIN180: full current map + approved Qinghe assets, fixture-only overlay, CPU."""
from pathlib import Path
import ctypes, datetime, hashlib, json, os, shutil, subprocess, sys, tempfile, uuid
LAB=Path(__file__).resolve().parents[1]
ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def snapshot():
    paths=[p for p in (LAB/'Content').rglob('*') if p.suffix in ('.uasset','.umap')]
    paths += [p for p in (LAB/'Plugins/WayfarerRuntime/Source').rglob('*') if p.is_file()]
    paths += list((LAB/'Plugins/WayfarerRuntime/Binaries/Win64').glob('*.dll'))
    paths += list((LAB/'Config').glob('Default*.ini'))
    return {p.relative_to(LAB).as_posix():sha(p) for p in paths}
def main():
    assert sys.platform=='win32' and not ctypes.windll.shell32.IsUserAnAdmin()
    assert os.environ.get('WAYFARER_QINGHE_INTEGRATION_FIXED')=='MAIN180'
    # Process-local error policy inherited only by this runner's children. Do
    # not change WER/UAC/registry or the user's other applications. Native GUI
    # exception dialogs otherwise bypass CREATE_NO_WINDOW after a .NET crash.
    ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
    cache=Path(os.environ['LOCALAPPDATA'])/'UnrealBuildTool'
    try:
        list(cache.iterdir())
        probe=cache/('wayfarer180i-access-'+uuid.uuid4().hex+'.tmp')
        with probe.open('x',encoding='utf-8') as f:f.write('MAIN180 compiler-cache access probe')
        probe.unlink()
    except PermissionError as ex:
        print('Compiler cache unavailable in this execution sandbox; no .NET process started.',flush=True)
        return 10
    if '--preflight-only' in sys.argv:
        print('Compiler cache access passed; no child process started.',flush=True)
        return 0
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(tempfile.gettempdir())/'WayfarerQingheIntegration'/stamp
    evidence=LAB/'Automation/Evidence/QingheIntegration-20261026'/stamp
    assert str(host).isascii() and not host.exists()
    host.mkdir(parents=True);evidence.mkdir(parents=True)
    status=dict(task='MAIN180',host=str(host),evidence=str(evidence),gpu=False,normalToken=True,personalSaveAccessed=False,desktopChanged=False)
    def state(**kw):status.update(kw);write(evidence/'status.json',status)
    state(state='preparing');print(json.dumps(status),flush=True)
    before=snapshot();write(evidence/'production-before.json',before)
    try:
        approval=read(LAB/'Automation/Evidence/QingheAcceptance-20261026/native-approved.json')
        STAGE=Path(approval['stage']).resolve();PLAN=Path(approval['plan']).resolve()
        assert STAGE.is_relative_to((LAB/'Staging/Qinghe180').resolve()) and PLAN.is_relative_to((LAB/'Automation/Evidence/QingheNative-20261026').resolve())
        assert sha(STAGE/'candidate.json')==approval['candidateSha256']
        receipt=read(STAGE/'candidate.json');assert receipt['planSha256']==sha(PLAN)
        for name in ('qinghe-import.json','qinghe-reload.json'):assert read(PLAN.parent/name)['passed']
        assert len(receipt['assets'])==79
        for rel,digest in receipt['assets'].items():assert sha(STAGE/rel)==digest,rel
        # Explicit reviewed source assets only; no Saved/user folders or personal data.
        for rel,digest in before.items():
            if not rel.startswith('Content/'):continue
            dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(LAB/rel,dst);assert sha(dst)==digest
        for rel,digest in receipt['assets'].items():
            dst=host/rel;assert not dst.exists();dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(STAGE/rel,dst);assert sha(dst)==digest
        plugin=host/'Plugins/WayfarerRuntime';plugin.mkdir(parents=True)
        shutil.copytree(LAB/'Plugins/WayfarerRuntime/Source',plugin/'Source')
        shutil.copy2(LAB/'Plugins/WayfarerRuntime/WayfarerRuntime.uplugin',plugin)
        source=plugin/'Source/WayfarerRuntime'
        for p in (LAB/'Tools/QingheIntegration180').glob('*.*'):shutil.copy2(p,source/'Private'/p.name)
        def patch(path,old,new):
            p=source/path;t=p.read_text(encoding='utf-8-sig');assert t.count(old)==1,(str(path),old[:100],t.count(old));p.write_text(t.replace(old,new),encoding='utf-8')
        for name in ('WayfarerWorld.cpp','WayfarerGameRuntime.cpp','WayfarerClientAuditCommandlet.cpp'):
            p=source/'Private'/name;t=p.read_text(encoding='utf-8-sig');first,rest=t.split('\n',1);p.write_text(first+'\n#include "WayfarerQingheIntegration180.h"\n'+rest,encoding='utf-8')
        # These three pre-existing source files violate UBT's first-header rule.
        # Correct include order in the fixture only; do not weaken diagnostics.
        for name in ('WayfarerCatalog','WayfarerReliabilityAudit','WayfarerSaveAuditCommandlet'):
            p=source/'Private'/(name+'.cpp');t=p.read_text(encoding='utf-8-sig');header='#include "'+name+'.h"\n';assert t.count(header)==1;p.write_text(header+t.replace(header,''),encoding='utf-8')
        patch(Path('Private/WayfarerWorld.cpp'),'if(!InitializeHangarSigns(Actors)||!InitializeSurfacePort())return false;',
              'if(!InitializeHangarSigns(Actors)||!InitializeSurfacePort()||!WFQinghe180::Install(*this))return false;')
        patch(Path('Private/WayfarerGameRuntime.cpp'),'Stations->Advance(Delta,Game->Flight.State.Dock,&Feet,Cargo->Model.Busy());Stations->UpdateSurfaceSigns(Game->Session.Data());',
              'Stations->Advance(Delta,Game->Flight.State.Dock,&Feet,Cargo->Model.Busy());Stations->UpdateSurfaceSigns(Game->Session.Data());WFQinghe180::Observe(*this);')
        patch(Path('Private/WayfarerClientAuditCommandlet.cpp'),'Set(Report,"passed",Passed);FFileHelper::SaveStringToFile(Json(Report)',
              'Passed&=WFQinghe180::Finish(*Runtime);Set(Report,"passed",Passed);FFileHelper::SaveStringToFile(Json(Report)')
        patch(Path('Private/WayfarerClientAuditCommandlet.cpp'),'int32 UWayfarerClientAuditCommandlet::Main(const FString& Params)\n{',
              'int32 UWayfarerClientAuditCommandlet::Main(const FString& Params)\n{\n    if(FParse::Param(FCommandLine::Get(),TEXT("Qinghe180ConvexOnly")))return WFQinghe180::ConvexPreflight()?0:1;')
        # The original-envelope audit must measure originals, not newly added
        # kilometre-scale station pieces. Finish independently checks every
        # original component identity and asset remains in the same hierarchy.
        patch(Path('Private/WayfarerStellarArtAudit.cpp'),'for(auto C:Parts)if(auto Primitive=Cast<UPrimitiveComponent>(C))Protected+=',
              'for(auto C:Parts)if(!C->ComponentHasTag(TEXT("Qinghe180Candidate")))if(auto Primitive=Cast<UPrimitiveComponent>(C))Protected+=')
        patch(Path('WayfarerRuntime.Build.cs'),'"RenderCore","RHI"','"RenderCore","RHI","PhysicsCore","Chaos","ChaosCore"')
        # Kilometre-scale terrain belongs to the local stellar scene. Legacy
        # saves keep the original small, simultaneously placed backgrounds.
        # Keep every original collider; do not trim terrain or change old routes.
        stellar=Path('Private/WayfarerWorldStellar.cpp')
        patch(stellar,'const bool On=!Enabled||C.Port==Id;',
              'const bool On=Part->ComponentHasTag(TEXT("Qinghe180Candidate"))?(Enabled&&C.Port==Id):(!Enabled||C.Port==Id);')
        patch(stellar,'const bool On=!ContextsEnabled||C.Port==ActiveContext;',
              'const bool On=Part->ComponentHasTag(TEXT("Qinghe180Candidate"))?(ContextsEnabled&&C.Port==ActiveContext):(!ContextsEnabled||C.Port==ActiveContext);')
        patch(stellar,'Part->SetVisibility(On&&C.Visible,false);Part->SetHiddenInGame(!On||C.Hidden,false);',
              'const bool Retired=Enabled&&Part->ComponentHasTag(TEXT("Qinghe180Replaced"));Part->SetVisibility(On&&C.Visible&&!Retired,false);Part->SetHiddenInGame(!On||C.Hidden||Retired,false);')
        patch(stellar,'Passed&=Part->IsVisible()==(On&&C.Visible)&&Part->bHiddenInGame==(!On||C.Hidden);',
              'const bool Retired=ContextsEnabled&&Part->ComponentHasTag(TEXT("Qinghe180Replaced"));Passed&=Part->IsVisible()==(On&&C.Visible&&!Retired)&&Part->bHiddenInGame==(!On||C.Hidden||Retired);')
        patch(stellar,'StellarComponents=MoveTemp(Candidate);return true;',
              'StellarComponents=MoveTemp(Candidate);for(const auto& C:StellarComponents)if(auto P=C.Component.Get();P&&P->ComponentHasTag(TEXT("Qinghe180Candidate"))){P->SetVisibility(false,false);P->SetHiddenInGame(true,false);if(auto Contact=Cast<UPrimitiveComponent>(P))Contact->SetCollisionEnabled(ECollisionEnabled::NoCollision);}return true;')

        write(evidence/'overlay-source-hashes.json',{p.relative_to(source).as_posix():sha(p) for p in source.rglob('*') if p.is_file()})
        (host/'Input').mkdir();shutil.copy2(PLAN,host/'Input/qinghe-plan.json')
        for rel in ('runtime-cargo-bindings.json','runtime-cabin-bindings.json','ship.json','RuntimeWorld/ship.json','SurfacePorts162/import-plan.json'):
            dest=host/'SourceData'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(LAB/'SourceData'/rel,dest)
        (host/'Automation/Evidence').mkdir(parents=True)
        (host/'Automation/Evidence/SurfacePortArt-20261025').mkdir()
        config=host/'Config';config.mkdir()
        sections={'[/Script/EngineSettings.GameMapsSettings]','[/Script/Engine.RendererSettings]','[/Script/WindowsTargetPlatform.WindowsTargetSettings]'}
        lines=[];keep=False
        for line in (LAB/'Config/DefaultEngine.ini').read_text(encoding='utf-8-sig').splitlines():
            if line.startswith('['):keep=line.strip() in sections
            if keep:lines.append(line)
        (config/'DefaultEngine.ini').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        lines=[];keep=False
        for line in (LAB/'Config/DefaultGame.ini').read_text(encoding='utf-8-sig').splitlines():
            if line.startswith('['):keep=line.strip()=='[WayfarerLighting]'
            if keep:lines.append(line)
        (config/'DefaultGame.ini').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        shutil.copy2(LAB/'Config/DefaultInput.ini',config)
        project=host/'HostProject.uproject';write(project,dict(FileVersion=3,Plugins=[dict(Name='WayfarerRuntime',Enabled=True)]+[dict(Name=n,Enabled=False) for n in ('PythonScriptPlugin','EditorScriptingUtilities','UdpMessaging','TcpMessaging','TraceUtilities')]))
        env=os.environ.copy()
        for k in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(k,None)
        env.update(WAYFARER_COMMANDLET='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
        def run(args,name,timeout):
            state(state=name,command=args)
            with (host/(name+'.stdout.log')).open('wb') as f:
                proc=subprocess.Popen(args,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False);state(pid=proc.pid)
                try:code=proc.wait(timeout=timeout)
                except BaseException:proc.kill();proc.wait();raise
            shutil.copy2(host/(name+'.stdout.log'),evidence/(name+'.stdout.log'))
            for p in (host/'Automation/Evidence').rglob('*.json'):
                dest=evidence/p.relative_to(host/'Automation/Evidence');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
            return code
        code=run([str(ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+str(project),'-Plugin='+str(plugin/'WayfarerRuntime.uplugin'),'-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=8','-log='+str(host/'build.log')],'build',600)
        assert code==0,f'build exit {code}'
        base=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(project),'-run=WayfarerClientAudit','-Qinghe180','-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
        code=run(base+['-Qinghe180ConvexOnly','-abslog='+str(host/'convex.log')],'convex',120)
        assert code==0 and read(evidence/'convex-preflight-verification.json')['passed'],'native convex preflight failed; full game not started'
        code=run(base+['-abslog='+str(host/'integration.log')],'integration',600)
        assert code==0,f'integration exit {code}'
        for name in ('client-integration','stellar-client','qinghe-integration'):
            assert read(evidence/(name+'-verification.json'))['passed'],name
        state(state='completed',passed=True,exitCode=0)
        return 0
    except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
    finally:
        after=snapshot();write(evidence/'production-after.json',after);state(productionUnchanged=before==after)
        assert before==after,'Live project changed; inspect without reverting concurrent edits'
if __name__=='__main__':sys.exit(main())
