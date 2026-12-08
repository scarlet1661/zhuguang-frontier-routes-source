"""MAIN180 fixed additive near/far native import and reload; CPU only."""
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
    assert os.environ.get('WAYFARER_QINGHE180_FIXED')=='MAIN180'
    # Process-local error policy inherited only by this runner's children. Do
    # not change WER/UAC/registry or the user's other applications. Native GUI
    # exception dialogs otherwise bypass CREATE_NO_WINDOW after a .NET crash.
    ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
    cache=Path(os.environ['LOCALAPPDATA'])/'UnrealBuildTool'
    try:
        list(cache.iterdir())
        probe=cache/('wayfarer180-access-'+uuid.uuid4().hex+'.tmp')
        with probe.open('x',encoding='utf-8') as f:f.write('MAIN180 compiler-cache access probe')
        probe.unlink()
    except PermissionError as ex:
        print('Compiler cache unavailable in this execution sandbox; no .NET process started.',flush=True)
        return 10
    if '--preflight-only' in sys.argv:
        print('Compiler cache access passed; no child process started.',flush=True)
        return 0
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(tempfile.gettempdir())/'WayfarerQinghe180'/stamp
    evidence=LAB/'Automation/Evidence/QingheNative-20261026'/stamp
    assert str(host).isascii() and not host.exists()
    host.mkdir(parents=True);evidence.mkdir(parents=True)
    status=dict(task='MAIN180',host=str(host),evidence=str(evidence),gpu=False,normalToken=True,personalSaveAccessed=False,desktopChanged=False)
    def state(**kw):status.update(kw);write(evidence/'status.json',status)
    state(state='preparing');print(json.dumps(status),flush=True)
    before=snapshot();write(evidence/'production-before.json',before)
    try:
        import importlib.util
        spec=importlib.util.spec_from_file_location('prep',LAB/'Tools/Prepare-Qinghe180.py');prep=importlib.util.module_from_spec(spec);spec.loader.exec_module(prep);prep.prepare(host,evidence)
        parent=LAB/'Content/Wayfarer/Materials/M_PBR.uasset';dest=host/parent.relative_to(LAB);dest.parent.mkdir(parents=True);shutil.copy2(parent,dest)
        plugin=host/'Plugins/WayfarerCollisionQA';shutil.copytree(LAB/'Tools/CollisionQA',plugin)
        (host/'Automation/Evidence').mkdir(parents=True)
        project=host/'HostProject.uproject';write(project,dict(FileVersion=3,Plugins=[dict(Name='WayfarerCollisionQA',Enabled=True)]+[dict(Name=n,Enabled=False) for n in ('PythonScriptPlugin','EditorScriptingUtilities','UdpMessaging','TcpMessaging','TraceUtilities')]))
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
        code=run([str(ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+str(project),'-Plugin='+str(plugin/'WayfarerCollisionQA.uplugin'),'-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=8','-log='+str(host/'build.log')],'build',600)
        assert code==0,f'build exit {code}'
        base=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(project),'-run=WayfarerQingheQA','-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
        for name,extra in [('import',[]),('reload',['-Reload'])]:
            code=run(base+extra+['-abslog='+str(host/(name+'.log'))],name,600)
            report=host/('qinghe-'+name+'.json')
            if report.exists():shutil.copy2(report,evidence/report.name)
            assert code==0,f'{name} exit {code}'
            assert read(report)['passed']
        stage=LAB/'Staging/Qinghe180'/stamp;stage.mkdir(parents=True)
        shutil.copytree(host/'Content/Wayfarer/Runtime/Qinghe180',stage/'Content/Wayfarer/Runtime/Qinghe180')
        assets={x.relative_to(stage).as_posix():sha(x) for x in stage.rglob('*.uasset')}
        write(stage/'candidate.json',dict(task='MAIN180',assets=assets,planSha256=sha(evidence/'plan.json'),evidence=str(evidence),gpuVerified=False))
        state(retainedCandidate=str(stage))
        state(state='completed',passed=True,exitCode=0)
        return 0
    except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
    finally:
        after=snapshot();write(evidence/'production-after.json',after);state(productionUnchanged=before==after)
        assert before==after,'Live project changed; inspect without reverting concurrent edits'
if __name__=='__main__':sys.exit(main())
