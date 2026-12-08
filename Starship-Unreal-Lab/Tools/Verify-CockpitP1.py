"""Fixed MAIN203 P1 receipt/CPU/native acceptance. Never install or access player saves."""
from pathlib import Path
import sys,os,json,csv,hashlib,collections,importlib.util,datetime,uuid,shutil,subprocess,ctypes
import numpy as np
from PIL import Image
LAB=Path(__file__).resolve().parents[1]
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1/staging-p1'
OUT=LAB/'Automation/Evidence/CockpitP1-20261027'
TASK='MAIN203-P1'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def source_guard():
    receipt=read(OUT/'receipt.json')
    assert sha(ART/'SHA256SUMS.txt')==receipt['manifestSha256']
    assert all(sha(ART/p)==h for p,h in receipt['files'].items())
    assert sha(LAB/'Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-equipment.json')==receipt['contractSha256']
    return receipt
def cpu():
    source_guard()
    # Reader was inspected: only struct/zlib decoding, no subprocess or writes.
    spec=importlib.util.spec_from_file_location('p1_raw_reader',ART/'source/fbx_raw.py');raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
    contract=read(LAB/'Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-equipment.json')
    ref={p['id']:p for p in contract['referenceParts']}
    rows=list(csv.DictReader((ART/'data/p1-mapping.csv').open(encoding='utf-8-sig')))
    checks=[];models=[];totals=collections.Counter();geometry={}
    def check(n,v,detail=None):checks.append(dict(name=n,passed=bool(v),detail=detail))
    check('exact 9 parts and 3 LODs',len(rows)==27 and {(r['partId'],int(r['lod'])) for r in rows}=={(p,i) for p in contract['groups']['P1_centre_display_shell'] for i in range(3)})
    for row in rows:
        path=ART/row['fbx'];name=path.stem;m=raw.model_mesh(path,name);v=np.array(m['vertices']);t=np.array(m['polygons']);pid=row['partId'];lod=int(row['lod']);part=ref[pid]
        check(name+' triangle list',t.ndim==2 and t.shape[1]==3)
        check(name+' declared triangles',len(t)==int(row['triangles']))
        check(name+' finite geometry',np.isfinite(v).all())
        local=v*[100,-100,100];world=local+part['origin'];tris=world[t]
        area=np.linalg.norm(np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]),axis=1)/2
        outside=max(0,float((np.array(part['boundsMin'])-world.min(0)).max()),float((world.max(0)-part['boundsMax']).max()))
        check(name+' original envelope',outside<.001,outside)
        check(name+' no micro area',float(area.min())>=.0001,float(area.min()*100))
        edges=collections.Counter();directed=collections.Counter()
        # Weld equal exported positions only; don't smooth away short edges.
        keys={};w=np.array([keys.setdefault(tuple(x),len(keys)) for x in v]);wt=w[t]
        for a,b,c in wt:
            for x,y in ((a,b),(b,c),(c,a)):edges[tuple(sorted((int(x),int(y))))]+=1;directed[(int(x),int(y))]+=1
        bad=sum(n!=2 for n in edges.values());winding=sum(n>1 for n in directed.values())
        check(name+' closed oriented shell',bad==0 and winding==0,dict(badEdges=bad,winding=winding))
        normals=np.array(next(iter(m['normals'].values()))).reshape(-1,3,3)
        check(name+' finite unit normals',np.isfinite(normals).all() and np.max(np.abs(np.linalg.norm(normals,axis=2)-1))<1e-4)
        u=np.array(m['uvs']['UVMap']).reshape(-1,3,2);ue1=u[:,1]-u[:,0];ue2=u[:,2]-u[:,0]
        uvarea=np.abs(ue1[:,0]*ue2[:,1]-ue1[:,1]*ue2[:,0])/2
        uvzero=uvarea<1e-12;share=float(area[uvzero].sum()/area.sum())
        check(name+' UV channels and P1 half',len(m['uvs'])==2 and np.isfinite(u).all() and u.min()>=0 and u[:,:,0].max()<=.5 and u[:,:,1].max()<=1)
        check(name+' LOD0 nonzero UV',lod>0 or not uvzero.any())
        check(name+' one slot and original transform',m['materials']==['MI_K01_EquipA'] and np.allclose(m['lcl'].get('Lcl Translation',[0,0,0]),[0,0,0]) and np.allclose(m['lcl'].get('Lcl Rotation',[0,0,0]),[0,0,180]) and np.allclose(m['lcl'].get('Lcl Scaling',[1,1,1]),[1,1,1]))
        totals[lod]+=len(t);geometry[(pid,lod)]=tris
        models.append(dict(name=name,part=pid,lod=lod,triangles=len(t),bounds=[local.min(0).tolist(),local.max(0).tolist()],outsideCm=outside,zeroUvTriangles=int(uvzero.sum()),zeroUvAreaShare=share))
    tex=[]
    for p in sorted((ART/'textures').glob('*.png')):
        with Image.open(p) as im:im.load();tex.append(dict(name=p.name,mode=im.mode,size=list(im.size)));check(p.name+' 2K RGB',im.size==(2048,2048) and im.mode in ('RGB','RGBA'))
    check('three PBR textures',len(tex)==3)
    # Independent inclusive segment/triangle test. Shared edges count as hits.
    plane=contract['displayTextPlanes'][0];eye=np.array(contract['camera']['seatedEyeCm']);centre=np.array(plane['position']);up=np.array(plane['up']);right=np.cross(up,plane['normal']);right/=np.linalg.norm(right)
    targets=[centre+right*x*plane['width']+up*y*plane['height'] for x in np.linspace(-.5,.5,21) for y in np.linspace(-.5,.5,11)]
    ray_report=dict(contractPlane=plane,method='inclusive two-sided segment/triangle test, edges accepted within 1e-9; endpoint excluded by 1e-6; 21x11 text samples at original seat',lods=[])
    for lod in range(3):
        tr=np.concatenate([tr for (pid,i),tr in geometry.items() if i==lod]);a=tr[:,0];e1=tr[:,1]-a;e2=tr[:,2]-a;blocked=0
        for target in targets:
            d=target-eye;p=np.cross(d,e2);det=np.sum(e1*p,axis=1);mask=np.abs(det)>1e-12;inv=np.divide(1,det,out=np.zeros_like(det),where=mask);s=eye-a;q=np.cross(s,e1)
            u=np.sum(s*p,axis=1)*inv;v=np.sum(d*q,axis=1)*inv;t=np.sum(e2*q,axis=1)*inv
            blocked+=bool(np.any(mask & (u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>1e-6)&(t<1-1e-6)))
        ray_report['lods'].append(dict(lod=lod,rays=len(targets),blocked=blocked));check('LOD'+str(lod)+' seated text unobstructed',blocked==0)
    def distances(points,tr):
        a,b,c=tr[:,0],tr[:,1],tr[:,2];ab=b-a;ac=c-a;n=np.cross(ab,ac);n2=np.sum(n*n,axis=1);d00=np.sum(ab*ab,axis=1);d01=np.sum(ab*ac,axis=1);d11=np.sum(ac*ac,axis=1);den=d00*d11-d01*d01;result=[]
        for point in points:
            ap=point-a;sd=np.sum(ap*n,axis=1);proj=point-sd[:,None]/n2[:,None]*n;pp=proj-a;d20=np.sum(pp*ab,axis=1);d21=np.sum(pp*ac,axis=1);u=(d11*d20-d01*d21)/den;v=(d00*d21-d01*d20)/den
            candidate=np.where((u>=0)&(v>=0)&(u+v<=1),sd*sd/n2,np.inf)
            for st,en in ((a,b),(b,c),(c,a)):
                e=en-st;s=np.clip(np.sum((point-st)*e,axis=1)/np.sum(e*e,axis=1),0,1);candidate=np.minimum(candidate,np.sum((point-st-s[:,None]*e)**2,axis=1))
            result.append(float(np.sqrt(candidate.min())))
        return result
    def samples(tr):return np.concatenate([tr.reshape(-1,3),tr.mean(1),(tr[:,0]+tr[:,1])/2,(tr[:,1]+tr[:,2])/2,(tr[:,2]+tr[:,0])/2])
    hood0=geometry[('part_00087',0)];hood2=geometry[('part_00087',2)]
    hood=dict(sampledSymmetricDeviationCm=max(distances(samples(hood0),hood2)+distances(samples(hood2),hood0)),method='vertices, triangle centres and edge midpoints in both directions; exact point-to-triangle nearest distance, sampled not a global Hausdorff bound')
    check('hood LOD2 no 2.05cm lost endplate',hood['sampledSymmetricDeviationCm']<.5,hood)
    report=dict(task='MAIN203-P1',checks=checks,passed=all(x['passed'] for x in checks),meshes=models,triangles=dict(totals),textures=tex,display=ray_report,hood=hood,engineVerified=False,gpuVerified=False,installed=False)
    write(OUT/'cpu-review.json',report);source_guard();print(json.dumps(dict(passed=report['passed'],checks=len(checks),triangles=dict(totals),zeroUv=[{k:x[k] for k in ('name','zeroUvTriangles','zeroUvAreaShare')} for x in models if x['zeroUvTriangles']],failed=[x for x in checks if not x['passed']]),ensure_ascii=False))
def native():
    source_guard();report=read(OUT/'cpu-review.json');assert report['passed']
    assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/stamp;assert str(host).isascii() and not host.exists();host.mkdir(parents=True);(host/'Input').mkdir()
    evidence=OUT/stamp;evidence.mkdir();write(OUT/'native-run.json',dict(host=str(host),evidence=str(evidence)))
    protected=read(OUT/'protected-before.json' if (OUT/'protected-before.json').exists() else LAB/'Automation/Evidence/TradeRelease-20261027/protected-before.json');assert all(sha(LAB/p)==h for p,h in protected.items())
    status=dict(task=TASK,host=str(host),evidence=str(evidence),gpu=False,noWindow=True,personalSaveAccessed=False,installed=False)
    def state(**kw):status.update(kw);write(evidence/'status.json',status)
    state(state='preparing')
    try:
        plan=dict(meshes=[],textures=[])
        for row in report['meshes']:
            name=row['name'];p=(ART/row.get('sourceRelative','fbx/'+name+'.fbx')).resolve();assert p.is_relative_to(ART.resolve());shutil.copy2(p,host/'Input'/p.name)
            plan['meshes'].append(dict(name=name,file=p.name,sha256=sha(p),triangles=row['triangles'],bounds=row['bounds'],variant=row.get('variant','A')))
        textures=[ART/p for p in report['textureSources']] if 'textureSources' in report else sorted((ART/'textures').glob('*.png'))
        for p in textures:
            assert p.resolve().is_relative_to(ART.resolve())
            shutil.copy2(p,host/'Input'/p.name);plan['textures'].append(dict(name=p.stem,file=p.name,sha256=sha(p),kind=p.stem.split('_')[-1]))
        write(host/'Input/plan.json',plan);write(evidence/'plan.json',plan);write(host/'cockpit-p1-marker.json',dict(task=TASK))
        project=host/'HostProject.uproject';write(project,dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=True) for n in ('PythonScriptPlugin','EditorScriptingUtilities','ProceduralMeshComponent')]+[dict(Name=n,Enabled=False) for n in ('UdpMessaging','TcpMessaging','TraceUtilities')]))
        (host/'Config').mkdir();(host/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n',encoding='utf-8')
        script=host/'cockpit_native.py';shutil.copy2(LAB/'Tools/CockpitP1-native.py',script)
        env=os.environ.copy();env.update(WAYFARER_COCKPIT_P1_FIXED=TASK,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        for k in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(k,None)
        args=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(project),'-run=pythonscript','-script='+str(script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
        results=[]
        for phase in ('import','reload'):
            state(state=phase)
            with (evidence/(phase+'.stdout.log')).open('wb') as stream:
                proc=subprocess.Popen(args+['-abslog='+str(host/(phase+'.log'))],cwd=host,env=env,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False);state(pid=proc.pid)
                try:code=proc.wait(timeout=360)
                except BaseException:proc.kill();proc.wait();raise
            state(pid=None)
            for p in [host/(phase+'-result.json'),host/(phase+'.log'),*host.glob(phase+'-*-render.json')]:
                if p.is_file():shutil.copy2(p,evidence/p.name)
            r=read(evidence/(phase+'-result.json'));assert code==0 and r['completed'];results.append(r);print(phase+' completed accepted='+str(r['passed']),flush=True)
        write(evidence/'assets.json',{p.relative_to(host).as_posix():sha(p) for p in (host/'Content').rglob('*.uasset')})
        state(state='completed',passed=all(x['passed'] for x in results))
        print(str(evidence),flush=True)
    except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
    finally:
        source_guard();same=all(sha(LAB/p)==h for p,h in protected.items());state(productionUnchanged=same,artSourceUnchanged=True);assert same
def buffers():
    source_guard();pointer=read(OUT/'native-run.json');ev=Path(pointer['evidence']);assert ev.parent==OUT
    assert read(ev/'status.json')['passed'];checks=[]
    # UE FPackedNormal rounds each component to signed int8 (127 scale).
    # A unit source vector can therefore lose sqrt(3)/(2*127) in norm.
    # The initial .002 norm tolerance was a validator error, not an art failure.
    quant=np.sqrt(3)/(2*127)+1e-6
    for phase in ('import','reload'):
        for p in sorted(ev.glob(phase+'-*-render.json')):
            d=read(p);v=np.array(d['verticesCm']);t=np.array(d['triangles']).reshape(-1,3);n=np.array(d['normals']);ta=np.array(d['tangents']);keys={};idx=np.array([keys.setdefault(tuple(np.round(x,5)),len(keys)) for x in v])
            edges=collections.Counter(tuple(sorted((int(a),int(b)))) for face in idx[t] for a,b in zip(face,np.roll(face,-1)))
            bad=sum(x!=2 for x in edges.values());ne=float(np.max(abs(np.linalg.norm(n,axis=1)-1)));te=float(np.max(abs(np.linalg.norm(ta,axis=1)-1)));orth=float(abs((n*ta).sum(1)).max())
            checks.append(dict(name=p.name,passed=bool(bad==0 and np.isfinite(n).all() and np.isfinite(ta).all() and ne<=quant and te<=quant and orth<=2*quant+quant*quant),badEdges=bad,normalLengthError=ne,tangentLengthError=te,normalTangentMaxDot=orth))
    previous=OUT/'native-buffer-review.json'
    if previous.exists() and not (OUT/'native-buffer-review-initial-tolerance-error.json').exists():shutil.copy2(previous,OUT/'native-buffer-review-initial-tolerance-error.json')
    report=dict(passed=len(checks)==2*len(read(OUT/'cpu-review.json')['meshes']) and all(x['passed'] for x in checks),checks=checks,engineVerified=True,gpuVerified=False,installed=False,unitTolerance=float(quant),method='Actual imported render buffers in two processes; topology after 0.00001cm position weld; FPackedNormal signed int8 quantization bound, not source-unit tolerance',initialTestError='The .002 native normal length tolerance incorrectly treated packed GPU normals as unquantized. Source FBX unit checks remain unchanged.')
    write(previous,report);print(json.dumps(dict(passed=report['passed'],meshes=len(checks),maxNormalLengthError=max(x['normalLengthError'] for x in checks),unitTolerance=quant)))
if __name__=='__main__':
    if sys.argv[1:]==['cpu']:cpu()
    elif sys.argv[1:]==['native']:native()
    elif sys.argv[1:]==['buffers']:buffers()
    else:raise ValueError('Only fixed cpu, native or buffer acceptance')
