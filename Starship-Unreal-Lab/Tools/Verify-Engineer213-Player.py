"""Fixed MAIN213 real player viewport audit in the ended isolated CPU host.
No production DLL/map writes, user input, native window, personal save or UAC.
"""
from pathlib import Path
import os,sys,json,hashlib,ctypes,shutil,subprocess,time,uuid,datetime
import importlib.util
L=Path(__file__).resolve().parents[1];O=L/'Automation/Evidence/EngineerRuntime-20261028'
H=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild/20261028-144006-e44ee644'
E=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 assert not ctypes.windll.shell32.IsUserAnAdmin()
 ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
 action=sys.argv[1:];assert action in (['prepare'],['build'],['baseline'],['candidate'],['restore'])
 ptr=O/'player-run.json'
 if action==['prepare']:
  assert not ptr.exists()
  receipts=sorted(O.glob('20*/status.json'));r=read(receipts[-1]);assert r['passed'] and r['productionUnchanged'] and Path(r['host'])==H and r['pid'] is None
  out=O/('player-'+datetime.datetime.now().strftime('%H%M%S'));out.mkdir();write(ptr,{'host':str(H),'evidence':str(out),'cpuReceipt':str(receipts[-1])})
  source=H/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPackageAudit.cpp'
  shutil.copy2(source,out/'PackageAudit.original.cpp');shutil.copytree(H/'Plugins/WayfarerRuntime/Binaries',out/'production-binaries')
  protected={p.relative_to(L).as_posix():sha(p) for folder in ('Content','Config','Plugins/WayfarerRuntime/Source','Plugins/WayfarerRuntime/Binaries') for p in (L/folder).rglob('*') if p.is_file()}
  write(out/'protected.json',protected)
  code=source.read_text('utf-8-sig');code=code.replace('#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "Misc/CoreDelegates.h"\n#include "Engine/World.h"')
  code=code.replace('void Finish(AWayfarerGameRuntime& R)','#include "WayfarerPlayer213.inl"\nvoid Finish(AWayfarerGameRuntime& R)')
  start=code.index('#if WITH_EDITOR\n    Error=TEXT("Package acceptance')
  end=code.index('\n#endif',start)
  block=code[start:end];block=block[block.index('#else')+5:]
  block=block.replace('TEXT("WayfarerCandidate")','TEXT("HostProject")').replace('Phase<0||(Phase>15&&Phase!=19&&Phase!=20)','Phase!=21')
  block=block.replace('if(Phase==0||Phase==10||Phase==12||Phase==14||Phase==19)','if(Phase==21)')
  block=block.replace('const auto Cmd=FCommandLine::Get();','if(!FPaths::FileExists(FPaths::ProjectDir()/TEXT("player213-marker.json"))){Error=TEXT("Fixed isolated marker required");return false;}\n    const auto Cmd=FCommandLine::Get();')
  code=code[:start]+block+code[end+len('\n#endif'):]
  code=code.replace('    if(Phase>=12){','    if(Phase==21){if(auto Result=PlayerTick213(R)){PresentationMetrics=Result;Check(TEXT("fixed real player acceptance"),B(Result,"passed"));Finish(R);}return;}\n    if(Phase>=12){',1)
  code=code.replace('{"actualPackagedClient",true}','{"actualPackagedClient",false}')
  source.write_text(code,'utf-8');shutil.copy2(L/'Tools/Engineer213-player-audit.inc',source.parent/'WayfarerPlayer213.inl')
  write(H/'player213-marker.json',{'fixed':True,'task':'MAIN213','productionModule':sha(out/'production-binaries/Win64/UnrealEditor-WayfarerRuntime.dll')})
  write(out/'status.json',{'task':'MAIN213-player','state':'prepared','installed':False,'desktopChanged':False,'personalSaveAccessed':False});print(out);return
 p=read(ptr);out=Path(p['evidence']);assert Path(p['host'])==H and out.parent==O
 status=read(out/'status.json');protected=read(out/'protected.json')
 assert all(sha(L/k)==v for k,v in protected.items()),'Production changed; do not revert other work'
 def state(**kw):status.update(kw);write(out/'status.json',status)
 if action==['restore']:
  assert status.get('pid') is None
  shutil.copy2(out/'PackageAudit.original.cpp',H/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPackageAudit.cpp')
  shutil.copytree(out/'production-binaries',H/'Plugins/WayfarerRuntime/Binaries',dirs_exist_ok=True)
  state(state='restored-production-candidate',testOnlySourcePresent=True);return
 env=os.environ.copy();env.update(WAYFARER_COMMANDLET='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
 for k in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(k,None)
 name=action[0];project=H/'HostProject.uproject';plugin=H/'Plugins/WayfarerRuntime';gpu=name!='build';guard=None;load=None;proc=None
 if not gpu:
  cache=Path(os.environ['LOCALAPPDATA'])/'UnrealBuildTool';probe=cache/('player213-'+uuid.uuid4().hex+'.tmp');probe.write_text('probe');probe.unlink()
  args=[str(E/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(E/'Binaries/DOTNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+str(project),'-Plugin='+str(plugin/'WayfarerRuntime.uplugin'),'-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=8','-log='+str(out/'build.log')]
 else:
  assert status.get('buildPassed')
  spec=importlib.util.spec_from_file_location('guard213',L/'Tools/Verify-ShippingRuntime.py');guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard)
  write(out/(name+'-gpu-gate.json'),read(guard.wait_for_low_gpu()))
  rid=uuid.uuid4().hex;fixture=H/'Automation/Verification'/('save_package_'+rid)
  args=[str(E/'Binaries/Win64/UnrealEditor.exe'),str(project),'/Game/Wayfarer/Maps/WayfarerPlay','-game','-RenderOffScreen','-unattended','-NoEpicPortal','-nosplash','-nosound','-NoAudio','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-WayfarerPackageAudit','-WayfarerAuditPhase=21','-WayfarerAuditId='+rid,'-UserDir='+str(fixture/'UserData'),'-ResX=1280','-ResY=720','-windowed','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-abslog='+str(out/(name+'.log'))]
  if name=='baseline':args+=['-ReproduceObsoletePlanet']
  load=guard.GpuLoad();state(fixture=str(fixture));write(out/(name+'-fixture.json'),{'fixture':str(fixture)})
 observations=[];state(state=name,pid=None)
 try:
  with (out/(name+'.stdout.log')).open('wb') as stream:
   proc=subprocess.Popen(args,cwd=H,env=env,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False);state(pid=proc.pid);print(name+' PID '+str(proc.pid),flush=True);beg=time.monotonic();last=beg;busy=None
   while proc.poll() is None:
    assert time.monotonic()-beg<600,'Bounded fixed audit timeout'
    if gpu:
     assert guard.normal_token(guard.W.HANDLE(int(proc._handle))) and guard.windows(proc.pid)==0,'Native window or elevation detected'
     guard.require_no_authorization(guard.processes(),out/'authorization-stop.json',proc.pid)
     assert not guard.endpoints(proc.pid),'Owned process opened network endpoint'
     assert not (L/'Automation/stop-shipping-acceptance').exists(),'Own audit stop requested'
     if time.monotonic()-last>=1:
      sample=load.sample(proc.pid);observations.append(sample);last=time.monotonic()
      if sample['externalBusyPercent']>40:
       if busy is None:busy=last
       assert last-busy<15,'External GPU busy'
      else:busy=None
    time.sleep(.2)
   assert proc.returncode==0,f'{name} exit {proc.returncode}'
  if gpu:
   report=read(fixture/'phase-21.json');write(out/(name+'-report.json'),report);assert report['passed']
  state(**{name+'Passed':True},pid=None,state=name+'-completed')
 except BaseException as ex:
  if proc and proc.poll() is None:proc.kill();proc.wait()
  state(state=name+'-failed',pid=None,error=str(ex));raise
 finally:
  if load:load.close();write(out/(name+'-observations.json'),observations)
  assert all(sha(L/k)==v for k,v in protected.items()),'Production changed; inspect without reverting'
if __name__=='__main__':main()
