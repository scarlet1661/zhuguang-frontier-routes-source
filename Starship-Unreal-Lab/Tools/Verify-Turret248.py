"""Fixed GP010 MAIN248 native import/reopen in a new ordinary-token NullRHI host."""
from pathlib import Path
import os,sys,json,hashlib,shutil,subprocess,datetime,uuid,ctypes
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1];OUT=LAB/'Automation/Evidence/Deliveries248-20261030';ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/staging-p0'
def R(p):return json.loads(p.read_text('utf-8-sig'))
def W(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf-8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def snap():return {str(p.relative_to(LAB)):sha(p) for d in ('Content','Config','SourceData','Binaries','Plugins/WayfarerRuntime/Source','Plugins/WayfarerRuntime/Binaries') for p in (LAB/d).rglob('*') if p.is_file()}
def main():
    assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert R(OUT/'turret-independent.json')['passed'];frozen=R(OUT/'turret-hashes-before.json');assert all(sha(ART/p)==h for p,h in frozen.items())
    before=snap()
    if (OUT/'production-before-native.json').exists():assert R(OUT/'production-before-native.json')==before
    else:W(OUT/'production-before-native.json',before)
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];host=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp;e=OUT/stamp
    assert not host.exists() and str(host).isascii();(host/'Input').mkdir(parents=True);(host/'Config').mkdir();e.mkdir()
    plan=R(OUT/'turret-native-plan.json');W(host/'Input/plan.json',plan);W(host/'turret248-marker.json',dict(task='MAIN248'))
    for m in plan['meshes']:shutil.copy2(ART/'fbx'/m['file'],host/'Input'/m['file'])
    W(host/'HostProject.uproject',dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=v) for n,v in [('PythonScriptPlugin',True),('EditorScriptingUtilities',True),('ProceduralMeshComponent',True),('UdpMessaging',False),('TcpMessaging',False),('TraceUtilities',False)]]))
    (host/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n','utf-8')
    script=host/'Turret248-native.py';shutil.copy2(LAB/'Tools/Turret248-native.py',script)
    env=os.environ.copy();env.update(WAYFARER_TURRET248_FIXED='MAIN248',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    cmd=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(host/'HostProject.uproject'),'-run=pythonscript','-script='+str(script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-DDC-ForceMemoryCache','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
    status=dict(task='MAIN248',host=str(host),evidence=str(e),state='running',gpu=False,installed=False,personalSaveAccessed=False)
    W(OUT/'native-run.json',status)
    try:
        for phase in ('import','reload'):
            with (e/(phase+'.log')).open('wb') as f:
                p=subprocess.Popen(cmd,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW);status.update(pid=p.pid,phase=phase);W(e/'status.json',status)
                try:rc=p.wait(timeout=360)
                except subprocess.TimeoutExpired:p.kill();p.wait();raise
            rp=host/(phase+'-result.json')
            if rp.exists():shutil.copy2(rp,e/rp.name)
            assert rc==0 and rp.exists(),(phase,rc)
            assert R(rp)['completed'],R(rp).get('error')
        status.update(state='completed',passed=all(R(host/(ph+'-result.json'))['passed'] for ph in ('import','reload')))
    except BaseException as ex:status.update(state='failed',error=str(ex));raise
    finally:
        for f in host.glob('*-render.json'):shutil.copy2(f,e/f.name)
        status.update(pid=None,productionUnchanged=snap()==before,packageUnchanged=all(sha(ART/p)==h for p,h in frozen.items()));W(e/'status.json',status);W(OUT/'native-run.json',status)
    print(json.dumps(status,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
