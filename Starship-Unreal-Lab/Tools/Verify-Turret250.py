"""Fixed ordinary-token isolated MAIN250 native acceptance; no GPU/live writes."""
from pathlib import Path
import sys,os,ctypes,datetime,uuid,json,shutil,subprocess,importlib.util
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1];OUT=LAB/'Automation/Evidence/Turret250-20261030';ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/staging-p1-material'
s=importlib.util.spec_from_file_location('v248',LAB/'Tools/Verify-Turret248.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
def main():
    assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert M.R(OUT/'independent.json')['passed'];frozen=M.R(OUT/'package-before.json');assert all(M.sha(ART/p)==h for p,h in frozen.items())
    old=M.R(LAB/'Automation/Evidence/Turret249-20261030/native-run.json');assert old['passed'] and old['pid'] is None
    before=M.snap();stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];resume=sys.argv[1:]==['--resume'];assert sys.argv[1:] in ([],['--resume'])
    if resume:
        previous=M.R(OUT/'native-run.json');assert previous['pid'] is None and previous['productionUnchanged']
        host=Path(previous['host']);assert host.parent==Path(os.environ['TEMP'])/'WayfarerRuntimeBuild';assert M.R(host/'turret250-marker.json')['task']=='MAIN250'
        e=OUT/('retry-'+stamp);e.mkdir();M.W(e/'production-before.json',before)
        if (host/'create-result.json').exists():
            r=M.R(host/'create-result.json');assert not r['completed'];shutil.copy2(host/'Turret250-native.py',e/'previous-native.py');(host/'create-result.json').rename(host/('failed-create-'+stamp+'.json'))
    else:
        host=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp;e=OUT/stamp
        (host/'Input').mkdir(parents=True);(host/'Config').mkdir();e.mkdir();M.W(e/'production-before.json',before);M.W(host/'turret250-marker.json',dict(task='MAIN250'))
        shutil.copytree(Path(old['host'])/'Content/Turret249',host/'Content/Turret249');shutil.copytree(Path(old['host'])/'Content/Turret248',host/'Content/Turret248')
        shutil.copytree(LAB/'Content/Wayfarer/Materials',host/'Content/Wayfarer/Materials')
    # Original industrial graph's pattern texture dependencies keep their package paths.
    if not resume and (LAB/'Content/Wayfarer/Textures').exists():shutil.copytree(LAB/'Content/Wayfarer/Textures',host/'Content/Wayfarer/Textures')
    plan=M.R(OUT/'native-plan.json');M.W(host/'Input/plan.json',plan)
    for row in plan['meshes']:shutil.copy2(ART/'fbx'/row['file'],host/'Input'/row['file'])
    shutil.copy2(LAB/'Tools/Turret250-native.py',host/'Turret250-native.py')
    M.W(host/'HostProject.uproject',dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=x) for n,x in [('PythonScriptPlugin',True),('EditorScriptingUtilities',True),('GeometryScripting',True),('ProceduralMeshComponent',True),('UdpMessaging',False),('TcpMessaging',False),('TraceUtilities',False)]]))
    (host/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n','utf-8')
    env=os.environ.copy();env.update(WAYFARER_TURRET250_FIXED='MAIN250',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    command=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(host/'HostProject.uproject'),'-run=pythonscript','-script='+str(host/'Turret250-native.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-DDC-ForceMemoryCache','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
    state=dict(task='MAIN250',host=str(host),evidence=str(e),state='running',gpu=False,installed=False,normalToken=True)
    def put():M.W(e/'status.json',state);M.W(OUT/'native-run.json',state)
    put()
    try:
        for phase in ('create','reload'):
            with (e/(phase+'.log')).open('wb') as f:
                p=subprocess.Popen(command,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW);state.update(pid=p.pid,phase=phase);put()
                try:rc=p.wait(timeout=360)
                except subprocess.TimeoutExpired:p.kill();p.wait();raise
            result=host/(phase+'-result.json')
            if result.exists():shutil.copy2(result,e/result.name)
            assert rc==0 and result.exists(),(phase,rc)
            assert M.R(result)['completed'],M.R(result).get('error')
        state.update(state='completed',passed=all(M.R(host/(p+'-result.json'))['passed'] for p in ('create','reload')))
    except BaseException as ex:state.update(state='failed',passed=False,error=str(ex));raise
    finally:
        for f in host.glob('*-render.json'):shutil.copy2(f,e/f.name)
        if (host/'Content/Turret250').exists():M.W(e/'assets.json',{str(p.relative_to(host)):M.sha(p) for p in (host/'Content/Turret250').rglob('*') if p.is_file()})
        state.update(pid=None,productionUnchanged=M.snap()==before,packageUnchanged=all(M.sha(ART/p)==h for p,h in frozen.items()));put()
    print(json.dumps(state,ensure_ascii=False))
if __name__=='__main__':main()
