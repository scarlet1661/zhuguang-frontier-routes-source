"""Fixed GP008 isolated import/reload. No engine launch against production."""
from pathlib import Path
import os,sys,json,ctypes,datetime,uuid,subprocess,hashlib,shutil
L=Path(__file__).resolve().parents[1];O=L/'Automation/Evidence/CombatFeedback224-20261029'
A=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-008-combat-feedback-v1/staging-p1'
read=lambda p:json.loads(p.read_text('utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf-8')
def main():
 assert sys.argv[1:]==['native'] and not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
 cpu=read(O/'cpu-review.json');assert cpu['passed'];assert all(sha(A/r)==h for r,h in cpu['files'].items())
 protected={p.relative_to(L).as_posix():sha(p) for d in ('Content','Config') for p in (L/d).rglob('*') if p.is_file()}
 stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];H=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp;ev=O/stamp
 H.mkdir(parents=True);ev.mkdir();(H/'Input').mkdir();(H/'Config').mkdir();write(H/'Input/plan.json',cpu);write(H/'gp008-marker.json',dict(task='MAIN224',fixed=True));write(O/'native-run.json',dict(host=str(H),evidence=str(ev)));write(ev/'protected-before.json',protected)
 for r in [x['file'] for x in cpu['textures']]+['fbx/SM_GP008_ThrustCone.fbx']:
  dst=H/'Input'/r;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(A/r,dst)
 write(H/'HostProject.uproject',dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=b) for n,b in [('PythonScriptPlugin',True),('EditorScriptingUtilities',True),('UdpMessaging',False),('TcpMessaging',False),('TraceUtilities',False)]]))
 (H/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n','utf-8');shutil.copy2(L/'Tools/CombatFeedback224-native.py',H/'native.py')
 env=os.environ.copy();env.update(WAYFARER_GP008_FIXED='MAIN224',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
 status=dict(task='MAIN224',host=str(H),evidence=str(ev),gpu=False,installed=False,state='running',passed=False)
 try:
  for phase in ('import','reload'):
   cmd=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(H/'native.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
   with (ev/(phase+'.log')).open('wb') as f:
    proc=subprocess.Popen(cmd,cwd=H,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW);status.update(pid=proc.pid,phase=phase);write(ev/'status.json',status);print(phase+' '+str(proc.pid),flush=True)
    try:rc=proc.wait(timeout=360)
    except BaseException:proc.kill();proc.wait();raise
   rp=H/(phase+'-result.json')
   if rp.exists():shutil.copy2(rp,ev/rp.name)
   assert rc==0 and rp.exists(),(phase,rc)
   result=read(rp);assert result['passed'],result.get('error') or result['checks']
  write(ev/'assets.json',{p.relative_to(H).as_posix():sha(p) for p in (H/'Content').rglob('*.uasset')});status.update(state='completed',passed=True)
 except BaseException as ex:status.update(state='failed',error=str(ex));raise
 finally:
  status.update(pid=None,productionUnchanged=all(sha(L/r)==h for r,h in protected.items()),sourceUnchanged=all(sha(A/r)==h for r,h in cpu['files'].items()));write(ev/'status.json',status)
if __name__=='__main__':main()
