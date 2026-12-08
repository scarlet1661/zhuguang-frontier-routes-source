"""MAIN275: fixed ordinary-token, NullRHI combined flight/profile audit."""
from pathlib import Path
import ctypes, datetime, importlib.util, json, os, shutil, subprocess, sys, time, uuid
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
TOOLS=LAB/'Tools'
sys.path.insert(0,str(TOOLS))
HOST=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild/20261029-200714-340daa6c'
OUT=LAB/'Automation/Evidence/Flight275-20261031'
ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
SOURCE=Path('Plugins/WayfarerRuntime/Source')

def mod(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
base=mod('cpu275',TOOLS/'Verify-EngineerRuntime.py')
guard=mod('guard275',TOOLS/'Verify-ShippingRuntime.py')
read,write,sha=base.read,base.write,base.sha

def main():
    assert len(sys.argv)==1 and guard.normal_token(guard.kernel.GetCurrentProcess())
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert HOST.resolve()==Path(os.environ['TEMP']).resolve()/'WayfarerRuntimeBuild/20261029-200714-340daa6c'
    assert read(LAB/'Automation/Evidence/Arrival272-20261031/review.json')['gpuVerified']
    query="Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('dotnet.exe','UnrealEditor-Cmd.exe')} | Select-Object -ExpandProperty CommandLine"
    q=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',query],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    assert q.returncode==0 and str(HOST).lower() not in q.stdout.decode(errors='replace').lower(),'Fixed host busy or observation unavailable'
    assert shutil.disk_usage(HOST).free>12*1024**3
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    e=OUT/stamp;e.mkdir(parents=True)
    before=base.snapshot();write(e/'production-before.json',before)
    shutil.copytree(HOST/SOURCE,e/'previous-host-source')
    shutil.copytree(HOST/'Config',e/'previous-host-config')
    shutil.copytree(LAB/SOURCE,HOST/SOURCE,dirs_exist_ok=True)
    for n in ('DefaultGame.ini','DefaultEngine.ini','DefaultInput.ini'):shutil.copy2(LAB/'Config'/n,HOST/'Config'/n)
    # The production profile stays off until the integrated Shipping view passes.
    with (HOST/'Config/DefaultGame.ini').open('a',encoding='utf-8') as f:
        f.write('\n[WayfarerFlightExperience]\nContinuousRoutes=True\nChaseCamera=True\n')
    private=HOST/SOURCE/'WayfarerRuntime/Private'
    for p in Path(__file__).parent.glob('WayfarerFlight275AuditCommandlet.*'):shutil.copy2(p,private/p.name)
    cs=private.parent/'WayfarerRuntime.Build.cs';t=cs.read_text('utf-8-sig')
    old='if (Target.bBuildEditor) PrivateDependencyModuleNames.Add("UnrealEd");'
    assert t.count(old)==1
    cs.write_text(t.replace(old,'if (Target.bBuildEditor) PrivateDependencyModuleNames.AddRange(new[]{"UnrealEd","AssetTools","TargetPlatform"});'),'utf-8')
    # Reuse the already reviewed full journey audit, replacing only its direct
    # candidate setters with the same startup configuration used by the game.
    audit=private/'WayfarerSmoothFlightAudit.cpp';t=audit.read_text('utf-8-sig')
    old='R.Game->Session.SmoothFlightCandidate=true;R.Game->StellarEnabled=true;'
    assert t.count(old)==1
    t=t.replace(old,'R.ApplyFlightProfile();R.Game->StellarEnabled=true;')
    t=t.replace('#include "WayfarerCharacter.h"','#include "WayfarerCharacter.h"\n#include "Camera/CameraComponent.h"\n#include "WayfarerOrbit.h"')
    old='auto Step=[&](FVector3f Input=FVector3f::ZeroVector){R.Simulate(.1f,Input,0);};'
    assert t.count(old)==1
    t=t.replace(old,'''int CameraFrames=0,MovingFrames=0,ForwardFrames=0;bool CameraFinite=true;List CameraSamples;
    auto Step=[&](FVector3f Input=FVector3f::ZeroVector){
        auto Before=WFOrbit::Read(*R.Game);R.Simulate(.1f,Input,0);R.Player->UpdateOrbit(.1f);
        const auto After=WFOrbit::Read(*R.Game);const auto Eye=R.Player->Camera->GetComponentLocation();
        CameraFrames++;CameraFinite&=R.Player->FlightCameraCandidate&&!Eye.ContainsNaN()&&!R.Player->OrbitState().Direction.ContainsNaN();
        double Facing=0;
        if(Before.Valid&&After.Valid&&Before.Space==After.Space&&(After.Position-Before.Position).Size()>.001){
            MovingFrames++;Facing=R.Player->Camera->GetForwardVector().Dot(After.ToShip(After.Position-Before.Position).GetSafeNormal());
            if(Facing>0)ForwardFrames++;
        }
        if(CameraFrames%50==0)CameraSamples.Add(V(Make({{"frame",CameraFrames},{"phase",R.Game->TransitPresentation().Phase},{"space",After.Space},{"eyeCm",Vec(Eye)},{"movementFacing",Facing}})).Data);
    };''')
    old='return Make({{"passed",Passed},{"checks",Checks},{"samples",Samples},{"trips",Trips}'
    assert t.count(old)==1
    t=t.replace(old,'Check(TEXT("combined camera sampled finite actual route movement"),CameraFinite&&MovingFrames>100&&ForwardFrames>MovingFrames*.75);\n    return Make({{"passed",Passed},{"checks",Checks},{"cameraFrames",CameraFrames},{"movingFrames",MovingFrames},{"forwardFrames",ForwardFrames},{"cameraSamples",CameraSamples},{"samples",Samples},{"trips",Trips}')
    audit.write_text(t,'utf-8')
    # Prove that protected content matches the current project; only code/config
    # and the tool-specific audit above are replaced inside this ended host.
    for rel,h in before.items():
        if rel.startswith('Content/'):
            dst=HOST/rel
            if not dst.exists() or sha(dst)!=h:
                dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(LAB/rel,dst)
    write(HOST/'flight275-marker.json',dict(task='MAIN275',evidence=str(e)))
    write(e/'host-source.json',{p.relative_to(HOST/SOURCE).as_posix():sha(p) for p in (HOST/SOURCE).rglob('*') if p.is_file()})
    status=dict(task='MAIN275',host=str(HOST),evidence=str(e),state='prepared',passed=False,pid=None,gpuVerified=False,installed=False,personalSaveAccessed=False)
    def record():write(e/'status.json',status);write(OUT/'run.json',status)
    record()
    env=os.environ.copy();env.update(WAYFARER_FLIGHT275_FIXED='MAIN275',WAYFARER_COMMANDLET='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
    for k in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(k,None)
    def run(args,name,timeout):
        with (e/(name+'.log')).open('wb') as log:
            p=subprocess.Popen(args,cwd=HOST,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
            status.update(pid=p.pid,state=name);record();print(name,p.pid,str(e),flush=True);start=time.monotonic();samples=0
            try:
                while p.poll() is None:
                    assert time.monotonic()-start<timeout,'Fixed audit timeout'
                    assert guard.normal_token(guard.W.HANDLE(int(p._handle))) and guard.windows(p.pid)==0
                    endpoints=guard.endpoints(p.pid)
                    if endpoints:write(e/(name+'-endpoints.json'),endpoints)
                    assert not endpoints,'Unexpected network endpoint'
                    guard.require_no_authorization(guard.processes(),e/'authorization.json',p.pid)
                    samples+=1;time.sleep(.5)
            except BaseException:p.kill();p.wait();raise
        write(e/(name+'-safety.json'),dict(normalToken=True,windows=0,endpoints=0,samples=samples))
        status['pid']=None;record();return p.returncode
    try:
        project=HOST/'HostProject.uproject';plugin=HOST/'Plugins/WayfarerRuntime/WayfarerRuntime.uplugin'
        cmd=[str(ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+str(project),'-Plugin='+str(plugin),'-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=8','-log='+str(e/'ubt.log')]
        assert run(cmd,'build',1800)==0,'Native build failed'
        cmd=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(project),'-run=WayfarerFlight275Audit','-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-DDC-ForceMemoryCache','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
        code=run(cmd,'integration',900)
        report=HOST/'Automation/Evidence/flight275-native.json'
        if report.exists():shutil.copy2(report,e/report.name)
        assert code==0 and read(report)['passed'],'Combined flight audit failed'
        status.update(state='completed',passed=True)
    except BaseException as ex:status.update(state='failed',error=str(ex));raise
    finally:
        status.update(pid=None,productionUnchanged=base.snapshot()==before);record()
    print(json.dumps(status),flush=True)
if __name__=='__main__':main()
