"""Fixed MAIN223 P2 native acceptance; only an isolated ASCII project is writable."""
from pathlib import Path
import importlib,json,os,sys,shutil,datetime,uuid,subprocess,ctypes,hashlib
V=importlib.import_module('Verify-Interceptor221');L=V.LAB;O=L/'Automation/Evidence/InterceptorP2-20261029'
A=V.ART.parent.parent/'ART-GP-007-interceptor-visual-v1/staging-p2'
read,write,sha=V.read,V.write,V.sha
def snapshot():
 return {p.relative_to(L).as_posix():sha(p) for d in ('Content','Config','Source','Binaries','Plugins/WayfarerRuntime/Source') for p in (L/d).rglob('*') if p.is_file()}
def main():
 assert sys.argv[1:]==['native'];assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
 cpu=read(O/'cpu-review.json');assert cpu['passed']
 assert sha(A/'SHA256SUMS.txt')=='da17ab6a61bf1ff9e1fc0fcfdabe8afa8522e60dbd416cad6b1137b30fbba557'
 frozen={}
 for line in (A/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
  h,p=line.split(maxsplit=1);p=p.lstrip('*');assert sha(A/p)==h;frozen[p]=h
 before=snapshot();stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
 host=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp;ev=O/stamp;assert not host.exists();(host/'Input').mkdir(parents=True);(host/'Config').mkdir();ev.mkdir()
 write(O/'native-run.json',dict(host=str(host),evidence=str(ev)));write(ev/'protected-before.json',before)
 write(host/'Input/plan.json',dict(meshRows=cpu['meshRows'],textures=cpu['textures'],bindings=read(A/'material-bindings.json'),assembly=read(V.ART/'assembly.json'),markers=read(V.ART/'markers.json'),collision=read(V.ART/'collision-proposal.json')))
 write(host/'p2-marker.json',dict(task='MAIN223-P2'))
 for s in cpu['meshRows']+cpu['textures']:
  src=A/('fbx' if s['file'].endswith('.fbx') else 'textures')/s['file']
  assert sha(src)==s['sha256']
  dst=host/'Input'/s['file'];dst.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(src,dst)
 write(host/'HostProject.uproject',dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=e) for n,e in [('PythonScriptPlugin',True),('EditorScriptingUtilities',True),('ProceduralMeshComponent',True),('UdpMessaging',False),('TcpMessaging',False),('TraceUtilities',False)]]))
 (host/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n','utf-8')
 script=host/'InterceptorP2-native.py';shutil.copy2(L/'Tools/InterceptorP2-native.py',script)
 env=os.environ.copy();env.update(WAYFARER_P2_FIXED='MAIN223',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
 cmd=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(host/'HostProject.uproject'),'-run=pythonscript','-script='+str(script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
 status=dict(task='MAIN223-P2',host=str(host),evidence=str(ev),gpu=False,installed=False,state='running',passed=False)
 try:
  for phase in ('import','reload'):
   with (ev/(phase+'.log')).open('wb') as f:
    proc=subprocess.Popen(cmd,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    status.update(pid=proc.pid,phase=phase);write(ev/'status.json',status);print(phase+' '+str(proc.pid),flush=True)
    try:rc=proc.wait(timeout=360)
    except subprocess.TimeoutExpired:proc.kill();proc.wait();raise
   rp=host/(phase+'-result.json')
   if rp.exists():shutil.copy2(rp,ev/rp.name)
   assert rc==0 and rp.exists(),(phase,rc)
   result=read(rp);assert result['completed'] and result['passed'],result.get('error') or [x for x in result['checks'] if not x['passed']]
  for p in host.glob('*-render.json'):shutil.copy2(p,ev/p.name)
  write(ev/'assets.json',{p.relative_to(host).as_posix():sha(p) for p in (host/'Content').rglob('*.uasset')})
  status.update(state='completed',passed=True)
 except BaseException as ex:status.update(state='failed',error=str(ex));raise
 finally:
  status.update(pid=None,sourceUnchanged=all(sha(A/p)==h for p,h in frozen.items()),productionUnchanged=before==snapshot());write(ev/'status.json',status)
 print(json.dumps(status))
if __name__=='__main__':main()
