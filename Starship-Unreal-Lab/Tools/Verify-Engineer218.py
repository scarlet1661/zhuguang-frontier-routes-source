"""Fixed E216-01 r3 acceptance; frozen input, isolated native import, no install."""
from pathlib import Path
import sys,os,importlib,importlib.util,json,ctypes,datetime,uuid,shutil,subprocess
import numpy as np
V=importlib.import_module('Verify-EngineerCharacter216')
OLD=V.ART;OLDOUT=V.OUT;oldguard=V.guard
L=V.LAB;O=L/'Automation/Evidence/EngineerCharacterR3-20261028'
A=OLD.parent/'staging-p1-r3'
HASH='8623baf2cf7caa3acdebdff06da8b842069bb7452468524ada6901b07a3c5364'
sha=V.sha;read=V.read;write=V.write
def guard():
    assert sha(A/'SHA256SUMS.txt')==HASH
    files={}
    for line in (A/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        h,r=line.split(maxsplit=1);r=r.lstrip('*');p=(A/r).resolve()
        assert p.is_relative_to(A.resolve()) and r not in files and sha(p)==h.lower(),r
        files[r]=h.lower()
    assert len(files)==53
    assert {p.relative_to(A).as_posix() for p in A.rglob('*') if p.is_file()}==set(files)|{'SHA256SUMS.txt'}
    rows=[s.split('\t') for s in (A/'FILELIST.txt').read_text('utf-8-sig').splitlines()]
    assert len(rows)==52 and {r for r,n in rows}==set(files)-{'FILELIST.txt'}
    assert all((A/r).stat().st_size==int(n) for r,n in rows)
    assert sha(A/'source/Engineer_source.blend')=='8af2deedb2b4ccced2bb8f7571cb7dd32caedb4eeab02850b723ed10b7b123c3'
    assert sha(V.CONTRACT)=='c37eabad0498b481d2b759bf7775810905024ddfdab4bde12ba10ecd48aa1c58'
    for folder,h,n in [(OLD,'98739bfbe7c6e3485c3604f408bf32494345d956b2b52adcd98ba91b8694ea4f',40),(OLD.parent/'staging-p1','eb8a2b5cbba1c45e95a446f42b39a0e08b53e19813e9368af117ea585f7302a5',35)]:
        assert sha(folder/'SHA256SUMS.txt')==h
        lines=(folder/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines();assert len(lines)==n
        for row in lines:
            digest,rel=row.split(maxsplit=1);assert sha(folder/rel.lstrip('*'))==digest.lower()
    return files
V.ART=A;V.OUT=O;V.HASH=HASH;V.guard=guard
def raw_module():
    assert sha(A/'source/fbx_raw.py')==sha(OLD/'source/fbx_raw.py')
    spec=importlib.util.spec_from_file_location('raw218',OLD/'source/fbx_raw.py');raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw);return raw
def loadmesh(path):
    raw=raw_module();t=raw.parse_fbx(path);o=raw.find(t,'Objects')[0][2]
    con=[x[1] for x in raw.find(raw.find(t,'Connections')[0][2],'C')]
    mods={x[1][0]:x[1][1].split(b'\0')[0].decode() for x in raw.find(o,'Model')}
    geo=raw.find(o,'Geometry')[0];xyz=np.array(raw.find(geo[2],'Vertices')[0][1][0]).reshape(-1,3)*[1,-1,1]
    tri=np.array(raw.find(geo[2],'PolygonVertexIndex')[0][1][0]);tri=np.where(tri<0,-tri-1,tri).reshape(-1,3)
    bones=read(V.CONTRACT)['skeleton']['requiredBones'];w=np.zeros((len(xyz),len(bones)));trans={}
    for c in raw.find(o,'Deformer'):
        if c[1][2]!=b'Cluster':continue
        bone=[mods[r[1]] for r in con if r[0]==b'OO' and r[2]==c[1][0] and r[1] in mods][0]
        trans[bone]={n:raw.find(c[2],n)[0][1] for n in ('Transform','TransformLink')}
        if raw.find(c[2],'Indexes'):
            idx=np.array(raw.find(c[2],'Indexes')[0][1][0]);weights=np.array(raw.find(c[2],'Weights')[0][1][0]);w[idx,bones.index(bone)]=weights
    geom={k:raw.find(geo[2],n) for k,n in [('vertices','Vertices'),('polygons','PolygonVertexIndex'),('normals','LayerElementNormal'),('uvs','LayerElementUV')]}
    geom['materials']=[(x[1][1:],x[2]) for x in raw.find(o,'Material')]
    geom['lcl']=raw.props70([x for x in raw.find(o,'Model') if x[1][2]==b'Mesh'][0])
    geom['global']=raw.props70(raw.find(t,'GlobalSettings')[0])
    modelprops={mods[x[1][0]]:raw.props70(x) for x in raw.find(o,'Model')}
    return xyz,tri,w,bones,geom,modelprops,trans
def cpu():
    assert not (O/'cpu-review.json').exists()
    V.cpu();scope()
def scope():
    guard();assert read(O/'cpu-review.json')['passed'] and V.snapshot()==read(O/'protected-before.json')
    checks=[];rows=[]
    def check(n,v,d=None):checks.append(dict(name=n,passed=bool(v),detail=d))
    for p in list((A/'textures').glob('*'))+list((A/'fbx').glob('engineer_*.fbx')):
        check('unchanged '+p.name,sha(p)==sha(OLD/p.relative_to(A)))
    for lod in range(3):
        name=f'SK_Engineer_LOD{lod}.fbx';x,t,w,b,g,m,tr=loadmesh(A/'fbx'/name);ox,ot,ow,ob,og,om,otr=loadmesh(OLD/'fbx'/name)
        for key in ('vertices','polygons','normals','uvs','materials','lcl','global'):check(name+' unchanged '+key,g[key]==og[key])
        check(name+' unchanged skeleton and cluster bind transforms',m==om and tr==otr and b==ob)
        delta=abs(w-ow);changed=delta.max(1)>1e-10
        check(name+' exact changed vertex count',int(changed.sum())==[434,366,102][lod],int(changed.sum()))
        check(name+' changes restricted to torso height',x[changed,2].min()>=99 and x[changed,2].max()<=146.51,[float(x[changed,2].min()),float(x[changed,2].max())])
        region=(x[:,0]<-5)&(abs(x[:,1])<12)&(x[:,2]>105)&(x[:,2]<142)
        limbs=[i for i,n in enumerate(b) if n.startswith(('upperarm','lowerarm','thigh','calf'))]
        bad=float(w[region][:,limbs].sum(1).max());check(name+' central back limb influence',bad<=1e-4,bad)
        rows.append(dict(lod=lod,changedVertices=int(changed.sum()),regionVertices=int(region.sum()),backLimbWeightMax=bad))
    result=dict(task='MAIN218',passed=all(r['passed'] for r in checks),checks=checks,meshes=rows,gpu=False,installed=False)
    write(O/'scope-review.json',result);guard();assert result['passed'];print('r3 scope '+str(len(checks))+' checks passed',flush=True)
def native():
    guard();assert read(O/'cpu-review.json')['passed'] and read(O/'scope-review.json')['passed']
    assert not (O/'native-run.json').exists()
    assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
    h=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/('engineer218-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6]);h.mkdir();(h/'Input').mkdir()
    ev=O/h.name;ev.mkdir();write(O/'native-run.json',dict(host=str(h),evidence=str(ev)))
    old=read(OLDOUT/'native-run.json');oldhost=Path(old['host']);assets=read(OLDOUT/'plan.json')['engineerAssets']
    for rel,digest in assets.items():
        assert rel.startswith('Content/Engineer216/') and sha(oldhost/rel)==digest
        dst=h/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(oldhost/rel,dst)
    write(ev/'inherited-assets.json',assets)
    plan=dict(meshes=read(O/'cpu-review.json')['meshes'],requiredBones=read(V.CONTRACT)['skeleton']['requiredBones'],files={})
    for p in (A/'fbx').glob('SK_*.fbx'):shutil.copy2(p,h/'Input'/p.name);plan['files'][p.name]=sha(p)
    write(h/'Input/plan.json',plan);write(h/'engineer218-marker.json',dict(task='MAIN218',sourceManifest=HASH))
    project=h/'HostProject.uproject';write(project,dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=True) for n in ('PythonScriptPlugin','EditorScriptingUtilities')]+[dict(Name=n,Enabled=False) for n in ('UdpMessaging','TcpMessaging','TraceUtilities')]))
    (h/'Config').mkdir();(h/'Config/DefaultEngine.ini').write_text('[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n',encoding='utf-8')
    code=(L/'Tools/Engineer216-native.py').read_text('utf-8').replace('MAIN216','MAIN218').replace('WAYFARER_ENGINEER216_FIXED','WAYFARER_ENGINEER218_FIXED').replace('engineer216-marker','engineer218-marker')
    a=code.index('    textures={}');b=code.index('    skeleton=None;meshes=[]')
    code=code[:a]+'''    mat=U.load_asset(BASE+'/Materials/M_Engineer');mi=U.load_asset(BASE+'/Materials/MI_Engineer')
    check('inherited skeletal material usage',ME.has_material_usage(mat,U.MaterialUsage.MATUSAGE_SKELETAL_MESH))
    skeleton=U.load_asset(BASE+'/Meshes/SK_Engineer_LOD0_Skeleton');check('reuse existing r2 Skeleton',isinstance(skeleton,U.Skeleton));meshes=[]
'''+code[b+len('    skeleton=None;meshes=[]\n'):]
    code=code.replace('t.replace_existing=False','t.replace_existing=True;t.replace_existing_settings=True')
    code=code.replace('save(mesh);save(sk)','save(mesh)')
    code=code.replace("        if not RELOAD:imp(clip+'.fbx',clip,BASE+'/Animations',opts(skeleton,True))","        # Reuse frozen native r2 animation, no reimport.")
    code=code.replace('        if not RELOAD:save(anim)','        # No animation write permitted.')
    script=h/'engineer_native.py';script.write_text(code,encoding='utf-8')
    status=dict(task='MAIN218',host=str(h),evidence=str(ev),gpu=False,installed=False,pid=None)
    def state(**kw):status.update(kw);write(ev/'status.json',status)
    before=read(O/'protected-before.json');assert V.snapshot()==before
    env=os.environ.copy();env.update(WAYFARER_ENGINEER218_FIXED='MAIN218',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    for k in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(k,None)
    args=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(project),'-run=pythonscript','-script='+str(script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
    results=[]
    try:
        for phase in ('import','reload'):
            state(state=phase)
            with (ev/(phase+'.stdout.log')).open('wb') as out:
                p=subprocess.Popen(args+['-abslog='+str(h/(phase+'.log'))],cwd=h,env=env,stdout=out,stderr=subprocess.STDOUT,shell=False,creationflags=subprocess.CREATE_NO_WINDOW);state(pid=p.pid)
                try:exitcode=p.wait(360)
                except BaseException:p.kill();p.wait();raise
            state(pid=None)
            for f in (h/(phase+'-result.json'),h/(phase+'.log')):
                if f.exists():shutil.copy2(f,ev/f.name)
            r=read(ev/(phase+'-result.json'));results.append(r);assert exitcode==0 and r['completed'],r.get('error')
            print(phase+' passed='+str(r['passed']),flush=True)
        current={p.relative_to(h).as_posix():sha(p) for p in (h/'Content').rglob('*.uasset')}
        unchanged={p:d for p,d in assets.items() if not any(p.endswith(f'/SK_Engineer_LOD{i}.uasset') for i in range(3))}
        assert all(current[p]==d for p,d in unchanged.items()),'unexpected inherited asset write'
        write(ev/'assets.json',current);write(ev/'inherited-check.json',dict(passed=True,unchanged=unchanged))
        state(state='completed',passed=all(r['passed'] for r in results))
    except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
    finally:guard();same=V.snapshot()==before;state(productionUnchanged=same,artSourceUnchanged=True);assert same
if __name__=='__main__':
    assert sys.argv[1:] in (['cpu'],['scope'],['native']);globals()[sys.argv[1]]()
