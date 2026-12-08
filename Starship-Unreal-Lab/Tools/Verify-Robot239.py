"""MAIN239 fixed frozen P1: independent FBX and isolated native import. No install."""
from pathlib import Path
import sys,os,json,importlib,importlib.util,ctypes,datetime,uuid,shutil,subprocess
import numpy as np
LAB=Path(__file__).resolve().parents[1]
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006-ROBOT-engineer-v1/staging-p1'
OUT=LAB/'Automation/Evidence/RobotP1239-20261030'
HASH='af53778d9ef2c1513f12cc7c2ac61725153875eeac0cfe36e63c313486f488f1'
V=importlib.import_module('Verify-EngineerCharacter216');sha,read,write=V.sha,V.read,V.write
def guard():
    assert sha(ART/'SHA256SUMS.txt')==HASH
    files={}
    for line in (ART/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        h,r=line.split(maxsplit=1);r=r.lstrip('*');p=(ART/r).resolve()
        assert p.is_relative_to(ART.resolve()) and r not in files and sha(p)==h.lower(),r
        files[r]=h.lower()
    assert len(files)==47 and {p.relative_to(ART).as_posix() for p in ART.rglob('*') if p.is_file()}==set(files)|{'SHA256SUMS.txt'}
    return files
def cpu():
    guard();assert not (OUT/'cpu-review.json').exists()
    spec=importlib.util.spec_from_file_location('raw239',ART/'source/fbx_raw.py');raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
    rig=read(ART/'reports/rig-signed.json')['joints'];required=[r['bone'] for r in rig]
    checks=[];meshes=[]
    def check(n,v,d=None):checks.append(dict(name=n,passed=bool(v),detail=d))
    for lod in range(3):
        file=ART/f'fbx/SK_RobotA_LOD{lod}.fbx';tree=raw.parse_fbx(file);objects=raw.find(tree,'Objects')[0][2]
        con=[n[1] for n in raw.find(raw.find(tree,'Connections')[0][2],'C')];models={n[1][0]:n for n in raw.find(objects,'Model')}
        name=lambda n:n[1][1].split(b'\0')[0].decode()
        bones={i:name(n) for i,n in models.items() if n[1][2]==b'LimbNode'}
        parents={bones[c[1]]:name(models[c[2]]) for c in con if c[0]==b'OO' and c[1] in bones and c[2] in models}
        check(f'LOD{lod} 21 bone hierarchy',len(bones)==21 and set(bones.values())==set(required) and all(parents.get(r['bone'])==(r['parent'] or 'Armature') for r in rig))
        check(f'LOD{lod} centimeters',raw.props70(raw.find(tree,'GlobalSettings')[0])['UnitScaleFactor']==[1.0])
        geo=raw.find(objects,'Geometry');assert len(geo)==1;geo=geo[0]
        xyz=np.array(raw.find(geo[2],'Vertices')[0][1][0]).reshape(-1,3)*[1,-1,1]
        ix=np.array(raw.find(geo[2],'PolygonVertexIndex')[0][1][0]);tri=np.where(ix<0,-ix-1,ix).reshape(-1,3)
        weights=np.zeros(len(xyz));count=np.zeros(len(xyz),int);assigned=['']*len(xyz)
        for c in raw.find(objects,'Deformer'):
            if c[1][2]!=b'Cluster':continue
            bn=[bones[x[1]] for x in con if x[0]==b'OO' and x[2]==c[1][0] and x[1] in bones][0]
            indices=raw.find(c[2],'Indexes')
            if not indices:continue
            for i,w in zip(indices[0][1][0],raw.find(c[2],'Weights')[0][1][0]):
                weights[i]+=w;count[i]+=w>0
                if w>0:assigned[i]=bn
        check(f'LOD{lod} rigid one-bone weights',max(abs(weights-1))<1e-7 and min(count)==max(count)==1)
        check(f'LOD{lod} finite triangles',len(tri)==[18568,10084,4152][lod] and np.isfinite(xyz).all() and np.linalg.norm(np.cross(xyz[tri[:,1]]-xyz[tri[:,0]],xyz[tri[:,2]]-xyz[tri[:,0]]),axis=1).min()>1e-8)
        materials=[name(n) for n in raw.find(objects,'Material')]
        check(f'LOD{lod} named slots',set(materials)=={'M_RobotA_Shell','M_RobotA_Dark'})
        meshes.append(dict(name=file.stem,materials=materials,vertices=[dict(p=p.tolist(),bone=b) for p,b in zip(xyz,assigned)],bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()],triangles=len(tri)))
    plan=dict(task='MAIN239',meshes=meshes,rig=rig,requiredBones=required,greyReference=read(LAB/'Automation/Evidence/RobotFold236-20261030/native-run.json'))
    grey=read(Path(plan['greyReference']['evidence'])/'reload-result.json');plan['greyReference']=grey['referenceWorld']
    write(OUT/'plan.json',plan);write(OUT/'cpu-review.json',dict(passed=all(r['passed'] for r in checks),checks=checks));write(OUT/'protected-before.json',V.snapshot())
    guard();print(json.dumps(checks,ensure_ascii=False));assert all(r['passed'] for r in checks)
def native():
    guard();assert read(OUT/'cpu-review.json')['passed'];assert not (OUT/'native-run.json').exists()
    assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp;host.mkdir();(host/'Input').mkdir();(host/'Config').mkdir()
    ev=OUT/stamp;ev.mkdir();write(OUT/'native-run.json',dict(host=str(host),evidence=str(ev)))
    plan=read(OUT/'plan.json');plan['files']={}
    files=[ART/f'fbx/SK_RobotA_LOD{i}.fbx' for i in range(3)]+[ART/f'textures/T_RobotA_{k}.png' for k in ('BaseColor','Normal','ORM')]
    for p in files:shutil.copy2(p,host/'Input'/p.name);plan['files'][p.name]=sha(p)
    write(host/'Input/plan.json',plan);write(host/'robot239-marker.json',dict(task='MAIN239',sourceManifest=HASH))
    project=host/'HostProject.uproject';write(project,dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=True) for n in ('PythonScriptPlugin','EditorScriptingUtilities')]+[dict(Name=n,Enabled=False) for n in ('UdpMessaging','TcpMessaging','TraceUtilities')]))
    (host/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n',encoding='utf-8')
    script=host/'robot239_native.py';shutil.copy2(LAB/'Tools/Robot239-native.py',script)
    status=dict(task='MAIN239',host=str(host),evidence=str(ev),gpu=False,installed=False,pid=None,personalSaveAccessed=False)
    def state(**kw):status.update(kw);write(ev/'status.json',status)
    before=read(OUT/'protected-before.json');assert V.snapshot()==before
    env=os.environ.copy();env.update(WAYFARER_ROBOT239_FIXED='MAIN239',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    args=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(project),'-run=pythonscript','-script='+str(script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
    results=[]
    try:
        for phase in ('import','reload'):
            state(state=phase)
            with (ev/(phase+'.stdout.log')).open('wb') as out:
                p=subprocess.Popen(args+['-abslog='+str(host/(phase+'.log'))],cwd=host,env=env,stdout=out,stderr=subprocess.STDOUT,shell=False,creationflags=subprocess.CREATE_NO_WINDOW);state(pid=p.pid)
                try:exitcode=p.wait(600)
                except BaseException:p.kill();p.wait();raise
            state(pid=None)
            for f in (host/(phase+'-result.json'),host/(phase+'.log')):
                if f.exists():shutil.copy2(f,ev/f.name)
            r=read(ev/(phase+'-result.json'));results.append(r);print(phase+' completed='+str(r['completed'])+' passed='+str(r['passed']),flush=True)
            assert exitcode==0 and r['completed'],r.get('error')
            if not r['passed']:break
        write(ev/'assets.json',{p.relative_to(host).as_posix():sha(p) for p in (host/'Content').rglob('*.uasset')})
        state(state='completed',passed=len(results)==2 and all(r['passed'] for r in results))
    except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
    finally:guard();same=V.snapshot()==before;state(productionUnchanged=same,artSourceUnchanged=True);assert same
def reload_saved():
    guard();assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
    run=read(OUT/'native-run.json');host=Path(run['host']);ev=Path(run['evidence']);old=read(ev/'status.json')
    assert old['state']=='failed' and old['pid'] is None and old['productionUnchanged']
    assert read(ev/'import-result.json')['error']=="SkeletalMesh: Failed to find property 'lod_info' for attribute 'lod_info' on 'SkeletalMesh'"
    shutil.copy2(ev/'status.json',ev/'status-before-reload.json');shutil.copy2(host/'robot239_native.py',ev/'script-before-reload.py')
    shutil.copy2(LAB/'Tools/Robot239-native.py',host/'robot239_native.py')
    before=read(OUT/'protected-before.json');assert V.snapshot()==before
    env=os.environ.copy();env.update(WAYFARER_ROBOT239_FIXED='MAIN239',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    args=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(host/'HostProject.uproject'),'-run=pythonscript','-script='+str(host/'robot239_native.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-abslog='+str(host/'reload.log')]
    old.update(state='reload',passed=False)
    with (ev/'reload.stdout.log').open('wb') as out:
        p=subprocess.Popen(args,cwd=host,env=env,stdout=out,stderr=subprocess.STDOUT,shell=False,creationflags=subprocess.CREATE_NO_WINDOW);old['pid']=p.pid;write(ev/'status.json',old)
        try:code=p.wait(360)
        except BaseException:p.kill();p.wait();raise
    for file in ('reload-result.json','reload.log'):shutil.copy2(host/file,ev/file)
    r=read(ev/'reload-result.json');guard();same=V.snapshot()==before
    write(ev/'assets.json',{p.relative_to(host).as_posix():sha(p) for p in (host/'Content').rglob('*.uasset')})
    old.update(state='completed',pid=None,passed=code==0 and r['passed'],productionUnchanged=same,artSourceUnchanged=True);write(ev/'status.json',old)
    print(json.dumps(old));assert old['passed'] and same
if __name__=='__main__':
    assert sys.argv[1:] in (['cpu'],['native'],['reload_saved']);globals()[sys.argv[1]]()
