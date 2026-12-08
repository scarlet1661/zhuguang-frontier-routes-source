"""Fixed MAIN250 isolated 10-shot preview, guarded ordinary-token offscreen only."""
from pathlib import Path
import sys,os,ctypes,importlib.util,json,shutil,subprocess,time,datetime
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1];sys.path.insert(0,str(LAB/'Tools'));OUT=LAB/'Automation/Evidence/Turret250-20261030';ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
def module(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
M=module('v250',LAB/'Tools/Verify-Turret248.py');G=module('guard250',LAB/'Tools/Verify-ShippingRuntime.py')
def main():
    action=sys.argv[1:];assert action in (['build'],['render']);assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
    native=M.R(OUT/'native-run.json');assert native['state']=='completed' and native['pid'] is None and native['productionUnchanged'];assert M.R(OUT/'native-buffer-review.json')['passed']
    host=Path(native['host']);assert host.parent==Path(os.environ['TEMP'])/'WayfarerRuntimeBuild' and M.R(host/'turret250-marker.json')['task']=='MAIN250'
    gpu=action==['render'];ev=OUT/('gpu-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'));ev.mkdir();before=M.snap();M.W(ev/'production-before.json',before)
    state=dict(task='MAIN250',host=str(host),evidence=str(ev),state=action[0],pid=None,installed=False,fullPlayAcceptance=False);M.W(OUT/'gpu-run.json',state)
    def put(**k):state.update(k);M.W(ev/'status.json',state);M.W(OUT/'gpu-run.json',state)
    plugin=host/'Plugins/Turret250Preview';src=plugin/'Source/Turret250Preview';project=host/'HostProject.uproject'
    if not gpu:
        src.mkdir(parents=True,exist_ok=True)
        for n in ('Turret250Preview.h','Turret250Preview.cpp'):shutil.copy2(LAB/'Tools'/n,src/n)
        (src/'Turret250Preview.Build.cs').write_text('using UnrealBuildTool; public class Turret250Preview : ModuleRules { public Turret250Preview(ReadOnlyTargetRules Target):base(Target){ PCHUsage=PCHUsageMode.UseExplicitOrSharedPCHs; PublicDependencyModuleNames.AddRange(new[]{"Core","CoreUObject","Engine","Json","Slate","SlateCore","ApplicationCore"}); PrivateDependencyModuleNames.AddRange(new[]{"RenderCore","RHI","UnrealEd"});}}','utf-8')
        M.W(plugin/'Turret250Preview.uplugin',dict(FileVersion=3,Version=1,VersionName='MAIN250',FriendlyName='Fixed Turret250 isolated QA',CanContainContent=False,Modules=[dict(Name='Turret250Preview',Type='Editor',LoadingPhase='Default')]))
        cfg=M.R(project);cfg['Plugins']=[p for p in cfg['Plugins'] if p['Name']!='Turret250Preview']+[dict(Name='Turret250Preview',Enabled=True)];M.W(project,cfg)
        sections={'[/Script/Engine.RendererSettings]','[/Script/WindowsTargetPlatform.WindowsTargetSettings]'};lines=[];keep=False
        for line in (LAB/'Config/DefaultEngine.ini').read_text('utf-8-sig').splitlines():
            if line.startswith('['):keep=line in sections
            if keep:lines.append(line)
        (host/'Config/DefaultEngine.ini').write_text('\n'.join(lines)+'\n[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n','utf-8')
        cmd=[str(ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+str(project),'-Plugin='+str(plugin/'Turret250Preview.uplugin'),'-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=8','-log='+str(ev/'build.log')]
    else:
        build=M.R(OUT/'gpu-build.json');assert build['passed'];assert all(M.sha(src/n)==M.sha(LAB/'Tools'/n) for n in ('Turret250Preview.h','Turret250Preview.cpp'))
        gate=G.wait_for_low_gpu();shutil.copy2(gate,ev/'gate.json')
        cmd=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(project),'-run=Turret250Preview','-RenderOffScreen','-AllowCommandletRendering','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-abslog='+str(ev/'render.log')]
    env=os.environ.copy();env.update(WAYFARER_COMMANDLET='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',PYTHONDONTWRITEBYTECODE='1');proc=None;load=None;obs=[];started=datetime.datetime.now().astimezone().isoformat();existing=set((host/'GPU250').glob('*/preview.json'))
    def security(n):
        pw=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe';r=subprocess.run([str(pw),'-NoProfile','-File',str(LAB/'Tools/Read-Turret250Security.ps1'),'-Since',started,'-Executable',str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),'-Output',str(ev/n)],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30);assert r.returncode==0
        d=M.R(ev/n);assert d['readable'] and all(c['readable'] and c['enabled'] for c in d['channels'].values()) and not d['firewallEvents'] and d['uacEventCount']==0
    try:
        if gpu:security('security-before.json');load=G.GpuLoad()
        with (ev/(action[0]+'.stdout.log')).open('wb') as f:
            proc=subprocess.Popen(cmd,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW);put(pid=proc.pid);print(action[0]+' PID '+str(proc.pid),flush=True);start=time.monotonic();last=start;busy=None
            while proc.poll() is None:
                assert time.monotonic()-start<900
                if gpu:
                    assert G.normal_token(G.W.HANDLE(int(proc._handle))) and G.windows(proc.pid)==0
                    snapshot=G.processes();G.require_no_authorization(snapshot,ev/'authorization.json',proc.pid);assert not G.player_activity(snapshot);assert not G.endpoints(proc.pid);assert not (LAB/'Automation/stop-shipping-acceptance').exists()
                    if time.monotonic()-last>=1:
                        sample=load.sample(proc.pid);obs.append(sample);last=time.monotonic()
                        if sample['externalBusyPercent']>40:
                            if busy is None:busy=last
                            assert last-busy<15
                        else:busy=None
                time.sleep(.2)
            assert proc.returncode==0,proc.returncode
        if gpu:
            security('security-after.json');reports=list(set((host/'GPU250').glob('*/preview.json'))-existing);assert len(reports)==1
            for p in reports[0].parent.iterdir():shutil.copy2(p,ev/p.name)
            report=M.R(ev/'preview.json');assert report['rendered'] and len(report['images'])==10;put(state='rendered',passed=True,visualInspectionPending=True)
        else:put(state='built',passed=True);M.W(OUT/'gpu-build.json',state)
    except BaseException as ex:put(state='failed',passed=False,error=str(ex));raise
    finally:
        if proc and proc.poll() is None:proc.kill();proc.wait()
        if load:load.close();M.W(ev/'gpu-observations.json',obs)
        put(pid=None,productionUnchanged=M.snap()==before)
if __name__=='__main__':main()
