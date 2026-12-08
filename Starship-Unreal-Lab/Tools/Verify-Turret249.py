"""Fixed new-host MAIN249 collision acceptance, ordinary token and NullRHI only."""
from pathlib import Path
import sys,os,ctypes,datetime,uuid,json,shutil,subprocess,importlib.util
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1];OUT=LAB/'Automation/Evidence/Turret249-20261030';ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/staging-p0-collision-fix'
s=importlib.util.spec_from_file_location('v248',LAB/'Tools/Verify-Turret248.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
def main():
    assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert M.R(OUT/'independent.json')['passed'];frozen=M.R(OUT/'package-before.json');assert all(M.sha(ART/p)==h for p,h in frozen.items())
    old=M.R(LAB/'Automation/Evidence/Deliveries248-20261030/native-run.json');assert old['passed'] and old['state']=='completed' and old['pid'] is None
    source=Path(old['host']);before=M.snap();stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp;e=OUT/stamp;assert not host.exists();host.mkdir();e.mkdir();(host/'Input').mkdir();(host/'Config').mkdir()
    M.W(e/'production-before.json',before);M.W(host/'turret249-marker.json',dict(task='MAIN249'))
    shutil.copytree(source/'Content/Turret248',host/'Content/Turret248');shutil.copy2(OUT/'native-plan.json',host/'Input/plan.json');shutil.copy2(LAB/'Tools/Turret249-native.py',host/'Turret249-native.py')
    M.W(host/'HostProject.uproject',dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=x) for n,x in [('PythonScriptPlugin',True),('EditorScriptingUtilities',True),('GeometryScripting',True),('UdpMessaging',False),('TcpMessaging',False),('TraceUtilities',False)]]))
    (host/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n','utf-8')
    env=os.environ.copy();env.update(WAYFARER_TURRET249_FIXED='MAIN249',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    command=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(host/'HostProject.uproject'),'-run=pythonscript','-script='+str(host/'Turret249-native.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-DDC-ForceMemoryCache','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
    state=dict(task='MAIN249',host=str(host),evidence=str(e),state='running',gpu=False,installed=False,normalToken=True)
    def put():M.W(e/'status.json',state);M.W(OUT/'native-run.json',state)
    put()
    try:
        for phase in ('create','reload'):
            with (e/(phase+'.log')).open('wb') as f:
                p=subprocess.Popen(command,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW);state.update(pid=p.pid,phase=phase);put()
                try:rc=p.wait(timeout=300)
                except subprocess.TimeoutExpired:p.kill();p.wait();raise
            result=host/(phase+'-result.json')
            if result.exists():shutil.copy2(result,e/result.name)
            assert rc==0 and result.exists(),(phase,rc)
            assert M.R(result)['completed'],M.R(result).get('error')
            assert M.R(result)['passed'],[x for x in M.R(result)['checks'] if not x['passed']][:4]
        state.update(state='completed',passed=True)
    except BaseException as ex:state.update(state='failed',passed=False,error=str(ex));raise
    finally:
        for f in host.glob('*-collision.txt'):shutil.copy2(f,e/f.name)
        state.update(pid=None,productionUnchanged=M.snap()==before,packageUnchanged=all(M.sha(ART/p)==h for p,h in frozen.items()));put()
    print(json.dumps(state,ensure_ascii=False))
if __name__=='__main__':main()
