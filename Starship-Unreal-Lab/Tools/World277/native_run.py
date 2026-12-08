from pathlib import Path
import os,sys,json,shutil,subprocess,time,ctypes,importlib.util
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];sys.path.insert(0,str(LAB/'Tools'))
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
B=mod('base277n',LAB/'Tools/Verify-EngineerRuntime.py');G=mod('guard277n',LAB/'Tools/Verify-ShippingRuntime.py')
R,W,sha=B.read,B.write,B.sha
OUT=LAB/'Automation/Evidence/MiningTrial277-20261031'
HOST=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild/20261031-213640-1d70c730'
def main():
 assert len(sys.argv)==1 and G.normal_token(G.kernel.GetCurrentProcess())
 ctypes.windll.kernel32.SetErrorMode(0x8003)
 status=R(OUT/'run.json')
 assert status['state'] in ('completed-with-known-far-error','resuming-read-only-checks')
 # Native basis verification is independent of height-budget diagnostics.
 # These meshes have already matched the author's run-09 arrays exactly.
 assert 'IDENTICAL meshes 24 24 differences []' in (Path(status['evidence'])/'compare-resumed.log').read_text('utf-8')
 e=Path(status['evidence']);work=e/'trial';native=e/'native';native.mkdir()
 q=subprocess.run(['powershell','-NoProfile','-Command','Get-CimInstance Win32_Process | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress'],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
 assert q.returncode==0
 assert not any(str(HOST).lower() in (p.get('CommandLine') or '').lower() for p in json.loads(q.stdout.decode('utf-8',errors='replace').lstrip('\ufeff')))
 assert R(LAB/'Automation/Evidence/MiningMaterials274-20261031/native-run.json')['passed']
 before=B.snapshot();W(native/'production-before.json',before)
 (HOST/'Input277').mkdir();(HOST/'Output277').mkdir()
 files=[]
 for lod in range(3):
  for row in R(work/f'lod{lod}/data/build.json')['units']:
   src=work/'fbx'/f"{row['unit']}_LOD{lod}.fbx"
   files.append(dict(name=src.stem,source=str(src),sha256=sha(src),triangles=row['triangles']))
 assert len(files)==24
 W(HOST/'Input277/plan.json',dict(files=files));W(native/'plan.json',dict(files=files))
 shutil.copy2(Path(__file__).parent/'native.py',HOST/'Input277/native.py')
 state=dict(task='MAIN277',host=str(HOST),evidence=str(native),state='prepared',passed=False,pid=None,gpu=False,installed=False)
 def record():W(native/'status.json',state);W(OUT/'native-run.json',state)
 env=os.environ.copy();env.update(WAYFARER_MINING277_FIXED='MAIN277',PYTHONDONTWRITEBYTECODE='1',WAYFARER_COMMANDLET='1')
 cmd=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(HOST/'HostProject.uproject'),'-run=pythonscript','-script='+str(HOST/'Input277/native.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-DDC-ForceMemoryCache','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
 try:
  for phase in ('create','reload'):
   env['WAYFARER_MINING277_PHASE']=phase
   with (native/(phase+'.log')).open('wb') as log:
    p=subprocess.Popen(cmd,cwd=HOST,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    state.update(state=phase,pid=p.pid);record();print(phase,p.pid,flush=True);start=time.monotonic();samples=0
    try:
     while p.poll() is None:
      assert time.monotonic()-start<600
      assert G.normal_token(G.W.HANDLE(int(p._handle))) and G.windows(p.pid)==0 and not G.endpoints(p.pid)
      G.require_no_authorization(G.processes(),native/'authorization.json',p.pid);samples+=1;time.sleep(.5)
    except BaseException:p.kill();p.wait();raise
   W(native/(phase+'-safety.json'),dict(exitCode=p.returncode,normalToken=True,windows=0,endpoints=0,samples=samples))
   result=HOST/'Output277'/(phase+'-result.json')
   if result.exists():shutil.copy2(result,native/result.name)
   assert p.returncode==0 and result.exists() and R(result)['passed'],phase
  shutil.copytree(HOST/'Output277',native/'buffers')
  W(native/'assets.json',{p.relative_to(HOST).as_posix():sha(p) for p in (HOST/'Content/Mining277').rglob('*.uasset')})
  state.update(state='completed',passed=True)
 except BaseException as ex:state.update(state='failed',error=str(ex));raise
 finally:state.update(pid=None,productionUnchanged=B.snapshot()==before,inputsUnchanged=all(sha(Path(f['source']))==f['sha256'] for f in files));record()
 print(json.dumps(state,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
