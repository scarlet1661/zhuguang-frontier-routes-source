"""Fixed frozen MAIN216 character acceptance. Never installs or reads player saves."""
from pathlib import Path
import sys, json, hashlib, importlib.util, collections, datetime, os, uuid, shutil, ctypes, subprocess
import numpy as np
from PIL import Image
LAB=Path(__file__).resolve().parents[1]
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006-NPC-engineer-v1/staging-p1-r2'
OUT=LAB/'Automation/Evidence/EngineerCharacterR2-20261028'
CONTRACT=LAB/'Docs/ArtContracts/ART-GP-006-NPC-engineer-v1.json'
HASH='98739bfbe7c6e3485c3604f408bf32494345d956b2b52adcd98ba91b8694ea4f'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def guard():
    assert sha(ART/'SHA256SUMS.txt')==HASH
    files={}
    for line in (ART/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        h,rel=line.split(maxsplit=1);rel=rel.lstrip('*');p=(ART/rel).resolve()
        assert p.is_relative_to(ART.resolve()) and rel not in files and sha(p)==h.lower(),rel
        files[rel]=h.lower()
    assert len(files)==40
    assert set(p.relative_to(ART).as_posix() for p in ART.rglob('*') if p.is_file())==set(files)|{'SHA256SUMS.txt'}
    rows=[x.split('\t') for x in (ART/'FILELIST.txt').read_text('utf-8-sig').splitlines()]
    assert len(rows)==39 and {x[0] for x in rows}==set(files)-{'FILELIST.txt'}
    assert all((ART/r).stat().st_size==int(n) for r,n in rows)
    assert sha(CONTRACT)=='c37eabad0498b481d2b759bf7775810905024ddfdab4bde12ba10ecd48aa1c58'
    assert sha(ART/'source/Engineer_source.blend')=='94d61ade27d78ed409cf2648e46ffe0e7056ce56380b2beba40d701cb389f03e'
    return files
def snapshot():
    paths=[p for p in (LAB/'Content').rglob('*') if p.suffix in ('.uasset','.umap')]
    for rel in ('Plugins/WayfarerRuntime/Source','Plugins/WayfarerRuntime/Binaries','Config'):
        paths += [p for p in (LAB/rel).rglob('*') if p.is_file()]
    return {p.relative_to(LAB).as_posix():sha(p) for p in paths}
def cpu():
    OUT.mkdir(exist_ok=True);files=guard();write(OUT/'receipt.json',dict(files=files,manifestSha256=HASH))
    write(OUT/'protected-before.json',snapshot())
    spec=importlib.util.spec_from_file_location('raw216',ART/'source/fbx_raw.py');raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
    required=read(CONTRACT)['skeleton']['requiredBones'];checks=[];models=[];clips=[]
    def check(n,v,d=None):checks.append(dict(name=n,passed=bool(v),detail=d))
    for path in sorted((ART/'fbx').glob('*.fbx')):
        tree=raw.parse_fbx(path);objects=raw.find(tree,'Objects')[0][2];con=[x[1] for x in raw.find(raw.find(tree,'Connections')[0][2],'C')]
        bones={x[1][0]:x[1][1].split(b'\x00')[0].decode() for x in raw.find(objects,'Model') if x[1][2]==b'LimbNode'}
        mods={x[1][0]:x[1][1].split(b'\x00')[0].decode() for x in raw.find(objects,'Model')}
        parents={bones[c[1]]:mods[c[2]] for c in con if c[0]==b'OO' and c[1] in bones and c[2] in mods}
        check(path.stem+' required bone names',set(bones.values())==set(required),parents)
        check(path.stem+' root under Armature',parents.get('root')=='Armature')
        gs=raw.props70(raw.find(tree,'GlobalSettings')[0]);check(path.stem+' declared unit scale',gs['UnitScaleFactor']==[1.0],gs['UnitScaleFactor'])
        if path.stem.startswith('SK_'):
            lod=int(path.stem[-1]);geo=raw.find(objects,'Geometry');assert len(geo)==1;geo=geo[0]
            v=np.array(raw.find(geo[2],'Vertices')[0][1][0]).reshape(-1,3)*[1,-1,1]
            polygons=[];current=[]
            for i in raw.find(geo[2],'PolygonVertexIndex')[0][1][0]:
                current.append(i if i>=0 else -i-1)
                if i<0:polygons.append(current);current=[]
            t=np.array(polygons);materials=[x[1][1].split(b'\x00')[0].decode() for x in raw.find(objects,'Material')]
            check(path.stem+' triangle budget',t.ndim==2 and t.shape[1]==3 and len(t)<=[24000,12000,4500][lod],len(t))
            area=np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=1)/2
            check(path.stem+' finite nondegenerate',np.isfinite(v).all() and float(area.min())>1e-9,float(area.min()))
            deform=raw.find(objects,'Deformer');weights=np.zeros(len(v));influence=np.zeros(len(v),dtype=int)
            clusters=[d for d in deform if d[1][2]==b'Cluster']
            for d in clusters:
                if not raw.find(d[2],'Indexes'):
                    check(path.stem+' empty unweighted bone cluster',not raw.find(d[2],'Weights'));continue
                idx=raw.find(d[2],'Indexes')[0][1][0];w=raw.find(d[2],'Weights')[0][1][0]
                check(path.stem+' valid cluster '+str(d[1][0]),len(idx)==len(w) and np.isfinite(w).all() and min(w)>=0)
                for i,val in zip(idx,w):weights[i]+=val;influence[i]+=val>0
            check(path.stem+' normalized max4 weights',np.max(abs(weights-1))<1e-6 and influence.min()>0 and influence.max()<=4,dict(sumError=float(np.max(abs(weights-1))),maxInfluences=int(influence.max())))
            check(path.stem+' one material',materials==['MI_Engineer'],materials)
            check(path.stem+' floor height',abs(v[:,2].min())<.1 and abs(v[:,2].max()-174)<.1,[v[:,2].min(),v[:,2].max()])
            check(path.stem+' no mesh animations',not raw.find(objects,'AnimationStack'))
            models.append(dict(name=path.stem,triangles=len(t),vertices=len(v),bounds=[v.min(0).tolist(),v.max(0).tolist()],bones=parents))
        else:
            check(path.stem+' animation only',not raw.find(objects,'Geometry') and len(raw.find(objects,'AnimationStack'))==1)
            curves=raw.find(objects,'AnimationCurve');check(path.stem+' finite animation curves',all(np.isfinite(raw.find(c[2],'KeyValueFloat')[0][1][0]).all() for c in curves))
            clips.append(dict(name=path.stem,bones=parents,curveCount=len(curves)))
    check('six same skeletons',all(x['bones']==models[0]['bones'] for x in models+clips))
    textures=[]
    for p in sorted((ART/'textures').glob('*.png')):
        with Image.open(p) as im:
            im.load();check(p.name+' 2K RGB',im.size==(2048,2048) and im.mode=='RGB');a=np.array(im)
            textures.append(dict(name=p.stem,size=list(im.size),mode=im.mode,minimum=a.min((0,1)).tolist(),maximum=a.max((0,1)).tolist()))
    check('one PBR texture set',len(textures)==3)
    result=dict(task='MAIN216',passed=all(x['passed'] for x in checks),checks=checks,meshes=models,clips=clips,textures=textures,unrealVerified=False,gpuVerified=False,installed=False)
    write(OUT/'cpu-review.json',result);guard();print(json.dumps(dict(passed=result['passed'],checks=len(checks),failed=[x for x in checks if not x['passed']])))
def native():
    guard();assert read(OUT/'cpu-review.json')['passed']
    assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
    host=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/('engineer216-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6]);assert not host.exists();host.mkdir();(host/'Input').mkdir()
    ev=OUT/host.name;ev.mkdir();write(OUT/'native-run.json',dict(host=str(host),evidence=str(ev)))
    status=dict(task='MAIN216',host=str(host),evidence=str(ev),gpu=False,installed=False,pid=None,personalSaveAccessed=False)
    def state(**kw):status.update(kw);write(ev/'status.json',status)
    before=read(OUT/'protected-before.json');assert all(sha(LAB/p)==h for p,h in before.items())
    state(state='preparing')
    try:
        plan=dict(meshes=read(OUT/'cpu-review.json')['meshes'],requiredBones=read(CONTRACT)['skeleton']['requiredBones'],files={})
        for folder in ('fbx','textures'):
            for p in (ART/folder).iterdir():
                assert p.is_file();shutil.copy2(p,host/'Input'/p.name);plan['files'][p.name]=sha(p)
        write(host/'Input/plan.json',plan);write(host/'engineer216-marker.json',dict(task='MAIN216',sourceManifest=HASH))
        project=host/'HostProject.uproject';write(project,dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=True) for n in ('PythonScriptPlugin','EditorScriptingUtilities')]+[dict(Name=n,Enabled=False) for n in ('UdpMessaging','TcpMessaging','TraceUtilities')]))
        (host/'Config').mkdir();(host/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n',encoding='utf-8')
        script=host/'engineer_native.py';shutil.copy2(LAB/'Tools/Engineer216-native.py',script)
        env=os.environ.copy();env.update(WAYFARER_ENGINEER216_FIXED='MAIN216',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        for k in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(k,None)
        args=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(project),'-run=pythonscript','-script='+str(script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
        results=[]
        for phase in ('import','reload'):
            state(state=phase)
            with (ev/(phase+'.stdout.log')).open('wb') as stream:
                p=subprocess.Popen(args+['-abslog='+str(host/(phase+'.log'))],cwd=host,env=env,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False);state(pid=p.pid)
                try:code=p.wait(timeout=360)
                except BaseException:p.kill();p.wait();raise
            state(pid=None)
            for item in (host/(phase+'-result.json'),host/(phase+'.log')):
                if item.exists():shutil.copy2(item,ev/item.name)
            r=read(ev/(phase+'-result.json'));results.append(r);assert code==0 and r['completed'],r.get('error')
            print(phase+' completed; passed='+str(r['passed']),flush=True)
        write(ev/'assets.json',{p.relative_to(host).as_posix():sha(p) for p in (host/'Content').rglob('*.uasset')});state(state='completed',passed=all(r['passed'] for r in results))
    except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
    finally:guard();same=all(sha(LAB/p)==h for p,h in before.items());state(productionUnchanged=same,artSourceUnchanged=True);assert same
if __name__=='__main__':
    assert sys.argv[1:] in (['cpu'],['native'])
    globals()[sys.argv[1]]()
