"""Fixed MAIN251 reuses ended MAIN250 host; only new Turret251 assets, no production writes."""
from pathlib import Path
import sys,os,ctypes,json,subprocess,shutil,time,datetime,importlib.util
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1];sys.path.insert(0,str(LAB/'Tools'))
s=importlib.util.spec_from_file_location('r251',LAB/'Tools/Review-Deliveries251.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
OUT=M.OUT;G=M.mod('guard251native',LAB/'Tools/Verify-ShippingRuntime.py');V=M.mod('v248native',LAB/'Tools/Verify-Turret248.py')
def main():
 assert sys.argv[1:] in ([],['--resume']) and not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
 resume=sys.argv[1:]==['--resume']
 assert all(x['authorExit']==0 and x['unchanged'] for x in M.read(OUT/'packages.json').values())
 old=M.read(LAB/'Automation/Evidence/Turret250-20261030/native-run.json');assert old['state']=='completed' and old['pid'] is None and old['productionUnchanged']
 host=Path(old['host']);assert host.parent==Path(os.environ['TEMP'])/'WayfarerRuntimeBuild' and M.read(host/'turret250-marker.json')['task']=='MAIN250'
 # No competing editor/commandlet in this fixed test host. Never stop a user process.
 pw=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe'
 cmdlines=subprocess.run([str(pw),'-NoProfile','-NonInteractive','-Command',"$ErrorActionPreference='Stop'; Get-CimInstance Win32_Process | Where-Object { $_.Name -like '*Unreal*' -and $_.CommandLine -like '*20261030-202120-0fbe4a12*' } | Select-Object -ExpandProperty ProcessId"],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
 assert cmdlines.returncode==0 and not cmdlines.stdout.strip(),(cmdlines.stdout,cmdlines.stderr)
 if resume:
  previous=M.read(OUT/'native-run.json');assert previous['pid'] is None and previous['productionUnchanged'] and previous['packageUnchanged']
  assert (host/'Content/Turret251/Meshes/SM_K01Def_barrels.uasset').exists()
 else:assert not (host/'Content/Turret251').exists()
 ev=OUT/('native-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'));ev.mkdir();before=V.snap();M.write(ev/'production-before.json',before)
 source=M.PACKAGES['socket'][0];frozen=M.read(OUT/'socket-before.json');assert M.snapshot(source)==frozen
 oldassets={str(p.relative_to(host)):M.sha(p) for p in (host/'Content').rglob('*') if p.is_file()};M.write(ev/'host-old-assets.json',oldassets)
 (host/'Input251').mkdir(exist_ok=True);M.write(host/'turret251-marker.json',dict(task='MAIN251'))
 plan=M.read(LAB/'Automation/Evidence/Turret250-20261030/native-plan.json');plan['socketFixSha']=M.sha(source/'fbx/SM_K01Def_barrels_LOD0.fbx');M.write(host/'Input251/plan.json',plan)
 shutil.copy2(source/'fbx/SM_K01Def_barrels_LOD0.fbx',host/'Input251/SM_K01Def_barrels_LOD0.fbx');shutil.copy2(LAB/'Tools/Turret251-native.py',host/'Turret251-native.py')
 command=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(host/'HostProject.uproject'),'-run=pythonscript','-script='+str(host/'Turret251-native.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-DDC-ForceMemoryCache','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
 env=os.environ.copy();env.update(WAYFARER_TURRET251_FIXED='MAIN251',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
 state=dict(task='MAIN251',host=str(host),evidence=str(ev),gpu=False,normalToken=True,installed=False,pid=None,state='prepared');p=None
 def put(**k):state.update(k);M.write(ev/'status.json',state);M.write(OUT/'native-run.json',state)
 try:
  for phase in (('verify','reload') if resume else ('create','reload')):
   env['WAYFARER_TURRET251_PHASE']=phase
   with (ev/(phase+'.log')).open('wb') as log:
    p=subprocess.Popen(command,cwd=host,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW);put(pid=p.pid,state='running',phase=phase);start=time.monotonic()
    while p.poll() is None:
     assert time.monotonic()-start<360
     assert G.normal_token(G.W.HANDLE(int(p._handle))) and G.windows(p.pid)==0
     assert not G.endpoints(p.pid)
     G.require_no_authorization(G.processes(),ev/'authorization.json',p.pid)
     time.sleep(.5)
    assert p.returncode==0,p.returncode
   result=host/('main251-'+phase+'-result.json');assert result.exists();shutil.copy2(result,ev/(phase+'-result.json'));assert M.read(result)['passed'],M.read(result).get('error')
  put(state='completed',passed=True)
 except BaseException as ex:put(state='failed',passed=False,error=str(ex));raise
 finally:
  if p and p.poll() is None:p.kill();p.wait()
  for phase in (('verify','reload') if resume else ('create','reload')):
   result=host/('main251-'+phase+'-result.json')
   if result.exists():shutil.copy2(result,ev/(phase+'-result.json'))
  put(pid=None,productionUnchanged=V.snap()==before,packageUnchanged=M.snapshot(source)==frozen,previousHostAssetsUnchanged=all(M.sha(host/f)==h for f,h in oldassets.items()))
 print(json.dumps(state,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
