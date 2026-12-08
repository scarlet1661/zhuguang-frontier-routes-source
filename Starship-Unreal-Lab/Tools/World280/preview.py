"""Fixed 280 native LOD diagnostics. No gameplay, native window, or personal save."""
import sys,os,ctypes,shutil,subprocess,time,datetime,math
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
from trial import LAB,OUT,ART,B,G,R,W,sha
from native_run import HOST
HERE=Path(__file__).resolve().parent
ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')

def gate():
    d=dict(approved=False,players=[],samples=[],requiredIdleSeconds=20,maxExternalPercent=15)
    meter=G.GpuLoad();idle=None;t=time.monotonic()
    try:
        while time.monotonic()-t<75:
            ps=G.processes();G.require_no_authorization(ps,OUT/'gpu-authorization.json')
            d['players']=G.player_activity(ps);s=meter.sample();d['samples'].append(s)
            if d['players'] or (LAB/'Automation/stop-shipping-acceptance').exists():break
            now=time.monotonic()
            if s['externalBusyPercent']<=15:
                if idle is None:idle=now
                if now-idle>=20:d['approved']=True;break
            else:idle=None
            time.sleep(1)
    finally:meter.close();W(OUT/'gpu-gate.json',d)
    return d['approved']

def prepare_plan():
    # Exact requested eye and target, no-roll rotation with target at the upper-right.
    C=np.array([29350.,892.,9.]);Q=np.array([-1284.,892.,9.]);f=960/math.tan(math.radians(26))
    d=np.array([941.,529.,f]);d/=np.linalg.norm(d);v=(Q-C)/np.linalg.norm(Q-C)
    pitch=math.asin(v[2]/math.hypot(d[1],d[2]))-math.atan2(d[1],d[2]);a=d[2]*math.cos(pitch)-d[1]*math.sin(pitch)
    yaw=math.atan2(v[1],v[0])-math.atan2(-d[0],a)
    ue=lambda p:(np.array(p)[[1,0,2]]*100).tolist()
    rot=[math.degrees(pitch),90-math.degrees(yaw),0]
    rows=[]
    for lod in (0,1):
        rows.append(dict(id=f'requested-mask-lod{lod}',eyeCm=ue(C),rotation=rot,hfov=52,lod=lod,mask=True,pointCm=ue(Q),lowerPointCm=ue(Q+[0,0,12.079])))
    # Largest independently checked skyline is LOD2 at this native orientation.
    C=np.array([108000.,4325.,184.]);ctr=np.array([0.,4325.,0.]);v=ctr-C;v[2]=0
    syaw=90-math.degrees(math.atan2(v[1],v[0]))
    for lod in (0,2):rows.append(dict(id=f'skyline-mask-lod{lod}',eyeCm=ue(C),rotation=[0,syaw,0],hfov=52,lod=lod,mask=True))
    # PBR at the requested camera is illustrative only; color/atmosphere acceptance is separate.
    for lod in (0,1):rows.append(dict(id=f'requested-pbr-lod{lod}',eyeCm=[89200,2935000,900],rotation=rot,hfov=52,lod=lod,mask=False))
    rows.append(dict(rows[0],id='positive-control-far-w-plus100m',positiveControl=True))
    W(HOST/'Input280/preview-plan.json',dict(task='MAIN280',shots=rows))
    W(OUT/'preview-plan.json',dict(task='MAIN280',shots=rows))

def main():
    action=sys.argv[1];assert action in ('build','render','gate') and G.normal_token(G.kernel.GetCurrentProcess())
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    if action=='gate':print('GPU idle' if gate() else 'GPU deferred');return
    e=OUT/(action+'-'+datetime.datetime.now().strftime('%H%M%S'));e.mkdir()
    plugin=HOST/'Plugins/Mining280Preview';src=plugin/'Source/Mining280Preview';project=HOST/'HostProject.uproject'
    # Read-only host-use check before any native mutation or launch.
    q=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',"Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('UnrealEditor.exe','UnrealEditor-Cmd.exe','dotnet.exe')} | Select-Object -ExpandProperty CommandLine"],capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    assert str(HOST).lower() not in q.stdout.decode(errors='replace').lower()
    if action=='build':
        src.mkdir(parents=True,exist_ok=True)
        for n in ('Mining280Preview.h','Mining280Preview.cpp'):shutil.copy2(HERE/n,src/n)
        (src/'Mining280Preview.Build.cs').write_text('using UnrealBuildTool; public class Mining280Preview : ModuleRules { public Mining280Preview(ReadOnlyTargetRules Target):base(Target){PCHUsage=PCHUsageMode.UseExplicitOrSharedPCHs;PublicDependencyModuleNames.AddRange(new[]{"Core","CoreUObject","Engine","Json","Slate","SlateCore","ApplicationCore"});PrivateDependencyModuleNames.AddRange(new[]{"RenderCore","RHI","UnrealEd"});}}','utf-8')
        W(plugin/'Mining280Preview.uplugin',dict(FileVersion=3,Version=1,VersionName='MAIN280',FriendlyName='Fixed mining diagnostic',CanContainContent=False,Modules=[dict(Name='Mining280Preview',Type='Editor',LoadingPhase='Default')]))
        if not (OUT/'host-project-before.json').exists():shutil.copy2(project,OUT/'host-project-before.json')
        cfg=R(project);cfg['Plugins']=[p for p in cfg['Plugins'] if p['Name']!='Mining280Preview']+[dict(Name='Mining280Preview',Enabled=True)];W(project,cfg)
        cmd=[str(ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+str(project),'-Plugin='+str(plugin/'Mining280Preview.uplugin'),'-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=6','-log='+str(e/'build.log')]
    else:
        assert R(OUT/'preview-build.json')['passed'] and R(OUT/'native-run.json')['passed']
        assert all(sha(src/n)==sha(HERE/n) for n in ('Mining280Preview.h','Mining280Preview.cpp'))
        if not gate():print('GPU deferred; no rendering launched',flush=True);return
        prepare_plan()
        cmd=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(project),'-run=Mining280Preview','-RenderOffScreen','-AllowCommandletRendering','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-abslog='+str(e/'render.log')]
    env=os.environ.copy();env.update(WAYFARER_COMMANDLET='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
    p=None;meter=None;obs=[];existing=set((HOST/'GPU280').glob('*/preview.json'));before=B.snapshot();state=dict(action=action,passed=False,evidence=str(e),pid=None)
    try:
        if action=='render':meter=G.GpuLoad()
        with (e/'stdout.log').open('wb') as log:
            p=subprocess.Popen(cmd,cwd=HOST,env=env,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS);state['pid']=p.pid;W(OUT/('preview-'+action+'.json'),state);start=time.monotonic();busy=None
            print(action,p.pid,flush=True)
            while p.poll() is None:
                assert time.monotonic()-start<900
                assert G.normal_token(G.W.HANDLE(int(p._handle))) and not G.windows(p.pid) and not G.endpoints(p.pid)
                ps=G.processes();G.require_no_authorization(ps,e/'authorization.json',p.pid)
                if meter:
                    assert not G.player_activity(ps) and not (LAB/'Automation/stop-shipping-acceptance').exists()
                    s=meter.sample(p.pid);obs.append(s)
                    if s['externalBusyPercent']>40:
                        if busy is None:busy=time.monotonic()
                        assert time.monotonic()-busy<15
                    else:busy=None
                time.sleep(.5)
            assert p.returncode==0,p.returncode
        if action=='render':
            reports=set((HOST/'GPU280').glob('*/preview.json'))-existing;assert len(reports)==1
            for f in next(iter(reports)).parent.iterdir():shutil.copy2(f,e/f.name)
            assert len(R(e/'preview.json')['images'])==7
        state.update(passed=True,windows=0,endpoints=0,ordinaryToken=True)
    except BaseException as ex:state['error']=str(ex);raise
    finally:
        if p and p.poll() is None:p.kill();p.wait()
        if meter:meter.close()
        W(e/'gpu-observation.json',obs);state.update(pid=None,productionUnchanged=B.snapshot()==before);W(e/'status.json',state);W(OUT/('preview-'+action+'.json'),state)
if __name__=='__main__':main()
