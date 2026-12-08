"""MAIN204 fixed read-only review of the logged P3/P4 greybox, not install acceptance."""
from pathlib import Path
import json,hashlib,importlib.util,collections
import numpy as np
LAB=Path(__file__).resolve().parents[1];BASE=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1'
WORK=BASE/'work/out/p34g';OUT=LAB/'Automation/Evidence/CockpitGreybox-20261027';OUT.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
sources=[*sorted((WORK/'fbx').glob('*.fbx')),WORK/'data/build-report.json',WORK/'p34-check.json',WORK/'render_grey/board_p34_greybox.png',BASE/'work/out/p34/p34-inventory.json']
assert len(sources)==26
before={str(p):sha(p) for p in sources};write(OUT/'work-read-snapshot.json',dict(files=before,meaning='Read-only greybox snapshot; unfinished, not a frozen resource package'))
contractPath=LAB/'Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-equipment.json';contract=read(contractPath);refs={p['id']:p for p in contract['referenceParts']}
manifestPath=LAB/'SourceData/import-manifest.json';manifest=read(manifestPath);parts={p['id']:p for p in manifest['parts']}
materials={m['id']:m for m in manifest['materials']}
bindingPath=LAB/'SourceData/runtime-bindings.json';bindings=read(bindingPath)
parser=BASE/'staging-p1/source/fbx_raw.py';receipt=read(LAB/'Automation/Evidence/CockpitP1-20261027/receipt.json');assert sha(parser)==receipt['files']['source/fbx_raw.py']
spec=importlib.util.spec_from_file_location('grey_raw',parser);raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
build=read(WORK/'data/build-report.json');geo={};rows=[];checks=[]
def check(n,ok,detail=None):checks.append(dict(name=n,passed=bool(ok),detail=detail))
def geom(p,name,origin):
    m=raw.model_mesh(p,name);v=np.array(m['vertices'])*[100,-100,100]+origin;t=np.array(m['polygons'],dtype=int);return v,t,m
def original(pid):
    p=parts[pid];file=LAB/'SourceData/FBX'/p['fbx'];before.setdefault(str(file),sha(file));return geom(file,pid,p['origin'])
for pid,d in build['parts'].items():
    p=WORK/'fbx'/(d['name']+'.fbx');v,t,m=geom(p,d['name'],parts[pid]['origin']);geo[pid]=(v,t,m);ref=refs[pid]
    error=max(0,float((np.array(ref['boundsMin'])-v.min(0)).max()),float((v.max(0)-ref['boundsMax']).max()))
    keys={};ids=np.array([keys.setdefault(tuple(np.round(x,6)),len(keys)) for x in v]);tt=ids[t];edges=collections.Counter();directions=collections.Counter()
    for a,b,c in tt:
        for x,y in ((a,b),(b,c),(c,a)):edges[tuple(sorted((int(x),int(y))))]+=1;directions[(int(x),int(y))]+=1
    area=np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=1)/2
    check(pid+' mapping/bounds',p.exists() and error<.001 and len(t)==d['triangles'],error)
    check(pid+' closed oriented topology',all(x==2 for x in edges.values()) and all(x==1 for x in directions.values()))
    check(pid+' no degenerate triangles',float(area.min())>1e-6,float(area.min()))
    check(pid+' finite geometry/normals',np.isfinite(v).all() and all(np.isfinite(n).all() for n in m['normals'].values()))
    rows.append(dict(id=pid,name=d['name'],triangles=len(t),boundsMin=v.min(0).tolist(),boundsMax=v.max(0).tolist(),outsideCm=error))
check('22 logged greybox parts only',set(geo)==set(contract['groups']['P3_control_modules']+contract['groups']['P4_insert_and_connection_surfaces']))
def winding(points,tr):
    vals=[]
    for p in points:
        a,b,c=tr[:,0]-p,tr[:,1]-p,tr[:,2]-p;la,lb,lc=[np.linalg.norm(x,axis=1) for x in (a,b,c)]
        det=np.sum(a*np.cross(b,c),axis=1);den=la*lb*lc+np.sum(a*b,axis=1)*lc+np.sum(b*c,axis=1)*la+np.sum(c*a,axis=1)*lb
        vals.append(abs(float(np.sum(2*np.arctan2(det,den))/(4*np.pi))))
    return np.array(vals)
bootV,bootT,_=geo['part_00134'];bootTr=bootV[bootT];hidden=[]
for pid in ('part_00135','part_00136','part_00137'):
    v,t,m=original(pid);samples=np.concatenate([v,v[t].mean(1),(v[t[:,0]]+v[t[:,1]])/2,(v[t[:,1]]+v[t[:,2]])/2,(v[t[:,2]]+v[t[:,0]])/2]);w=winding(samples,bootTr)
    hidden.append(dict(id=pid,sourceId=parts[pid]['sourceId'],samples=len(samples),inside=int((w>.99).sum()),minWinding=float(w.min()),maxWinding=float(w.max())))
    check(pid+' original hidden mesh stays inside new boot at all samples',np.all(w>.99))
# Seat sight and collision are unchanged because no files are installed. This
# only measures a candidate visual skirt extent at the already existing base.
plateV,plateT,_=geo['part_00133'];plateTr=plateV[plateT];topZ=float(plateV[:,2].max());bottomZ=float(bootV[:,2].min());bottom=bootV[np.abs(bootV[:,2]-bottomZ)<1e-5]
topTr=plateTr[np.max(abs(plateTr[:,:,2]-topZ),axis=1)<1e-5]
def triangle_xy_contains(p,tr):
    a,b,c=tr[:,0,:2],tr[:,1,:2],tr[:,2,:2];ab=b-a;ac=c-a;ap=p[:2]-a;den=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0];valid=abs(den)>1e-12;u=np.divide(ap[:,0]*ac[:,1]-ap[:,1]*ac[:,0],den,out=np.zeros_like(den),where=valid);v=np.divide(ab[:,0]*ap[:,1]-ab[:,1]*ap[:,0],den,out=np.zeros_like(den),where=valid)
    return bool(np.any(valid&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)))
baseCovered=all(triangle_xy_contains(p,topTr) for p in bottom)
check('boot bottom footprint inside base top triangles',baseCovered)
bootProposal=dict(sourceId=parts['part_00134']['sourceId'],part='part_00134',bottomZCm=bottomZ,baseTopZCm=topZ,gapCm=bottomZ-topZ,bottomVertices=len(bottom),baseCoversBottom=baseCovered,candidateLowerZCm=topZ-.01,meaning='Geometry design allowance only; lower skirt may extend to base top minus .01cm, keep original XY and geometry above old bottom. Not installed or collision verified.')
lo=bootV.min(0).copy();hi=bootV.max(0).copy();lo[2]=topZ-.01;hi[2]=bottomZ
bootProposal['extensionBoundsCm']=[lo.tolist(),hi.tolist()]
def triangle_box_hits(triangles,lo,hi):
    # Full triangle/AABB SAT: box axes, triangle normal, nine edge cross axes.
    center=(lo+hi)/2;extent=(hi-lo)/2;hits=0
    for tri in triangles:
        p=tri-center;e=np.roll(p,-1,axis=0)-p
        axes=np.concatenate([np.eye(3),np.cross(e[0],e[1])[None,:],np.cross(e[:,None,:],np.eye(3)[None,:,:]).reshape(-1,3)])
        axes=axes[np.linalg.norm(axes,axis=1)>1e-12];axes/=np.linalg.norm(axes,axis=1,keepdims=True)
        projection=p@axes.T;radius=np.abs(axes)@extent
        if not np.any((projection.min(0)>radius+1e-7)|(projection.max(0)<-radius-1e-7)):hits+=1
    return hits
neighbours=[]
for pid,p in parts.items():
    if pid=='part_00134' or 'boundsMin' not in p:continue
    if not(np.all(np.array(p['boundsMin'])<=hi) and np.all(np.array(p['boundsMax'])>=lo)):continue
    v,t,m=original(pid);tr=v[t];broad=(tr.min(1)<=hi).all(1)&(tr.max(1)>=lo).all(1)
    neighbours.append(dict(id=pid,name=p['name'],kind=p['kind'],triangleBroadCandidates=int(broad.sum()),surfaceTrianglesIntersectingExtensionBox=triangle_box_hits(tr[broad],lo,hi)))
bootProposal['sourceSurfaceNeighbours']=neighbours
bootProposal['sourceSurfaceLimit']='Source FBX only, including original base; no production collision or updated console-r3 guarantee.'
check('candidate boot skirt intersects no other source surface',all(n['id']=='part_00133' or n['surfaceTrianglesIntersectingExtensionBox']==0 for n in neighbours))
# Opposite normals alone are not a rendering verdict: the source head is
# two-sided, while the bars are one-sided. Record the actual material flags.
headV,headT,headM=geo['part_00142'];headZ=float(headV[:,2].max());headTr=headV[headT];headFlat=headTr[np.max(abs(headTr[:,:,2]-headZ),axis=1)<1e-5];headN=np.cross(headFlat[:,1]-headFlat[:,0],headFlat[:,2]-headFlat[:,0]);headN/=np.linalg.norm(headN,axis=1,keepdims=True)
bars=[]
for pid in ('part_01268','part_01269','part_01270','part_01271','part_01272'):
    v,t,m=original(pid);z=float(v[:,2].min());tr=v[t];flat=tr[np.max(abs(tr[:,:,2]-z),axis=1)<1e-5];n=np.cross(flat[:,1]-flat[:,0],flat[:,2]-flat[:,0]);n/=np.linalg.norm(n,axis=1,keepdims=True)
    dots=headN@n.T;bars.append(dict(id=pid,sourceId=parts[pid]['sourceId'],bottomZCm=z,gapToHeadCm=z-headZ,headTopFaceCount=len(headFlat),barBottomFaceCount=len(flat),normalDotRange=[float(dots.min()),float(dots.max())],materials=m['materials']))
    check(pid+' opposing seated contact faces',np.all(dots<-.999) and abs(z-headZ)<.0001)
oldHeadV,oldHeadT,oldHeadM=original('part_00142')
def material_summary(names):return [dict(id=n,twoSided=materials[n]['twoSided'],transparent=materials[n]['transparent'],shader=materials[n]['shader']) for n in names]
throttleReview=dict(originalHeadTopZCm=float(oldHeadV[:,2].max()),candidateTopZCm=headZ,originalHeadMaterials=material_summary(oldHeadM['materials']),barMaterials=material_summary(bars[0]['materials']),workAlreadyLoweredDespiteLogUnimplemented=True,decision='Restore the protected support plane; build the new closed opaque candidate with explicitly outward, one-sided materials and verify underside/contact views. Do not modify shared original materials. Opposing normals alone do not prove absence of flicker; source head is two-sided. GPU remains pending.')
runtimeBindings=[{k:a[k] for k in ('actor','node','kind','mechanism','collisionEnabled','blocksPawn')} for a in bindings['actors'] if a['actor'] in geo]
check('all 22 targets have static visual runtime bindings',len(runtimeBindings)==22 and all(a['kind']=='visual' and not a['mechanism'] and not a['collisionEnabled'] and not a['blocksPawn'] for a in runtimeBindings))
report=dict(task='MAIN204',scope='In-progress greybox review, no resource installation',checks=checks,passed=all(x['passed'] for x in checks),triangles=sum(x['triangles'] for x in rows),meshes=rows,hiddenOriginalParts=hidden,bootProposal=bootProposal,throttleContact=bars,geometryNote='All containment checks sampled, not exhaustive solid intersection; GPU untested',contractSha256=sha(contractPath),manifestSha256=sha(manifestPath),bindingSha256=sha(bindingPath),gpuVerified=False,installed=False,personalSaveAccessed=False)
report.update(throttleReview=throttleReview,runtimeBindings=runtimeBindings)
assert all(sha(Path(p))==h for p,h in before.items()),'Input changed while read; do not approve snapshot'
write(OUT/'work-read-snapshot.json',dict(files=before,allUnchangedDuringReview=True,meaning='Read-only greybox snapshot, not frozen delivery'))
write(OUT/'geometry-review.json',report)
print(json.dumps(dict(passed=report['passed'],checks=len(checks),triangles=report['triangles'],boot=bootProposal,bars=bars,hidden=hidden),ensure_ascii=False))
