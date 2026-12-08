"""Fixed MAIN224-GP008 isolated native LOD and GPU preview; no live-map writes."""
from pathlib import Path
import os,sys,ctypes,json,hashlib,shutil,subprocess,datetime,uuid,time,importlib.util
LAB=Path(__file__).resolve().parents[1];OUT=LAB/'Automation/Evidence/CombatFeedback224-20261029';ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
def read(p):
    b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),'utf-8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    assert not ctypes.windll.shell32.IsUserAnAdmin()
    ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
    action=sys.argv[1:];assert action in (['prepare'],['build'],['render'])
    if action==['prepare']:
        assert not (OUT/'gpu-run224.json').exists()
        old=read(OUT/'native-run.json');r=read(Path(old['evidence'])/'status.json');assert r['passed'] and r['productionUnchanged']
        source=Path(old['host']);assets=read(Path(old['evidence'])/'assets.json')
        assert all(sha(source/p)==h for p,h in assets.items());native=Path(old['evidence'])
        stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
        host=Path(os.environ['TEMP'])/'WayfarerStartupQA'/stamp;ev=OUT/('gpu-'+stamp)
        assert not host.exists();host.mkdir(parents=True);ev.mkdir()
        protected={p.relative_to(LAB).as_posix():sha(p) for d in ('Content','Config','Source','Binaries') for p in (LAB/d).rglob('*') if p.is_file()}
        assert all(sha(LAB/p)==h for p,h in protected.items())
        write(ev/'protected-before.json',protected)
        for rel,h in protected.items():
            dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(LAB/rel,dst)
        shutil.copytree(source/'Content/CombatFeedback224',host/'Content/CombatFeedback224')
        p2=read(LAB/'Automation/Evidence/InterceptorP2-20261029/gpu-run223.json');p2host=Path(p2['host'])
        assert read(LAB/'Automation/Evidence/InterceptorP2-20261029/review.json')['prototypeAccepted']
        shutil.copytree(p2host/'Content/InterceptorP2',host/'Content/InterceptorP2')
        plugin=host/'Plugins/WayfarerRuntime';plugin.mkdir(parents=True)
        shutil.copytree(LAB/'Plugins/WayfarerRuntime/Source',plugin/'Source');shutil.copy2(LAB/'Plugins/WayfarerRuntime/WayfarerRuntime.uplugin',plugin)
        base=plugin/'Source/WayfarerRuntime/Private/WayfarerLightingPreviewCommandlet.cpp'
        code=base.read_text('utf-8-sig').split('    struct FShot ')[0]
        code=code.replace('#include "WayfarerGameRuntime.h"','#include "WayfarerGameRuntime.h"\n#include "Components/StaticMeshComponent.h"\n#include "Engine/StaticMesh.h"\n#include "UObject/UObjectIterator.h"\n#include "Engine/StaticMeshActor.h"\n#include "Engine/RectLight.h"\n#include "Components/RectLightComponent.h"\n#include "ProceduralMeshComponent.h"\n#include "Materials/MaterialInstanceDynamic.h"')
        code=code.replace('    using namespace WFData;','    using namespace WFData;\n    if(!FParse::Param(FCommandLine::Get(),TEXT("WayfarerCombat224"))||!FPaths::FileExists(FPaths::ProjectDir()/TEXT("combat224-marker.json")))return 2;')
        base.write_text(code+(LAB/'Tools/CombatFeedback224-preview-body.inc').read_text('utf-8'),'utf-8')
        for rel in ('runtime-cargo-bindings.json','runtime-cabin-bindings.json','ship.json','RuntimeWorld/ship.json','SurfacePorts162/import-plan.json'):
            dst=host/'SourceData'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(LAB/'SourceData'/rel,dst)
        write(host/'WayfarerStartupQA.uproject',dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=True) for n in ('WayfarerRuntime','PythonScriptPlugin','EditorScriptingUtilities')]+[dict(Name=n,Enabled=False) for n in ('UdpMessaging','TcpMessaging','TraceUtilities')]))
        # Prevent the editor bridge and all Python startup code. Only the fixed
        # isolated LOD commandlet is ever allowed to run its reviewed script.
        config=host/'Config/DefaultEngine.ini';text=config.read_text('utf-8-sig')
        sections={'[/Script/EngineSettings.GameMapsSettings]','[/Script/Engine.RendererSettings]','[/Script/WindowsTargetPlatform.WindowsTargetSettings]'}
        lines=[];keep=False
        for line in text.splitlines():
            if line.startswith('['):keep=line in sections
            if keep:lines.append(line)
        config.write_text('\n'.join(lines)+'\n[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n','utf-8')
        write(host/'combat224-marker.json',dict(task='MAIN224-GP008',source=str(native),fixed=True))
        # Assembly has already passed P2 native/GPU review. Only add the isolated procedural quad dependency.
        build=plugin/'Source/WayfarerRuntime/WayfarerRuntime.Build.cs'
        code=build.read_text('utf-8');code=code.replace('PCHUsage =', 'PrivateDependencyModuleNames.Add("ProceduralMeshComponent"); PCHUsage =');build.write_text(code,'utf-8')
        project=read(host/'WayfarerStartupQA.uproject');project['Plugins'].append(dict(Name='ProceduralMeshComponent',Enabled=True));write(host/'WayfarerStartupQA.uproject',project)
        write(OUT/'gpu-run224.json',dict(host=str(host),evidence=str(ev)))
        write(ev/'status.json',dict(task='MAIN224-GP008',host=str(host),evidence=str(ev),state='prepared',passed=False,installed=False,personalSaveAccessed=False,noOSInput=True))
        print(str(ev));return
    pointer=read(OUT/'gpu-run224.json');host=Path(pointer['host']);ev=Path(pointer['evidence']);status=read(ev/'status.json')
    assert host.parent==Path(os.environ['TEMP'])/'WayfarerStartupQA' and ev.parent==OUT
    def state(**v):status.update(v);write(ev/'status.json',status)
    env=os.environ.copy();env.update(WAYFARER_COMMANDLET='1',WAYFARER_P2_FIXED='MAIN223',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',PYTHONDONTWRITEBYTECODE='1')
    for k in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(k,None)
    project=host/'WayfarerStartupQA.uproject';plugin=host/'Plugins/WayfarerRuntime'
    base=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(project),'-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
    args=base;name=action[0];gpu=False
    if name=='build':
        cache=Path(os.environ['LOCALAPPDATA'])/'UnrealBuildTool';probe=cache/('combat224-'+uuid.uuid4().hex+'.tmp');probe.write_text('cache probe');probe.unlink()
        args=[str(ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+str(project),'-Plugin='+str(plugin/'WayfarerRuntime.uplugin'),'-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=8','-log='+str(ev/'build.log')]
    elif name=='assemble':
        assert status.get('buildPassed');args+=['-run=pythonscript','-script='+str(host/'interceptor_fixture.py'),'-nullrhi']
    else:
        assert status.get('buildPassed');gpu=True
        spec=importlib.util.spec_from_file_location('guard',LAB/'Tools/Verify-ShippingRuntime.py');guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard)
        gate=guard.wait_for_low_gpu();write(ev/'gpu-gate.json',read(gate))
        args+=['-run=WayfarerLightingPreview','-WayfarerCombat224','-RenderOffScreen','-AllowCommandletRendering',
               '-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback']
        if name=='details':args+=['-Console202Details']
    args+=['-abslog='+str(ev/(name+'.log'))] if name!='build' else []
    for old in list(ev.glob(name+'*.log')):
        if '-attempt-' not in old.name:
            i=1
            while old.with_name(old.stem+f'-attempt-{i}'+old.suffix).exists():i+=1
            shutil.copy2(old,old.with_name(old.stem+f'-attempt-{i}'+old.suffix))
    state(state=name,pid=None);proc=None;load=None;observations=[];start=datetime.datetime.now().astimezone().isoformat()
    def security(filename):
        pw=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe'
        r=subprocess.run([str(pw),'-NoProfile','-File',str(LAB/'Tools/Read-CombatPreviewSecurity.ps1'),'-Since',start,'-Executable',str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),'-Output',str(ev/filename)],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,shell=False,timeout=30)
        assert r.returncode==0,r.stderr.decode('utf-8',errors='replace')
        d=read(ev/filename);assert d['readable'] and all(c['readable'] and c['enabled'] for c in d['channels'].values()) and not d['firewallEvents'] and d['uacEventCount']==0
    before_reports=set((host/'Automation/Evidence/LightingPreview').glob('*/preview.json'))
    try:
        if gpu:security('security-before.json');load=guard.GpuLoad()
        with (ev/(name+'.stdout.log')).open('wb') as stream:
            proc=subprocess.Popen(args,cwd=host,env=env,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False)
            state(pid=proc.pid);print(name+' PID '+str(proc.pid),flush=True);beg=time.monotonic();last=beg;busy=None
            while proc.poll() is None:
                assert time.monotonic()-beg<900,'fixed preview timeout'
                if gpu:
                    assert guard.normal_token(guard.W.HANDLE(int(proc._handle))) and guard.windows(proc.pid)==0
                    snapshot=guard.processes();guard.require_no_authorization(snapshot,ev/'authorization.json',proc.pid);assert not guard.player_activity(snapshot),'Player active; stop only this test'
                    sockets=guard.endpoints(proc.pid)
                    if sockets:write(ev/'endpoint-stop.json',dict(pid=proc.pid,endpoints=sockets))
                    assert not sockets,'Owned process opened a network endpoint'
                    assert not (LAB/'Automation/stop-shipping-acceptance').exists(),'Stop own preview requested'
                    if time.monotonic()-last>=1:
                        sample=load.sample(proc.pid);observations.append(sample);last=time.monotonic()
                        if sample['externalBusyPercent']>40:
                            if busy is None:busy=last
                            assert last-busy<15,'External GPU busy; stop own preview'
                        else:busy=None
                time.sleep(.2)
            assert proc.returncode==0,f'{name} exited {proc.returncode}; inspect {ev}'
        if name=='build':state(buildPassed=True,state='built')
        elif name=='assemble':
            result=read(host/'probes-result.json');assert result['passed'];write(ev/'probes-result.json',result);state(assemblePassed=True,state='assembled')
        else:
            security('security-after.json')
            report_name='details.json' if name=='details' else 'preview.json'
            results=list(set((host/'Automation/Evidence/LightingPreview').glob('*/'+report_name))-before_reports);assert len(results)==1
            for p in results[0].parent.iterdir():shutil.copy2(p,ev/p.name)
            report=read(ev/report_name);assert report['rendered'] and len(report['images'])==20
            status.pop('error',None)
            state(state='completed',passed=True,rendered=True,visualInspectionPending=True)
    except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
    finally:
        if proc and proc.poll() is None:proc.kill();proc.wait()
        if load:load.close();write(ev/'gpu-observations.json',observations)
        protected=read(ev/'protected-before.json');unchanged=all(sha(LAB/p)==h for p,h in protected.items())
        state(pid=None,productionUnchanged=unchanged);assert unchanged,'Production changed; preserve concurrent edits'
if __name__=='__main__':main()
