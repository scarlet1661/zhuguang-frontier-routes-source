"""Fixed r3-only CPU import/reload; no access to live maps or player saves."""
from pathlib import Path
import os,sys,ctypes,datetime,uuid,hashlib,json,shutil,subprocess
LAB=Path(__file__).resolve().parents[1];OUT=LAB/'Automation/Evidence/ConsoleR3-20261027'
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art';R1=ART/'ART-FUT-DETAIL-01-console-shell-v1-r3/staging';V1=ART/'ART-FUT-DETAIL-01-console-shell-v1/staging'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    assert not ctypes.windll.shell32.IsUserAnAdmin() and os.environ.get('WAYFARER_CONSOLE198_FIXED')=='MAIN198'
    ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
    report=read(OUT/'payload-review.json');assert report['passed']
    assert sha(R1/'SHA256SUMS.txt')==report['manifestHash']
    for source,files in ((R1,report['r3Files']),(V1,read(LAB/'Automation/Evidence/ConsoleR2-20261027/payload-review.json')['inventories']['v1'])):
        for rel,h in files.items():assert sha(source/rel)==h
    protected=read(LAB/'Automation/Evidence/TradeRelease-20261027/protected-before.json')
    assert all(sha(LAB/p)==h for p,h in protected.items())
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp;assert str(host).isascii() and not host.exists();host.mkdir(parents=True)
    evidence=OUT/stamp;evidence.mkdir();(host/'Input').mkdir()
    status=dict(task='MAIN201',host=str(host),evidence=str(evidence),gpu=False,noWindow=True,personalSaveAccessed=False,installed=False)
    def state(**kw):status.update(kw);write(evidence/'status.json',status)
    state(state='preparing');write(OUT/'native-run.json',dict(name=stamp));print(str(evidence),flush=True)
    try:
        plan=dict(meshes=[],textures=[])
        for name,count,variant,source in [('SM_ConsoleShell_A',112,'A',V1),('SM_ConsoleShell_B_LOD0',1114,'B',R1),('SM_ConsoleShell_B_LOD1',732,'B',R1),('SM_ConsoleShell_B_LOD2',112,'B',V1)]:
            p=source/'fbx'/f'{name}.fbx';shutil.copy2(p,host/'Input'/p.name)
            plan['meshes'].append(dict(name=name,file=p.name,sha256=sha(p),triangles=count,variant=variant,bounds=[[759,-182,78],[892,182,103]]))
        for p in sorted((V1/'textures').glob('*.png')):
            shutil.copy2(p,host/'Input'/p.name);plan['textures'].append(dict(name=p.stem,file=p.name,sha256=sha(p),kind=p.stem.split('_')[-1]))
        assert len(plan['textures'])==6
        write(host/'Input/plan.json',plan);write(evidence/'plan.json',plan);write(host/'console198-marker.json',dict(task='MAIN201'))
        project=host/'HostProject.uproject';write(project,dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=True) for n in ('PythonScriptPlugin','EditorScriptingUtilities','ProceduralMeshComponent')]+[dict(Name=n,Enabled=False) for n in ('UdpMessaging','TcpMessaging','TraceUtilities')]))
        (host/'Config').mkdir();(host/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n',encoding='utf-8')
        script=host/'console_native.py';shutil.copy2(LAB/'Tools/ConsoleR1-native.py',script)
        env=os.environ.copy();env.update(WAYFARER_CONSOLE198_FIXED='MAIN198',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        for k in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(k,None)
        base=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(project),'-run=pythonscript','-script='+str(script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
        results=[]
        for phase in ('import','reload'):
            state(state=phase)
            with (evidence/(phase+'.stdout.log')).open('wb') as stream:
                proc=subprocess.Popen(base+['-abslog='+str(host/(phase+'.log'))],cwd=host,env=env,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False);state(pid=proc.pid)
                try:code=proc.wait(timeout=360)
                except BaseException:proc.kill();proc.wait();raise
            state(pid=None)
            p=host/(phase+'-result.json')
            if p.exists():shutil.copy2(p,evidence/p.name)
            for export in host.glob(phase+'-*-render.json'):shutil.copy2(export,evidence/export.name)
            shutil.copy2(host/(phase+'.log'),evidence/(phase+'.log'))
            assert code==0 and p.exists() and read(p).get('completed'),f'{phase} diagnostic incomplete, inspect original receipt/log; exit {code}'
            results.append(read(p));print(phase+' diagnostic complete; accepted='+str(results[-1]['passed']),flush=True)
        assets={p.relative_to(host).as_posix():sha(p) for p in (host/'Content').rglob('*.uasset')}
        assert len(assets)==12,len(assets)
        write(evidence/'assets.json',assets)
        assert all(r['passed'] for r in results),'Native acceptance rejected; original import/reload diagnostics and host assets retained'
        stage=LAB/'Staging/Console201'/stamp;stage.mkdir(parents=True);shutil.copytree(host/'Content',stage/'Content')
        write(stage/'candidate.json',dict(task='MAIN201',sourceEvidence=str(evidence),assets=assets,gpuVerified=False,installed=False,combinedLodChain=False))
        state(state='completed',passed=True,exitCode=0,retainedCandidate=str(stage))
    except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
    finally:
        same=all(sha(LAB/p)==h for p,h in protected.items());sourceSame=all(sha(source/p)==h for source,files in ((R1,report['r3Files']),(V1,read(LAB/'Automation/Evidence/ConsoleR2-20261027/payload-review.json')['inventories']['v1'])) for p,h in files.items())
        state(productionUnchanged=same,artSourceUnchanged=sourceSame)
        assert same and sourceSame,'Protected data changed: inspect without reverting concurrent edits'
if __name__=='__main__':main()
