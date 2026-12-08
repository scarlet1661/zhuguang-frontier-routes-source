"""MAIN274 fixed W03 materials/native acceptance, ordinary-token NullRHI only."""
from pathlib import Path
import sys,os,ctypes,datetime,uuid,json,shutil,subprocess,importlib.util,time,hashlib
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent
sys.path.insert(0,str(LAB/'Tools'))
OUT=LAB/'Automation/Evidence/MiningMaterials274-20261031'
ART=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-03-mining-surroundings-v1'
PKG=ART/'staging-p1-material-sample';P0=ART/'staging-p0'
def mod(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
M=mod('base274',LAB/'Tools/Verify-Turret248.py');G=mod('guard274',LAB/'Tools/Verify-ShippingRuntime.py')
def freeze(p,expected):
    assert M.sha(p/'SHA256SUMS')==expected
    entries={}
    for line in (p/'SHA256SUMS').read_text('utf-8-sig').splitlines():
        h,rel=line.split(None,1);rel=rel.lstrip('*');q=(p/rel).resolve();assert q.is_relative_to(p.resolve()) and q.is_file()
        assert M.sha(q)==h,(rel,'hash mismatch');entries[rel]=h
    files={x.relative_to(p).as_posix():M.sha(x) for x in p.rglob('*') if x.is_file()}
    assert set(files)==set(entries)|{'SHA256SUMS'},set(files)^set(entries)
    return files
def main():
    assert len(sys.argv)==1 and not ctypes.windll.shell32.IsUserAnAdmin()
    ctypes.windll.kernel32.SetErrorMode(0x8003);OUT.mkdir(exist_ok=True,parents=True)
    frozen=freeze(PKG,'0862c1ee0980721141c39b05ea301035ff275a610138b0eafb686bb799f4bf58')
    old=freeze(P0,'d9e6c04315d528c1dfa86cad5fa43518930d13b3561b859e298cd7dcd8d08de0')
    M.W(OUT/'package-before.json',frozen);M.W(OUT/'p0-before.json',old)
    before=M.snap();stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp;e=OUT/('native-'+stamp)
    (host/'Input').mkdir(parents=True);(host/'Config').mkdir();e.mkdir();M.W(e/'production-before.json',before)
    M.W(host/'mining274-marker.json',dict(task='MAIN274'));plan=M.R(P0/'manifest.json');M.W(host/'Input/plan.json',plan)
    shutil.copy2(PKG/'params/material_params.json',host/'Input/params.json')
    for f in (PKG/'textures').glob('*.png'):shutil.copy2(f,host/'Input'/f.name)
    for row in plan['pieces']:shutil.copy2(P0/row['fbx'],host/'Input'/Path(row['fbx']).name)
    for name in ('native.py','Surface.hlsl'):shutil.copy2(Path(__file__).parent/name,host/name)
    M.W(host/'HostProject.uproject',dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=x) for n,x in [('PythonScriptPlugin',True),('EditorScriptingUtilities',True),('ProceduralMeshComponent',True),('UdpMessaging',False),('TcpMessaging',False),('TraceUtilities',False)]]))
    (host/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n','utf-8')
    env=os.environ.copy();env.update(WAYFARER_MINING274_FIXED='MAIN274',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    cmd=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(host/'HostProject.uproject'),'-run=pythonscript','-script='+str(host/'native.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-DDC-ForceMemoryCache','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
    state=dict(task='MAIN274',host=str(host),evidence=str(e),state='running',gpu=False,installed=False,normalToken=True,personalSaveAccessed=False,pid=None)
    def put():M.W(e/'status.json',state);M.W(OUT/'native-run.json',state)
    put();print(json.dumps(state),flush=True)
    try:
        for phase in ('create','reload'):
            with (e/(phase+'.log')).open('wb') as log:
                p=subprocess.Popen(cmd,cwd=host,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
                state.update(pid=p.pid,phase=phase);put();start=time.monotonic();samples=0
                try:
                    while p.poll() is None:
                        assert time.monotonic()-start<600,'native timeout'
                        assert G.normal_token(G.W.HANDLE(int(p._handle))) and G.windows(p.pid)==0
                        assert not G.endpoints(p.pid),'Unexpected network endpoint'
                        G.require_no_authorization(G.processes(),e/'authorization.json',p.pid)
                        samples+=1;time.sleep(.5)
                except BaseException:p.kill();p.wait();raise
            M.W(e/(phase+'-safety.json'),dict(normalToken=True,windows=0,endpoints=0,samples=samples))
            result=host/(phase+'-result.json')
            if result.exists():shutil.copy2(result,e/result.name)
            assert p.returncode==0 and result.exists(),(phase,p.returncode)
            assert M.R(result)['completed'],M.R(result).get('error')
        state.update(state='completed',passed=all(M.R(host/(p+'-result.json'))['passed'] for p in ('create','reload')))
    except BaseException as ex:state.update(state='failed',passed=False,error=str(ex));raise
    finally:
        M.W(e/'assets.json',{str(p.relative_to(host)):M.sha(p) for p in (host/'Content').rglob('*.uasset')})
        state.update(pid=None,productionUnchanged=M.snap()==before,packageUnchanged=all(M.sha(PKG/p)==h for p,h in frozen.items()),p0Unchanged=all(M.sha(P0/p)==h for p,h in old.items()));put()
    print(json.dumps(state,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
