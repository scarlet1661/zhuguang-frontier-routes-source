"""Fixed WORLD02 P1 ordinary-token isolated native acceptance; no GPU/live writes."""
from pathlib import Path
import sys,os,ctypes,datetime,uuid,json,shutil,subprocess,importlib.util,time
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1];OUT=LAB/'Automation/Evidence/World269-20261031'
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p1'
def mod(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
M=mod('world269base',LAB/'Tools/Verify-Turret248.py');G=mod('world269guard',LAB/'Tools/Verify-ShippingRuntime.py')
def main():
    materials=sys.argv[1:]==['--materials'];assert sys.argv[1:] in ([],['--materials']) and not ctypes.windll.shell32.IsUserAnAdmin()
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    frozen=M.R(OUT/'package-before.json')
    assert M.sha(ART/'SHA256SUMS.txt')=='6283ac4053e7227b9ca7b6fc6ed08d0a3610f63becaa532df688f996fa7bfae8'
    assert all(M.sha(ART/p)==h for p,h in frozen.items())
    before=M.snap();stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp;e=OUT/(('materials-' if materials else 'native-')+stamp)
    (host/'Input').mkdir(parents=True);(host/'Config').mkdir();e.mkdir();M.W(e/'production-before.json',before)
    M.W(host/'world269-marker.json',dict(task='MAIN269'));plan=M.R(ART/'data/assembly.json');assert len(plan['units'])==38
    M.W(host/'Input/plan.json',plan)
    script='World269-materials.py' if materials else 'World269-native.py';prefix='materials-' if materials else ''
    if materials:
        old=M.R(OUT/'native-run.json');assert old['state']=='completed' and old['pid'] is None
        # Source buffers are valid even when subsequent LOD material remapping
        # is the remaining failed adapter check this mode is fixing.
        independent=M.R(OUT/'native-independent.json');assert independent['meshCount']==114
        assert all(r['topology'] and r['semanticMaterial'] and r['positionMaxErrorCm']<.01 and r['witnessMaxErrorCm']<.01 for r in independent['meshes'])
        for rel,h in M.R(Path(old['evidence'])/'assets.json').items():
            assert Path(rel).as_posix().startswith('Content/World269/') and M.sha(Path(old['host'])/rel)==h
            dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(Path(old['host'])/rel,dst)
        shutil.copy2(ART/'data/materials.json',host/'Input/materials.json')
        for f in (ART/'textures').glob('*.png'):shutil.copy2(f,host/'Input'/f.name)
    else:
        for row in plan['units']:
            for s in row['lods']:shutil.copy2(ART/s['fbx'],host/'Input'/Path(s['fbx']).name)
    shutil.copy2(LAB/'Tools'/script,host/script)
    M.W(host/'HostProject.uproject',dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=x) for n,x in [('PythonScriptPlugin',True),('EditorScriptingUtilities',True),('ProceduralMeshComponent',True),('UdpMessaging',False),('TcpMessaging',False),('TraceUtilities',False)]]))
    (host/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n','utf-8')
    env=os.environ.copy();env.update(WAYFARER_WORLD269_FIXED='MAIN269',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    cmd=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(host/'HostProject.uproject'),'-run=pythonscript','-script='+str(host/script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-DDC-ForceMemoryCache','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
    state=dict(task='MAIN269',host=str(host),evidence=str(e),state='running',gpu=False,installed=False,normalToken=True,personalSaveAccessed=False)
    def put():M.W(e/'status.json',state);M.W(OUT/('materials-run.json' if materials else 'native-run.json'),state)
    put();print(json.dumps(state),flush=True)
    try:
        for phase in ('create','reload'):
            with (e/(phase+'.log')).open('wb') as f:
                p=subprocess.Popen(cmd,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
                state.update(pid=p.pid,phase=phase);put();start=time.monotonic();samples=0
                try:
                    while p.poll() is None:
                        assert time.monotonic()-start<600,'native timeout'
                        assert G.normal_token(G.W.HANDLE(int(p._handle))) and G.windows(p.pid)==0
                        ep=G.endpoints(p.pid);assert not ep,('network endpoint',ep)
                        G.require_no_authorization(G.processes(),e/'authorization.json',p.pid)
                        samples+=1;time.sleep(.5)
                    M.W(e/(phase+'-safety.json'),dict(normalToken=True,windows=0,endpoints=0,samples=samples))
                except BaseException:p.kill();p.wait();raise
            result=host/(prefix+phase+'-result.json')
            if result.exists():shutil.copy2(result,e/result.name)
            assert p.returncode==0 and result.exists(),(phase,p.returncode)
            assert M.R(result)['completed'],M.R(result).get('error')
        state.update(state='completed',passed=all(M.R(host/(prefix+p+'-result.json'))['passed'] for p in ('create','reload')))
    except BaseException as ex:state.update(state='failed',passed=False,error=str(ex));raise
    finally:
        for f in host.glob('*-render.json'):shutil.copy2(f,e/f.name)
        M.W(e/'assets.json',{str(p.relative_to(host)):M.sha(p) for p in (host/'Content').rglob('*.uasset')})
        state.update(pid=None,productionUnchanged=M.snap()==before,packageUnchanged=all(M.sha(ART/p)==h for p,h in frozen.items()));put()
    print(json.dumps(state,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
