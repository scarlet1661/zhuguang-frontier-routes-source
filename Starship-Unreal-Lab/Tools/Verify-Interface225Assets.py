"""Fixed ART-UI-01 B1 seven-brush import. NullRHI, new host, no production writes."""
from pathlib import Path
import os,sys,json,ctypes,datetime,uuid,subprocess,hashlib,shutil
L=Path(__file__).resolve().parents[1];O=L/'Automation/Evidence/Interface225-20261029'
A=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b1'
read=lambda p:json.loads(p.read_text('utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf-8')
def main():
 assert sys.argv[1:]==['native'] and not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
 check=read(O/'package-check.json');assert check['sha256sums']==sha(A/'SHA256SUMS.txt')=='2d967446a651292094b3189ced1d369328f71d8172a1e809059f034f3f6780b9'
 assert all(sha(A/r['path'])==r['sha256'] for r in check['entries'])
 assert read(O/'check-input/reports/check.json')['passed']==13
 protected={p.relative_to(L).as_posix():sha(p) for d in ('Content','Config') for p in (L/d).rglob('*') if p.is_file()}
 stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];H=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp;ev=O/('assets-'+stamp)
 H.mkdir(parents=True);ev.mkdir();(H/'Input/textures').mkdir(parents=True);(H/'Config').mkdir()
 files=sorted((A/'textures').glob('*.png'));assert len(files)==7
 write(H/'Input/plan.json',dict(textures=[dict(file='textures/'+p.name) for p in files]));write(H/'ui225-marker.json',dict(task='MAIN225',fixed=True))
 write(O/'native-run.json',dict(host=str(H),evidence=str(ev)));write(ev/'protected-before.json',protected)
 for p in files:shutil.copy2(p,H/'Input/textures'/p.name)
 write(H/'HostProject.uproject',dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=b) for n,b in [('PythonScriptPlugin',True),('EditorScriptingUtilities',True),('UdpMessaging',False),('TcpMessaging',False),('TraceUtilities',False)]]))
 (H/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n','utf-8');shutil.copy2(L/'Tools/Interface225-native.py',H/'native.py')
 env=os.environ.copy();env.update(WAYFARER_UI225_FIXED='MAIN225',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
 status=dict(task='MAIN225',host=str(H),evidence=str(ev),gpu=False,installed=False,state='running',passed=False)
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
   result=read(rp);assert result['passed'],result
  write(ev/'assets.json',{p.relative_to(H).as_posix():sha(p) for p in (H/'Content').rglob('*.uasset')});status.update(state='completed',passed=True)
 except BaseException as ex:status.update(state='failed',error=str(ex));raise
 finally:
  status.update(pid=None,productionUnchanged=all(sha(L/r)==h for r,h in protected.items()),sourceUnchanged=all(sha(A/r['path'])==r['sha256'] for r in check['entries']));write(ev/'status.json',status)
if __name__=='__main__':main()
