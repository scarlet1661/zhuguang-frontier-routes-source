"""Fixed MAIN206 frozen P2/P3/P4 technical acceptance; never installs art."""
from pathlib import Path
import sys,json,csv,hashlib,collections,importlib.util,functools
import numpy as np
from PIL import Image
LAB=Path(__file__).resolve().parents[1]
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1'
OUT=LAB/'Automation/Evidence/CockpitBatches-20261028'
read=lambda p:json.loads(p.read_text('utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),'utf-8')
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
CONTRACT=LAB/'Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-equipment.json'
ADDENDUM=LAB/'Docs/ArtContracts/ART-FUT-DETAIL-02-p34-addendum.json'
def guard():
    r=read(OUT/'receipt.json')
    assert all(sha(ART/p)==h for p,h in r['files'].items()),'Frozen input changed'
    assert sha(CONTRACT)==r['contractSha256'] and sha(ADDENDUM)==r['addendumSha256']
    return r
def receipt():
    assert not OUT.exists();OUT.mkdir()
    files={};packs=[]
    for batch in ('p2','p3','p4'):
        root=ART/('staging-'+batch);listed={}
        for line in (root/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
            h,rel=line.split(None,1);rel=rel.strip().lstrip('*');p=(root/rel).resolve()
            assert p.is_relative_to(root.resolve()) and p.is_file() and rel not in listed
            assert sha(p)==h;listed[rel]=h
        assert {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}==set(listed)|{'SHA256SUMS.txt'}
        for line in (root/'FILELIST.txt').read_text('utf-8-sig').splitlines():
            rel,size=line.split('\t');assert (root/rel).stat().st_size==int(size)
        files.update({('staging-'+batch+'/'+p):h for p,h in listed.items()});files['staging-'+batch+'/SHA256SUMS.txt']=sha(root/'SHA256SUMS.txt')
        m=read(root/'manifest.json');assert m['contract']['sha256']==sha(CONTRACT)
        packs.append(dict(batch=batch,payloads=len(listed),manifestSha256=sha(root/'SHA256SUMS.txt')))
    # Frozen P1 remains the authoritative reader and atlas baseline.
    p1=read(LAB/'Automation/Evidence/CockpitP1-20261027/receipt.json')
    for p,h in p1['files'].items():assert sha(ART/'staging-p1'/p)==h;files['staging-p1/'+p]=h
    write(OUT/'receipt.json',dict(task='MAIN206',packs=packs,files=files,contractSha256=sha(CONTRACT),addendumSha256=sha(ADDENDUM)))
    old=read(LAB/'Automation/Evidence/ConsolePlayer-20261027/protected-before.json')
    install=read(LAB/'Automation/Evidence/CockpitShadow-20261027/installation.json');old['Config/DefaultEngine.ini']=install['afterSha256']
    assert all(sha(LAB/p)==h for p,h in old.items());write(OUT/'protected-before.json',old)
    print(json.dumps(packs))
def contains_xy(p,tr):
    a,b,c=tr[:,0,:2],tr[:,1,:2],tr[:,2,:2];ab=b-a;ac=c-a;q=p[:2]-a;den=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0];valid=abs(den)>1e-12
    u=np.divide(q[:,0]*ac[:,1]-q[:,1]*ac[:,0],den,out=np.zeros_like(den),where=valid);v=np.divide(ab[:,0]*q[:,1]-ab[:,1]*q[:,0],den,out=np.zeros_like(den),where=valid)
    return bool(np.any(valid&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)))

def cross2(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]

def polygon_area(p):
    if len(p)<3:return 0.0
    p=np.asarray(p);q=p-p[0];return abs(float(np.sum(cross2(q,np.roll(q,-1,axis=0)))))/2

def clip_triangle(poly,triangle):
    """Inclusive convex clipping; preserve original supported footprint, not bar AABB."""
    poly=[np.asarray(p)[:2] for p in poly];t=np.asarray(triangle)[:,:2]
    orientation=np.sign(cross2(t[1]-t[0],t[2]-t[0]))
    if not orientation:return []
    for a,b in zip(t,np.roll(t,-1,axis=0)):
        result=[]
        if not poly:break
        previous=poly[-1];dp=orientation*cross2(b-a,previous-a)
        for point in poly:
            d=orientation*cross2(b-a,point-a)
            if (d>=-1e-10)!=(dp>=-1e-10):
                result.append(previous+(point-previous)*(dp/(dp-d)))
            if d>=-1e-10:result.append(point)
            previous,dp=point,d
        poly=result
    return poly
def cpu():
    guard();raw=module('raw206',ART/'staging-p1/source/fbx_raw.py');raw.parse_fbx=functools.lru_cache(maxsize=4)(raw.parse_fbx)
    c=read(CONTRACT);ad=read(ADDENDUM);refs={p['id']:p for p in c['referenceParts']};parts={p['id']:p for p in read(LAB/'SourceData/import-manifest.json')['parts']}
    checks=[];models=[];geo={};totals=collections.Counter();textures=[];contacts=[]
    def check(n,ok,d=None):checks.append(dict(name=n,passed=bool(ok),detail=d))
    for batch in ('p2','p3','p4'):
        root=ART/('staging-'+batch);rows=list(csv.DictReader((root/'data'/(batch+'-mapping.csv')).open(encoding='utf-8-sig')))
        expected=c['groups']['P2_left_display_shell'] if batch=='p2' else ad['scope'][batch.upper()+'ReplacementParts']
        check(batch+' exact replacement scope',len(rows)==len(expected)*3 and {(r['partId'],int(r['lod'])) for r in rows}=={(p,i) for p in expected for i in range(3)})
        for r in rows:
            p=root/r['fbx'];name=p.stem;pid=r['partId'];lod=int(r['lod']);ref=refs[pid];m=raw.model_mesh(p,name);v=np.array(m['vertices']);t=np.array(m['polygons'],dtype=int)
            local=v*[100,-100,100];world=local+ref['origin'];tr=world[t];geo[(pid,lod)]=tr
            lo=np.array(ref['boundsMin']).copy();hi=np.array(ref['boundsMax'])
            if pid=='part_00134':lo[2]=ad['bootSkirt']['candidateMinimumZCm']
            outside=max(0,float((lo-world.min(0)).max()),float((world.max(0)-hi).max()))
            check(name+' finite triangles/count',t.shape==(int(r['triangles']),3) and np.isfinite(v).all());check(name+' envelope',outside<.001,outside)
            check(name+' mapping and pivot',r['sourceId']==ref['sourceId'] and np.allclose(json.loads(r['originUeCm']),ref['origin'],atol=1e-6))
            check(name+' original FBX transform',np.allclose(m['lcl'].get('Lcl Translation',[0,0,0]),[0,0,0]) and np.allclose(m['lcl'].get('Lcl Rotation',[0,0,0]),[0,0,180]) and np.allclose(m['lcl'].get('Lcl Scaling',[1,1,1]),[1,1,1]))
            area=np.linalg.norm(np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]),axis=1)/2;check(name+' no tiny/degenerate area',float(area.min())>=.0001,float(area.min()))
            keys={};ids=np.array([keys.setdefault(tuple(x),len(keys)) for x in v]);edges=collections.Counter();directed=collections.Counter()
            for f in ids[t]:
                for a,b in zip(f,np.roll(f,-1)):edges[tuple(sorted((int(a),int(b))))]+=1;directed[(int(a),int(b))]+=1
            check(name+' closed oriented shell',all(n==2 for n in edges.values()) and all(n==1 for n in directed.values()))
            n=np.array(next(iter(m['normals'].values()))).reshape(-1,3);check(name+' finite unit normals',np.isfinite(n).all() and abs(np.linalg.norm(n,axis=1)-1).max()<1e-4)
            u=np.array(m['uvs']['UVMap']).reshape(-1,3,2);uvarea=abs(cross2(u[:,1]-u[:,0],u[:,2]-u[:,0]))/2
            check(name+' dual finite UVs',len(m['uvs'])==2 and all(np.isfinite(z).all() for z in m['uvs'].values()) and u.min()>=0 and u.max()<=1 and (batch!='p2' or u[:,:,0].min()>=.5))
            check(name+' LOD0 nonzero UV',lod>0 or np.all(uvarea>1e-12));variant='A' if batch=='p2' else 'B';check(name+' one material',m['materials']==['MI_K01_Equip'+variant])
            models.append(dict(name=name,part=pid,lod=lod,sourceRelative=p.relative_to(ART).as_posix(),variant=variant,triangles=len(t),bounds=[local.min(0).tolist(),local.max(0).tolist()],outsideCm=outside));totals[lod]+=len(t)
        tex=sorted((root/'textures').glob('*.png'));check(batch+' three 2K RGB textures',len(tex)==3 and all(Image.open(p).size==(2048,2048) and Image.open(p).mode=='RGB' for p in tex))
        if batch!='p4':textures.extend(p.relative_to(ART).as_posix() for p in tex)
    for p in (ART/'staging-p2/textures').glob('*.png'):
        a=np.array(Image.open(p));b=np.array(Image.open(ART/'staging-p1/textures'/p.name));check(p.name+' frozen P1 half bit exact',np.array_equal(a[:,:1024],b[:,:1024]))
    for p in (ART/'staging-p3/textures').glob('*.png'):check(p.name+' P3/P4 shared texture exact',sha(p)==sha(ART/'staging-p4/textures'/p.name))
    check('P3/P4 shared blend exact',sha(next((ART/'staging-p3/blend').glob('*.blend')))==sha(next((ART/'staging-p4/blend').glob('*.blend'))))
    check('hidden originals not replaced',not set(ad['scope']['retainedOriginalParts'])&{x['part'] for x in models})
    ref=parts['part_00142'];m=raw.model_mesh(LAB/'SourceData/FBX'/ref['fbx'],'part_00142');v=np.array(m['vertices'])*[100,-100,100]+ref['origin'];tr=v[np.array(m['polygons'])];originalTop=tr[(abs(tr[:,:,2]-v[:,2].max())<1e-5).all(1)]
    check('contact clipping known half-triangle',abs(polygon_area(clip_triangle([[0,0],[1,0],[1,1],[0,1]],[[0,0],[1,0],[0,1]]))-.5)<1e-12)
    for lod in range(3):
        tr=geo[('part_00142',lod)];top=float(tr[:,:,2].max());flat=tr[(abs(tr[:,:,2]-top)<1e-5).all(1)];check('head protected top LOD'+str(lod),abs(top-ad['throttleSupport']['restoreTopPlaneZCm'])<.0001,top)
        for pid in ad['throttleSupport']['protectedBarParts']:
            ref=parts[pid];m=raw.model_mesh(LAB/'SourceData/FBX'/ref['fbx'],pid);v=np.array(m['vertices'])*[100,-100,100]+ref['origin'];bt=v[np.array(m['polygons'])];z=v[:,2].min();bottom=bt[(abs(bt[:,:,2]-z)<1e-5).all(1)];points=np.concatenate([bottom.reshape(-1,3),bottom.mean(1)])
            baseline=[clip_triangle(b,o) for b in bottom for o in originalTop];baseline=[p for p in baseline if polygon_area(p)>1e-12]
            originalArea=sum(polygon_area(p) for p in baseline)
            retainedArea=sum(polygon_area(clip_triangle(p,t)) for p in baseline for t in flat)
            candidateArea=sum(polygon_area(clip_triangle(b,t)) for b in bottom for t in flat)
            gap=float(z-top);covered=originalArea>0 and abs(retainedArea-originalArea)<1e-5 and abs(candidateArea-originalArea)<1e-5
            topNormal=np.cross(flat[:,1]-flat[:,0],flat[:,2]-flat[:,0])[:,2];bottomNormal=np.cross(bottom[:,1]-bottom[:,0],bottom[:,2]-bottom[:,0])[:,2]
            detail=dict(gapCm=gap,originalSupportCm2=originalArea,retainedSupportCm2=retainedArea,candidateSupportCm2=candidateArea,covered=covered,opposed=bool(np.all(topNormal[:,None]*bottomNormal<0)))
            check(pid+' seated footprint LOD'+str(lod),abs(gap)<.0001 and covered and detail['opposed'],detail);contacts.append(dict(part=pid,lod=lod,**detail))
        boot=geo[('part_00134',lod)];base=geo[('part_00133',lod)];z=float(base[:,:,2].max());baseTop=base[(abs(base[:,:,2]-z)<1e-5).all(1)];low=float(boot[:,:,2].min());points=boot.reshape(-1,3);points=points[abs(points[:,2]-low)<1e-5]
        check('boot permitted seated skirt LOD'+str(lod),abs(low-ad['bootSkirt']['candidateMinimumZCm'])<.0001 and -.0101<=low-z<=0 and all(contains_xy(p,baseTop) for p in points),dict(bottomCm=low,baseCm=z))
    # Test both text planes against all newly delivered meshes, at every LOD.
    eye=np.array(c['camera']['seatedEyeCm'])
    for pi,plane in enumerate(c['displayTextPlanes']):
        centre=np.array(plane['position']);up=np.array(plane['up']);right=np.cross(up,plane['normal']);right/=np.linalg.norm(right)
        for lod in range(3):
            tr=np.concatenate([v for (p,l),v in geo.items() if l==lod]);a=tr[:,0];e1=tr[:,1]-a;e2=tr[:,2]-a;s=eye-a;q=np.cross(s,e1);blocked=0
            for x in np.linspace(-.5,.5,21):
                for y in np.linspace(-.5,.5,11):
                    d=centre+right*x*plane['width']+up*y*plane['height']-eye;p=np.cross(d,e2);det=np.sum(e1*p,1);mask=abs(det)>1e-12;inv=np.divide(1,det,out=np.zeros_like(det),where=mask);u=np.sum(s*p,1)*inv;v=np.sum(d*q,1)*inv;t=np.sum(e2*q,1)*inv
                    blocked+=bool(np.any(mask&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>1e-6)&(t<1-1e-6)))
            check('text plane '+str(pi)+' LOD'+str(lod)+' unobstructed 231 rays',blocked==0,blocked)
    bindings=read(LAB/'SourceData/runtime-bindings.json')['actors'];ids={x['part'] for x in models};selected=[a for a in bindings if a['actor'] in ids]
    check('28 static visual/no collision actors',len(selected)==28 and all(a['kind']=='visual' and not a['mechanism'] and not a['collisionEnabled'] and not a['blocksPawn'] for a in selected))
    p1=read(LAB/'Automation/Evidence/CockpitP1-20261027/cpu-review.json')['triangles'];check('combined four batches within budget',all(totals[i]+p1[str(i)]<=v for i,v in enumerate((30000,15000,5000))))
    guard();report=dict(task='MAIN206',passed=all(x['passed'] for x in checks),checks=checks,meshes=models,triangles=dict(totals),textureSources=textures,contacts=contacts,gpuVerified=False,engineVerified=False,installed=False)
    write(OUT/'cpu-review.json',report);print(json.dumps(dict(passed=report['passed'],checks=len(checks),triangles=dict(totals),failed=[x for x in checks if not x['passed']]),ensure_ascii=False))
if __name__=='__main__':
    action=sys.argv[1:];assert action in (['receipt'],['cpu'],['native'],['buffers'])
    if action==['receipt']:receipt()
    elif action==['cpu']:cpu()
    else:
        p1=module('native206',LAB/'Tools/Verify-CockpitP1.py');p1.ART=ART;p1.OUT=OUT;p1.TASK='MAIN206-P234';p1.source_guard=guard
        (p1.native if action==['native'] else p1.buffers)()
