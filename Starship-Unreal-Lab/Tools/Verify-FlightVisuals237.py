"""Fixed frozen ART-FLIGHT-01 P1 native import only. No runtime installation/GPU."""
from pathlib import Path
import sys,os,json,importlib,importlib.util,ctypes,datetime,uuid,shutil,subprocess
import numpy as np
V=importlib.import_module('Verify-EngineerCharacter216');sha,read,write=V.sha,V.read,V.write
L=V.LAB;A=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-FLIGHT-01-flight-visuals-v1/staging-p1'
O=L/'Automation/Evidence/FlightVisuals237-20261030';HASH='1db2b8ea6c7282a94938b50f981efc8d3391f41df007d625fbd9ba27ff8bff87'
def guard():
    assert sha(A/'SHA256SUMS.txt')==HASH
    files=read(O/'package-review.json')['filesBefore']
    assert len(files)==50 and all(sha(A/r)==h for r,h in files.items())
    assert {p.relative_to(A).as_posix() for p in A.rglob('*') if p.is_file()}==set(files)|{'SHA256SUMS.txt'}
def run():
    guard();assert read(O/'author-check.json')['pass'];assert not (O/'native-run.json').exists()
    assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
    spec=importlib.util.spec_from_file_location('raw237',A/'source/fbx_raw.py');raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
    plan=dict(meshes=[],textures=[],files={})
    for file in sorted((A/'fbx').glob('*.fbx')):
        tree=raw.parse_fbx(file);objects=raw.find(tree,'Objects')[0][2];points=[];count=0
        for g in raw.find(objects,'Geometry'):
            if g[1][2]!=b'Mesh':continue
            points.extend(np.array(raw.find(g[2],'Vertices')[0][1][0]).reshape(-1,3).tolist());ix=raw.find(g[2],'PolygonVertexIndex')[0][1][0]
            assert len(ix)%3==0;count+=len(ix)//3
        xyz=np.array(points)*[1,-1,1]
        plan['meshes'].append(dict(file=file.name,name=file.stem,triangles=count,bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()],materials=[n[1][1].split(b'\0')[0].decode() for n in raw.find(objects,'Material')]))
    from PIL import Image
    for file in sorted((A/'textures').glob('*.png')):
        with Image.open(file) as im:plan['textures'].append(dict(file=file.name,name=file.stem,mode=im.mode,size=list(im.size),srgb=file.stem.startswith('T_ATM_')))
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp;host.mkdir();(host/'Input').mkdir();(host/'Config').mkdir();ev=O/stamp;ev.mkdir()
    write(O/'native-run.json',dict(host=str(host),evidence=str(ev)))
    for folder in ('fbx','textures'):
        for file in (A/folder).iterdir():
            if file.suffix not in ('.fbx','.png'):continue
            shutil.copy2(file,host/'Input'/file.name);plan['files'][file.name]=sha(file)
    write(host/'Input/plan.json',plan);write(O/'plan.json',plan);write(host/'flight237-marker.json',dict(task='MAIN237',sourceManifest=HASH))
    project=host/'HostProject.uproject';write(project,dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=True) for n in ('PythonScriptPlugin','EditorScriptingUtilities','ProceduralMeshComponent')]+[dict(Name=n,Enabled=False) for n in ('UdpMessaging','TcpMessaging','TraceUtilities')]))
    (host/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n',encoding='utf-8')
    script=host/'flight237_native.py';shutil.copy2(L/'Tools/FlightVisuals237-native.py',script)
    before=V.snapshot();write(O/'protected-before.json',before)
    status=dict(task='MAIN237',host=str(host),evidence=str(ev),gpu=False,installed=False,pid=None,personalSaveAccessed=False)
    def state(**kw):status.update(kw);write(ev/'status.json',status)
    env=os.environ.copy();env.update(WAYFARER_FLIGHT237_FIXED='MAIN237',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    for key in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(key,None)
    args=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(project),'-run=pythonscript','-script='+str(script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
    results=[]
    try:
        for phase in ('import','reload'):
            state(state=phase)
            with (ev/(phase+'.stdout.log')).open('wb') as out:
                proc=subprocess.Popen(args+['-abslog='+str(host/(phase+'.log'))],cwd=host,env=env,stdout=out,stderr=subprocess.STDOUT,shell=False,creationflags=subprocess.CREATE_NO_WINDOW);state(pid=proc.pid)
                try:code=proc.wait(360)
                except BaseException:proc.kill();proc.wait();raise
            state(pid=None)
            for file in (host/(phase+'-result.json'),host/(phase+'.log')):
                if file.exists():shutil.copy2(file,ev/file.name)
            result=read(ev/(phase+'-result.json'));results.append(result);print(phase+' completed='+str(result['completed'])+' passed='+str(result['passed']),flush=True)
            assert code==0 and result['completed'],result.get('error')
            if not result['passed']:break
        write(ev/'assets.json',{p.relative_to(host).as_posix():sha(p) for p in (host/'Content').rglob('*.uasset')})
        state(state='completed',passed=len(results)==2 and all(r['passed'] for r in results))
    except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
    finally:guard();same=V.snapshot()==before;state(productionUnchanged=same,artSourceUnchanged=True);assert same
if __name__=='__main__':assert sys.argv[1:]==['native'];run()
