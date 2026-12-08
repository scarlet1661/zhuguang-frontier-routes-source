"""MAIN212: fixed engineer rules audit build, full-map synthetic CPU checks."""
from pathlib import Path
import ctypes, datetime, hashlib, json, os, re, shutil, subprocess, sys, tempfile, uuid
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
    # Retain the existing fixed Run-Headless selector; this extends that audit.
    assert os.environ.get('WAYFARER_TRANSIT_PRESENTATION_FIXED')=='MAIN183'
    # Process-local error policy inherited only by this runner's children. Do
    # not change WER/UAC/registry or the user's other applications. Native GUI
    # exception dialogs otherwise bypass CREATE_NO_WINDOW after a .NET crash.
    ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
    cache=Path(os.environ['LOCALAPPDATA'])/'UnrealBuildTool'
    try:
        list(cache.iterdir())
        probe=cache/('wayfarer183-access-'+uuid.uuid4().hex+'.tmp')
        with probe.open('x',encoding='utf-8') as f:f.write('MAIN183 compiler-cache access probe')
        probe.unlink()
    except PermissionError as ex:
        print('Compiler cache unavailable in this execution sandbox; no .NET process started.',flush=True)
        return 10
    if '--preflight-only' in sys.argv:
        print('Compiler cache access passed; no child process started.',flush=True)
        return 0
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    retry=sys.argv[1:]==['--retry-main212']
    assert len(sys.argv)==1 or retry, "Only the fixed MAIN212 scope is accepted"
    host=Path(tempfile.gettempdir())/'WayfarerRuntimeBuild'/stamp
    if retry:
        old=read(LAB/'Automation/Evidence/EngineerRules-20261028/20261028-140348-1ff29994/status.json')
        assert old['state']=='failed' and old['productionUnchanged'] and old['task']=='MAIN212' and old['pid'] is None
        host=Path(tempfile.gettempdir())/'WayfarerRuntimeBuild/20261028-140348-1ff29994'
        assert host==Path(old['host']) and (host/'HostProject.uproject').is_file()
    evidence=LAB/'Automation/Evidence/EngineerRules-20261028'/stamp
    assert str(host).isascii() and (retry or not host.exists())
    host.mkdir(parents=True,exist_ok=retry);evidence.mkdir(parents=True)
    status=dict(task='MAIN212',contract='MAIN183',host=str(host),evidence=str(evidence),gpu=False,normalToken=True,personalSaveAccessed=False,desktopChanged=False)
    def state(**kw):status.update(kw);write(evidence/'status.json',status)
    state(state='preparing');print(json.dumps(status),flush=True)
    before=snapshot();write(evidence/'production-before.json',before)
    try:
        # Explicit reviewed source assets only; no Saved/user folders or personal data.
        for rel,digest in before.items():
            if not rel.startswith('Content/'):continue
            dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(LAB/rel,dst);assert sha(dst)==digest
        plugin=host/'Plugins/WayfarerRuntime';plugin.mkdir(parents=True,exist_ok=retry)
        shutil.copytree(LAB/'Plugins/WayfarerRuntime/Source',plugin/'Source',dirs_exist_ok=retry)
        shutil.copy2(LAB/'Plugins/WayfarerRuntime/WayfarerRuntime.uplugin',plugin)
        for rel in ('runtime-cargo-bindings.json','runtime-cabin-bindings.json','ship.json','RuntimeWorld/ship.json','SurfacePorts162/import-plan.json'):
            dest=host/'SourceData'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(LAB/'SourceData'/rel,dest)
        (host/'Automation/Evidence').mkdir(parents=True,exist_ok=retry)
        (host/'Automation/Evidence/SurfacePortArt-20261025').mkdir(exist_ok=retry)
        config=host/'Config';config.mkdir(exist_ok=retry)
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
        diagnostics=(evidence/'build.stdout.log').read_text(encoding='utf-8',errors='replace')
        assert not re.search(r'(?im)^.*\berror(?:\s+[A-Z]+\d+)?\s*:',diagnostics),'Native build emitted an error diagnostic despite successful exit'
        base=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(project),'-run=WayfarerClientAudit','-RoutePreview179','-TransitPresentation183','-FarmTrade191','-MineTrade209','-Engineer212','-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
        code=run(base+['-abslog='+str(host/'integration.log')],'integration',600)
        assert code==0,f'integration exit {code}'
        for name in ('client-integration','stellar-client','route-preview','transport-chain','transit-presentation','farm-trade','mine-trade','engineer'):
            assert read(evidence/(name+'-verification.json'))['passed'],name
        loaded=Path(read(evidence/'transit-presentation-verification.json')['moduleFile'])
        expected=plugin/'Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
        assert loaded.resolve()==expected.resolve(),'Wrong runtime module loaded'
        write(evidence/'module-identity.json',dict(path=str(loaded),sha256=sha(expected)))
        write(evidence/'build-status.json',dict(task='BuildRuntime',state='completed',exitCode=0,package=str(host),runtimeVerification=str(evidence/'client-integration-verification.json'),routeVerification=str(evidence/'route-preview-verification.json'),presentationVerification=str(evidence/'transit-presentation-verification.json')))
        state(state='completed',passed=True,exitCode=0,pid=None)
        return 0
    except BaseException as ex:state(state='failed',passed=False,error=str(ex),pid=None);raise
    finally:
        after=snapshot();write(evidence/'production-after.json',after);state(productionUnchanged=before==after)
        assert before==after,'Live project changed; inspect without reverting concurrent edits'
if __name__=='__main__':sys.exit(main())
