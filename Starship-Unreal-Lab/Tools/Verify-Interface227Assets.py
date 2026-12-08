"""Fixed B3 source -> native candidate. Ordinary token, no windows, no GPU."""
from pathlib import Path
import os,sys,json,ctypes,datetime,uuid,subprocess,hashlib,shutil
L=Path(__file__).resolve().parents[1];O=L/'Automation/Evidence/Interface227-20261029'
A=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b3'
read=lambda p:json.loads(p.read_text('utf-8-sig'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf-8')
def main():
 assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
 c=read(O/'package-check.json');assert c['passed'] and sha(A/'SHA256SUMS.txt')==c['sha256sums'] and all(sha(A/r['path'])==r['sha256'] for r in c['entries'])
 protected={p.relative_to(L).as_posix():sha(p) for d in ('Content','Config') for p in (L/d).rglob('*') if p.is_file()}
 stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];H=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp;ev=O/('assets-'+stamp);H.mkdir(parents=True);ev.mkdir();(H/'Input').mkdir();(H/'Config').mkdir()
 names=set(read(A/'manifest.json')['delivered']);rows=[s for s in read(A/'data/signs-b3.json')['signs'] if s['name'] in names];assert len(rows)==23
 write(H/'Input/plan.json',dict(signs=rows));write(H/'ui227-marker.json',dict(task='MAIN227'))
 shutil.copytree(A/'fbx',H/'Input/fbx')
 # Import fresh candidates at final package names. Four old caps retain legacy
 # reimport unit settings; never let those settings silently scale new text.
 for rel in ('Content/Wayfarer/Materials','Content/Wayfarer/Runtime/FreightArt132/Materials'):
  shutil.copytree(L/rel,H/rel)
 write(H/'HostProject.uproject',dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=b) for n,b in [('PythonScriptPlugin',True),('EditorScriptingUtilities',True),('ProceduralMeshComponent',True),('UdpMessaging',False),('TcpMessaging',False),('TraceUtilities',False)]]))
 (H/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n','utf-8');shutil.copy2(L/'Tools/Interface227-native.py',H/'native.py')
 write(O/'native-run.json',dict(host=str(H),evidence=str(ev)));write(ev/'protected-before.json',protected)
 status=dict(task='MAIN227',host=str(H),evidence=str(ev),gpu=False,installed=False,state='running',passed=False)
 env=os.environ.copy();env.update(WAYFARER_UI227_FIXED='MAIN227',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
 try:
  for phase in ('import','reload'):
   cmd=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(H/'native.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
   with (ev/(phase+'.log')).open('wb') as f:
    p=subprocess.Popen(cmd,cwd=H,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW);status.update(pid=p.pid,phase=phase);write(ev/'status.json',status);print(phase+' '+str(p.pid),flush=True)
    try:rc=p.wait(timeout=360)
    except BaseException:p.kill();p.wait();raise
   for rp in H.glob(phase+'-*.json'):shutil.copy2(rp,ev/rp.name)
   assert rc==0 and read(ev/(phase+'-result.json'))['passed'],(phase,rc)
  assets={('Content/Wayfarer/Runtime/FreightArt132/Signs/'+s['name']+'.uasset'):sha(H/'Content/Wayfarer/Runtime/FreightArt132/Signs'/(s['name']+'.uasset')) for s in rows}
  write(ev/'assets.json',assets);status.update(state='completed',passed=True)
 except BaseException as ex:status.update(state='failed',error=str(ex));raise
 finally:
  status.update(pid=None,productionUnchanged=all(sha(L/r)==h for r,h in protected.items()),sourceUnchanged=all(sha(A/r['path'])==r['sha256'] for r in c['entries']));write(ev/'status.json',status)
if __name__=='__main__':main()
