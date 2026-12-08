"""Fixed MAIN221 CPU/NullRHI acceptance; never installs or reads player saves."""
from pathlib import Path
import sys,os,json,hashlib,importlib.util,collections,datetime,uuid,shutil,subprocess,ctypes
import numpy as np
LAB=Path(__file__).resolve().parents[1]
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-007-interceptor-grey-v1/staging-p1'
OUT=LAB/'Automation/Evidence/Interceptor221-20261029'
MANIFEST='4758cb4b97a6cadf806bc49893f44f1acfe4b9f313b5f35a2ceb512ab7ea5eb1'
TASK='MAIN221'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def receipt():
    assert sha(ART/'SHA256SUMS.txt')==MANIFEST
    files={}
    for line in (ART/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        h,p=line.split(maxsplit=1);p=p.lstrip('*');target=(ART/p).resolve();assert target.is_relative_to(ART.resolve())
        assert len(h)==64 and sha(target)==h,(p,'hash mismatch');assert p not in files;files[p]=h
    assert len(files)==41
    assert {p.relative_to(ART).as_posix() for p in ART.rglob('*') if p.is_file()}==set(files)|{'SHA256SUMS.txt'}
    rows=[l.rsplit('\t',1) for l in (ART/'FILELIST.txt').read_text('utf-8-sig').splitlines()]
    assert len(rows)==40 and {p for p,n in rows}==set(files)-{'FILELIST.txt'}
    assert all((ART/p).stat().st_size==int(n) for p,n in rows)
    return dict(manifestSha256=MANIFEST,files=files,contractSha256=sha(LAB/'Docs/ArtContracts/ART-GP-007-interceptor-grey-v1.json'))
def guard():
    assert receipt()==read(OUT/'receipt.json')
    p=read(OUT/'protected-before.json');assert all(sha(LAB/k)==v for k,v in p.items())
def geom():
    # Inspected pure binary decoder only: struct/zlib/numpy, no subprocess or writes.
    sp=importlib.util.spec_from_file_location('gp007_read',ART/'source/g007_fbx.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
    asm=read(ART/'assembly.json');meshes={}
    for key,s in asm['components'].items():
        m=r.component(ART/s['fbx']);m['local']=m['vertices']*[1,-1,1];m['world']=m['local']+s['localTransform']['translationCm'];meshes[key]=m
    return asm,meshes
def ray(o,d,tr,maxdist=1e8):
    a=tr[:,0];e1=tr[:,1]-a;e2=tr[:,2]-a;p=np.cross(d,e2);det=np.sum(e1*p,axis=1);ok=np.abs(det)>1e-10
    inv=np.divide(1,det,out=np.zeros_like(det),where=ok);s=o-a;q=np.cross(s,e1);u=np.sum(s*p,axis=1)*inv;v=np.sum(d*q,axis=1)*inv;t=np.sum(e2*q,axis=1)*inv
    hit=ok&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>1e-5)&(t<maxdist-1e-5)
    return np.flatnonzero(hit),t[hit]
def cpu():
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/'receipt.json').exists():guard()
    else:
        write(OUT/'receipt.json',receipt());write(OUT/'protected-before.json',{p.relative_to(LAB).as_posix():sha(p) for folder in ('Content','Config','Source','Binaries') for p in (LAB/folder).rglob('*') if p.is_file()})
    asm,meshes=geom();checks=[];rows=[];boxes=read(ART/'collision-proposal.json')['boxes'];totalpoints=uncovered=0
    def ck(n,b,d=None):checks.append(dict(name=n,passed=bool(b),detail=d))
    for box in boxes:
        A=np.array([box['axes'][k] for k in ('x','y','z')]).T
        ck(box['id']+' orthonormal right-handed frame',np.max(np.abs(A.T@A-np.eye(3)))<1e-6 and abs(np.linalg.det(A)-1)<1e-6)
        ck(box['id']+' positive finite extent',np.isfinite(box['halfExtentCm']).all() and min(box['halfExtentCm'])>0)
    for key,m in meshes.items():
        s=asm['components'][key];v=m['vertices'];t=m['triangles'];tr=v[t];edges=collections.Counter();dr=collections.Counter()
        for a,b,c in t:
            for x,y in ((a,b),(b,c),(c,a)):edges[tuple(sorted((int(x),int(y))))]+=1;dr[(int(x),int(y))]+=1
        ck(key+' closed directed manifold',all(n==2 for n in edges.values()) and all(n==1 for n in dr.values()))
        area=np.linalg.norm(np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]),axis=1)/2
        ck(key+' no degeneracy',area.min()>1e-5,float(area.min()))
        ck(key+' units and geometry',m['global']['UnitScaleFactor']==[1.0] and np.isfinite(v).all() and len(t)==s['triangles'])
        ck(key+' FBX transform',np.allclose(m['lcl'].get('Lcl Translation',[0,0,0]),0) and np.allclose(m['lcl'].get('Lcl Rotation',[0,0,0]),[0,0,180]) and np.allclose(m['lcl'].get('Lcl Scaling',[1,1,1]),1))
        ck(key+' material slots and used faces',set(m['triMaterial'])==set(s['materials']) and set(m['materials'])<=set(asm['materials']) and len(m['materials'])<=3)
        err=float(np.max(np.abs(np.array([m['world'].min(0),m['world'].max(0)])-np.array([s['aabbCm']['min'],s['aabbCm']['max']]))));ck(key+' assembly bounds',err<.001,err)
        # Uniform barycentric lattice, vertices and all edges included, unlike a random-only surface check.
        tr=m['world'][t];w=np.array([(i/20,j/20,1-(i+j)/20) for i in range(21) for j in range(21-i)])
        pts=np.einsum('ki,tij->tkj',w,tr).reshape(-1,3);inside=np.zeros(len(pts),bool)
        for b in boxes:
            if key not in b['covers']:continue
            A=np.array([b['axes'][x] for x in ('x','y','z')]).T
            inside|=np.all(np.abs((pts-b['centreCm'])@A)<=np.array(b['halfExtentCm'])+.001,axis=1)
        miss=int((~inside).sum());totalpoints+=len(pts);uncovered+=miss;ck(key+' proposed box surface coverage',miss==0,dict(samples=len(pts),miss=miss))
        rows.append(dict(id=key,name=s['mesh'],file=Path(s['fbx']).name,sha256=sha(ART/s['fbx']),triangles=len(t),bounds=[m['local'].min(0).tolist(),m['local'].max(0).tolist()],materials=m['materials'],translationCm=s['localTransform']['translationCm']))
    allv=np.concatenate([m['world'] for m in meshes.values()]);bounds=[allv.min(0).tolist(),allv.max(0).tolist()]
    ck('12 closed parts inside prototype limit',len(rows)==12 and np.all(allv.min(0)>=np.array([-600,-333,-136])-.001) and np.all(allv.max(0)<=np.array([600,333,136])+.001))
    ck('closed origin centred',np.max(np.abs(allv.max(0)+allv.min(0)))<.001)
    write(OUT/'cpu-review.json',dict(task=TASK,passed=all(c['passed'] for c in checks),checks=checks,meshes=rows,boundsCm=bounds,sizeCm=(allv.max(0)-allv.min(0)).tolist(),triangles=sum(r['triangles'] for r in rows),collisionSamples=totalpoints,uncovered=uncovered))
    guard();print(json.dumps(dict(checks=len(checks),failed=[c for c in checks if not c['passed']],bounds=bounds)))
def native():
    guard();cpu=read(OUT/'cpu-review.json');assert cpu['passed']
    assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];host=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp
    assert str(host).isascii() and not host.exists();(host/'Input').mkdir(parents=True);(host/'Config').mkdir();evidence=OUT/stamp;evidence.mkdir()
    write(OUT/'native-run.json',dict(host=str(host),evidence=str(evidence)))
    plan=dict(meshes=cpu['meshes'],assembly=read(ART/'assembly.json'),markers=read(ART/'markers.json'),collision=read(ART/'collision-proposal.json'))
    write(host/'Input/plan.json',plan);write(host/'interceptor221-marker.json',dict(task=TASK,manifest=MANIFEST))
    for row in cpu['meshes']:shutil.copy2(ART/'fbx'/row['file'],host/'Input'/row['file'])
    write(host/'HostProject.uproject',dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=e) for n,e in [('PythonScriptPlugin',True),('EditorScriptingUtilities',True),('ProceduralMeshComponent',True),('UdpMessaging',False),('TcpMessaging',False),('TraceUtilities',False)]]))
    (host/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n',encoding='utf-8')
    script=host/'Interceptor221-native.py';shutil.copy2(LAB/'Tools/Interceptor221-native.py',script)
    env=os.environ.copy();env.update(WAYFARER_INTERCEPTOR221_FIXED=TASK,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    cmd=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(host/'HostProject.uproject'),'-run=pythonscript','-script='+str(script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
    status=dict(task=TASK,host=str(host),evidence=str(evidence),gpu=False,installed=False,personalSaveAccessed=False,state='running')
    write(evidence/'status.json',status)
    try:
        for phase in ('import','reload'):
            log=evidence/(phase+'.log')
            with log.open('wb') as f:
                proc=subprocess.Popen(cmd,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
                status.update(pid=proc.pid,phase=phase);write(evidence/'status.json',status)
                try:rc=proc.wait(timeout=360)
                except subprocess.TimeoutExpired:proc.kill();proc.wait();raise
            rp=host/(phase+'-result.json')
            if rp.exists():shutil.copy2(rp,evidence/rp.name)
            assert rc==0 and rp.exists(),(phase,rc,str(log))
            result=read(rp);assert result['completed'],result.get('error')
        for p in host.glob('*-render.json'):shutil.copy2(p,evidence/p.name)
        status.update(state='completed',passed=all(read(host/(ph+'-result.json'))['passed'] for ph in ('import','reload')))
    except BaseException as ex:status.update(state='failed',error=str(ex));raise
    finally:
        guard();status.update(productionUnchanged=True,sourceUnchanged=True);write(evidence/'status.json',status)
    print(json.dumps(status))
def probes():
    guard();r=read(OUT/'native-run.json');host=Path(r['host']);evidence=Path(r['evidence']);assert read(evidence/'status.json')['state']=='completed' and read(host/'reload-result.json')['passed']
    assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
    before={p.relative_to(host).as_posix():sha(p) for p in (host/'Content').rglob('*') if p.is_file()}
    if (evidence/'probes-result.json').exists():
        history=evidence/('probes-history-'+datetime.datetime.now().strftime('%H%M%S'));history.mkdir()
        for p in (evidence/'probes-result.json',evidence/'probes.log',host/'Interceptor221-probes.py'):
            if p.exists():shutil.copy2(p,history/p.name)
    script=host/'Interceptor221-probes.py';shutil.copy2(LAB/'Tools/Interceptor221-probes.py',script)
    env=os.environ.copy();env.update(WAYFARER_INTERCEPTOR221_FIXED=TASK,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    cmd=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(host/'HostProject.uproject'),'-run=pythonscript','-script='+str(script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
    with (evidence/'probes.log').open('wb') as f:
        proc=subprocess.Popen(cmd,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        try:rc=proc.wait(timeout=180)
        except subprocess.TimeoutExpired:proc.kill();proc.wait();raise
    guard();assert before=={p.relative_to(host).as_posix():sha(p) for p in (host/'Content').rglob('*') if p.is_file()},'probe saved assets'
    rp=host/'probes-result.json';assert rp.exists(),rc;shutil.copy2(rp,evidence/rp.name);v=read(rp);v.update(assetsUnchanged=True,productionUnchanged=True,exitCode=rc);write(evidence/rp.name,v)
    print(json.dumps(dict(completed=v['completed'],passed=v['passed'],error=v.get('error'),failed=[x for x in v['checks'] if not x['passed']]),ensure_ascii=False))
if __name__=='__main__':
    assert sys.argv[1:] in (['cpu'],['native'],['probes'])
    {'cpu':cpu,'native':native,'probes':probes}[sys.argv[1]]()
