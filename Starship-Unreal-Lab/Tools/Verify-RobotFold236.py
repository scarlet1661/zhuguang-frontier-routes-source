"""Fixed MAIN236 frozen robot fold review. CPU/NullRHI only; never installs."""
from pathlib import Path
import sys, os, json, hashlib, importlib, importlib.util, math, ctypes, datetime, uuid, shutil, subprocess
import numpy as np

LAB = Path(__file__).resolve().parents[1]
ART = LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006-ROBOT-engineer-v1/staging-p0-fold'
OUT = LAB/'Automation/Evidence/RobotFold236-20261030'
HASH = 'a6933958ca69b810fdc9a2dd34736885a6a80db8aff2a108c21be6e6745cb74b'
V = importlib.import_module('Verify-EngineerCharacter216')
sha, read, write = V.sha, V.read, V.write

def guard():
    assert sha(ART/'SHA256SUMS.txt') == HASH
    files = {}
    for line in (ART/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        h, r = line.split(maxsplit=1); r = r.lstrip('*'); p = (ART/r).resolve()
        assert p.is_relative_to(ART.resolve()) and r not in files and sha(p) == h.lower(), r
        files[r] = h.lower()
    assert len(files) == 27
    assert {p.relative_to(ART).as_posix() for p in ART.rglob('*') if p.is_file()} == set(files)|{'SHA256SUMS.txt'}
    return files

def cpu():
    guard(); assert not (OUT/'cpu-review.json').exists()
    spec = importlib.util.spec_from_file_location('raw236', ART/'source/fbx_raw.py')
    raw = importlib.util.module_from_spec(spec); spec.loader.exec_module(raw)
    tree = raw.parse_fbx(ART/'fbx/SK_RobotA_Greybox.fbx'); objects = raw.find(tree,'Objects')[0][2]
    con = [n[1] for n in raw.find(raw.find(tree,'Connections')[0][2],'C')]
    models = {n[1][0]:n for n in raw.find(objects,'Model')}
    name = lambda n:n[1][1].split(b'\0')[0].decode()
    bones = {i:name(n) for i,n in models.items() if n[1][2] == b'LimbNode'}
    parents = {bones[c[1]]:name(models[c[2]]) for c in con if c[0] == b'OO' and c[1] in bones and c[2] in models}
    rig = read(ART/'reports/rig-signed.json')['joints']; expected = [r['bone'] for r in rig]
    checks = []; findings = []
    def check(n,v,d=None): checks.append(dict(name=n,passed=bool(v),detail=d))
    check('exact 21 bones',len(bones)==21 and set(bones.values())==set(expected))
    check('source parents',all(parents.get(r['bone'])==(r['parent'] or 'Armature') for r in rig),parents)
    check('unit cm',raw.props70(raw.find(tree,'GlobalSettings')[0])['UnitScaleFactor']==[1.0])
    geo = raw.find(objects,'Geometry'); assert len(geo)==1; geo=geo[0]
    xyz = np.array(raw.find(geo[2],'Vertices')[0][1][0]).reshape(-1,3)*[1,-1,1]
    indices = np.array(raw.find(geo[2],'PolygonVertexIndex')[0][1][0]); tri=np.where(indices<0,-indices-1,indices).reshape(-1,3)
    weight=np.zeros(len(xyz)); count=np.zeros(len(xyz),int); assigned=['']*len(xyz)
    for cluster in raw.find(objects,'Deformer'):
        if cluster[1][2] != b'Cluster': continue
        bn=[bones[c[1]] for c in con if c[0]==b'OO' and c[2]==cluster[1][0] and c[1] in bones][0]
        ix=raw.find(cluster[2],'Indexes')
        if not ix:continue
        ws=raw.find(cluster[2],'Weights')[0][1][0]
        for i,w in zip(ix[0][1][0],ws):
            weight[i]+=w; count[i]+=w>0
            if w>0: assigned[i]=bn
    check('rigid normalized single bone',max(abs(weight-1))<1e-7 and min(count)==max(count)==1)
    check('6072 finite nondegenerate triangles',len(tri)==6072 and np.isfinite(xyz).all() and np.linalg.norm(np.cross(xyz[tri[:,1]]-xyz[tri[:,0]],xyz[tri[:,2]]-xyz[tri[:,0]]),axis=1).min()>1e-8)
    material_names=[name(n) for n in raw.find(objects,'Material')]
    check('two source material slots',len(material_names)==2,material_names)
    oldrig={r['bone']:r for r in read(ART/'reports/rig.json')['bones']}
    for r in rig:
        if 'test' not in r:continue
        test=r['test']; axis=np.array(r['axisBlenderWorld'],float); axis=axis*([-1,1,-1] if r['joint']=='rot' else [1,-1,1])
        if r['joint']=='rot':
            p=np.array(test['pointUE_at0'])-r['pivotUE']; angle=math.radians(test['valueDeg'])
            end=np.array(r['pivotUE'])+p*math.cos(angle)+np.cross(axis,p)*math.sin(angle)+axis*np.dot(axis,p)*(1-math.cos(angle))
            error=float(np.linalg.norm(end-test['pointUE_atPlus']))
            check(r['bone']+' independent signed endpoint',error<.002,error)
            stated=oldrig[r['bone']].get('axisUEPseudoVector')
            if stated is not None and not np.allclose(stated,axis,atol=1e-5):
                findings.append(dict(id='E236-01',file='reports/rig.json',bone=r['bone'],field='axisUEPseudoVector',actual=stated,expected=axis.tolist(),blockingScope='interface-document-only'))
    plan=dict(task='MAIN236',requiredBones=expected,rig=rig,parents=parents,materials=material_names,
              vertices=[dict(p=p.tolist(),bone=b) for p,b in zip(xyz,assigned)],bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()])
    write(OUT/'plan.json',plan)
    result=dict(task='MAIN236',passed=all(c['passed'] for c in checks),checks=checks,findings=findings,triangles=len(tri),vertices=len(xyz),gpu=False,installed=False)
    write(OUT/'cpu-review.json',result); write(OUT/'protected-before.json',V.snapshot());guard()
    print(json.dumps(dict(passed=result['passed'],checks=len(checks),findings=len(findings),failed=[r for r in checks if not r['passed']]),ensure_ascii=False),flush=True)
    assert result['passed']

def native():
    guard(); assert read(OUT/'cpu-review.json')['passed']; assert not (OUT/'native-run.json').exists()
    assert not ctypes.windll.shell32.IsUserAnAdmin(); ctypes.windll.kernel32.SetErrorMode(0x8003)
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp; host.mkdir();(host/'Input').mkdir();(host/'Config').mkdir()
    ev=OUT/stamp;ev.mkdir();write(OUT/'native-run.json',dict(host=str(host),evidence=str(ev)))
    plan=read(OUT/'plan.json');plan['files']={}
    for file in ('SK_RobotA_Greybox.fbx',):
        shutil.copy2(ART/'fbx'/file,host/'Input'/file);plan['files'][file]=sha(ART/'fbx'/file)
    write(host/'Input/plan.json',plan);write(host/'robot236-marker.json',dict(task='MAIN236',sourceManifest=HASH))
    project=host/'HostProject.uproject'
    write(project,dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=True) for n in ('PythonScriptPlugin','EditorScriptingUtilities')]+[dict(Name=n,Enabled=False) for n in ('UdpMessaging','TcpMessaging','TraceUtilities')]))
    (host/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n',encoding='utf-8')
    script=host/'robot236_native.py';shutil.copy2(LAB/'Tools/RobotFold236-native.py',script)
    status=dict(task='MAIN236',host=str(host),evidence=str(ev),gpu=False,installed=False,pid=None,personalSaveAccessed=False)
    def state(**kw):status.update(kw);write(ev/'status.json',status)
    before=read(OUT/'protected-before.json');assert V.snapshot()==before
    env=os.environ.copy();env.update(WAYFARER_ROBOT236_FIXED='MAIN236',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    for k in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(k,None)
    args=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(project),'-run=pythonscript','-script='+str(script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
    results=[]
    try:
        for phase in ('import','reload'):
            state(state=phase)
            with (ev/(phase+'.stdout.log')).open('wb') as out:
                p=subprocess.Popen(args+['-abslog='+str(host/(phase+'.log'))],cwd=host,env=env,stdout=out,stderr=subprocess.STDOUT,shell=False,creationflags=subprocess.CREATE_NO_WINDOW);state(pid=p.pid)
                try:exitcode=p.wait(360)
                except BaseException:p.kill();p.wait();raise
            state(pid=None)
            for f in (host/(phase+'-result.json'),host/(phase+'.log')):
                if f.exists():shutil.copy2(f,ev/f.name)
            r=read(ev/(phase+'-result.json'));results.append(r)
            print(phase+' completed='+str(r['completed'])+' passed='+str(r['passed']),flush=True)
            assert exitcode==0 and r['completed'],r.get('error')
            if not r['passed']:break
        write(ev/'assets.json',{p.relative_to(host).as_posix():sha(p) for p in (host/'Content').rglob('*.uasset')})
        state(state='completed',passed=len(results)==2 and all(r['passed'] for r in results))
    except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
    finally:guard();same=V.snapshot()==before;state(productionUnchanged=same,artSourceUnchanged=True);assert same

if __name__=='__main__':
    assert sys.argv[1:] in (['cpu'],['native']);globals()[sys.argv[1]]()
