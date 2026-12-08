"""Independent render-buffer geometry, inclusive rays and moving-part clearance tests."""
from pathlib import Path
import importlib.util,json,math,collections
import numpy as np
s=importlib.util.spec_from_file_location('verify221',Path(__file__).with_name('Verify-Interceptor221.py'));V=importlib.util.module_from_spec(s);s.loader.exec_module(V)
V.guard();A,src=V.geom();run=V.read(V.OUT/'native-run.json');HOST=Path(run['host']);checks=[];native={};metrics=[]
sp=importlib.util.spec_from_file_location('fbx221',V.ART/'source/g007_fbx.py');raw=importlib.util.module_from_spec(sp);sp.loader.exec_module(raw)
def source_normals(path):
    top,_=raw.parse_fbx(path);g=raw.find(raw.find(top,'Objects')[0][2],'Geometry')[0]
    node=raw.find(g[2],'LayerElementNormal')[0];mapping=raw.find(node[2],'MappingInformationType')[0][1][0];reference=raw.find(node[2],'ReferenceInformationType')[0][1][0]
    ns=np.array(raw.find(node[2],'Normals')[0][1][0]).reshape(-1,3);indices=raw.find(node[2],'NormalsIndex');index=np.array(indices[0][1][0]) if indices else None
    ids=raw.find(g[2],'PolygonVertexIndex')[0][1][0];norm=[];poly=[];pid=0
    for pv,x in enumerate(ids):
        vi=-x-1 if x<0 else x;k=pv if mapping==b'ByPolygonVertex' else (vi if mapping in (b'ByVertice',b'ByVertex') else pid)
        if reference==b'IndexToDirect':k=index[k]
        poly.append(ns[k])
        if x<0:
            norm.extend([[poly[0],poly[j],poly[j+1]] for j in range(1,len(poly)-1)]);poly=[];pid+=1
    return np.array(norm)*[1,-1,1]
def ck(n,b,d=None):checks.append(dict(name=n,passed=bool(b),detail=d))
def unique_edges(tr):
    vs,ii=np.unique(tr.reshape(-1,3),axis=0,return_inverse=True);ii=ii.reshape(-1,3)
    e=np.unique(np.sort(np.concatenate([ii[:,[0,1]],ii[:,[1,2]],ii[:,[2,0]]]),axis=1),axis=0)
    return vs[e]
def pointdist(points,tr):
    a=tr[:,0];ab=tr[:,1]-a;ac=tr[:,2]-a;n=np.cross(ab,ac);n2=np.sum(n*n,axis=1);d00=np.sum(ab*ab,axis=1);d01=np.sum(ab*ac,axis=1);d11=np.sum(ac*ac,axis=1);den=d00*d11-d01*d01
    p=points[:,None,:];ap=p-a;sd=np.sum(ap*n,axis=-1);proj=ap-sd[...,None]/n2[None,:,None]*n
    d20=np.sum(proj*ab,axis=-1);d21=np.sum(proj*ac,axis=-1);u=(d11*d20-d01*d21)/den;v=(d00*d21-d01*d20)/den
    ds=np.where((u>=0)&(v>=0)&(u+v<=1),sd*sd/n2,np.inf)
    for st,en in ((tr[:,0],tr[:,1]),(tr[:,1],tr[:,2]),(tr[:,2],tr[:,0])):
        e=en-st;t=np.clip(np.sum((p-st)*e,axis=-1)/np.sum(e*e,axis=-1),0,1);ds=np.minimum(ds,np.sum((p-st-t[...,None]*e)**2,axis=-1))
    return float(np.sqrt(ds.min()))
def edgedist(e,f):
    p=e[:,None,0];q=f[None,:,0];u=e[:,None,1]-p;v=f[None,:,1]-q;w=p-q
    aa=np.sum(u*u,axis=-1);bb=np.sum(u*v,axis=-1);cc=np.sum(v*v,axis=-1);dd=np.sum(u*w,axis=-1);ee=np.sum(v*w,axis=-1);den=aa*cc-bb*bb
    sn=np.divide(bb*ee-cc*dd,den,out=np.zeros_like(den),where=np.abs(den)>1e-12);tn=np.divide(aa*ee-bb*dd,den,out=np.zeros_like(den),where=np.abs(den)>1e-12)
    internal=np.where((den>1e-12)&(sn>=0)&(sn<=1)&(tn>=0)&(tn<=1),np.sum((w+sn[...,None]*u-tn[...,None]*v)**2,axis=-1),np.inf)
    best=float(internal.min())
    for pp in (e[:,None,0],e[:,None,1]):
        t=np.clip(np.sum((pp-q)*v,axis=-1)/cc,0,1);best=min(best,float(np.sum((pp-q-t[...,None]*v)**2,axis=-1).min()))
    for qq in (f[None,:,0],f[None,:,1]):
        t=np.clip(np.sum((qq-p)*u,axis=-1)/aa,0,1);best=min(best,float(np.sum((qq-p-t[...,None]*u)**2,axis=-1).min()))
    return math.sqrt(best)
def crossings(e,tr):
    hits=[]
    for st,en in e:
        dd=en-st;ln=np.linalg.norm(dd)
        ix,dist=V.ray(st,dd/ln,tr,ln)
        if len(ix):hits.append(dict(point=(st+dd/ln*float(dist.min())).tolist(),distanceCm=float(dist.min())))
    return hits
def clearance(tr,other):
    # AABB cull only distant triangles, never narrow the pair set around a presumed gap.
    low=tr.min((0,1));high=tr.max((0,1));keep=np.all(other.max(1)>=low-5,axis=1)&np.all(other.min(1)<=high+5,axis=1)
    if not keep.any():return 5.,[]
    other=other[keep];e=unique_edges(tr);f=unique_edges(other);hit=crossings(e,other)+crossings(f,tr)
    if hit:return 0.,hit
    return min(pointdist(np.unique(tr.reshape(-1,3),axis=0),other),pointdist(np.unique(other.reshape(-1,3),axis=0),tr),edgedist(e,f)),[]
for key,m in src.items():
    j=V.read(HOST/('reload-'+A['components'][key]['mesh']+'-render.json'));v=np.array(j['verticesCm']);t=np.array(j['triangles']).reshape(-1,3);normal=np.array(j['normals']);tr=v[t]
    ref=m['local'][m['triangles']];dist=np.linalg.norm(tr.mean(1)[:,None,:]-ref.mean(1)[None,:,:],axis=-1);match=dist.argmin(1)
    ck(key+' triangle bijection',len(set(match))==len(ref) and dist.min(1).max()<.001,float(dist.min(1).max()))
    refn=np.cross(m['vertices'][m['triangles']][:,1]-m['vertices'][m['triangles']][:,0],m['vertices'][m['triangles']][:,2]-m['vertices'][m['triangles']][:,0]);refn=refn/np.linalg.norm(refn,axis=1)[:,None]*[1,-1,1]
    nd=np.sum(normal[t]*refn[match,None,:],axis=-1);ck(key+' normals face outward',nd.min()>0,float(nd.min()))
    # Compare imported smooth normals to the authored loop normals, not flat face normals.
    sn=source_normals(V.ART/A['components'][key]['fbx']);ne=[]
    for ti,ri in enumerate(match):
        corner=np.linalg.norm(tr[ti,:,None,:]-ref[ri,None,:,:],axis=-1).argmin(1)
        ne.extend(np.linalg.norm(normal[t[ti]]-sn[ri,corner],axis=-1).tolist())
    ck(key+' authored normals within FPackedNormal precision',max(ne)<=math.sqrt(3)/254+1e-5,max(ne))
    ve=np.linalg.norm(v[:,None,:]-m['local'][None,:,:],axis=-1).min(1).max();ck(key+' local pivots and vertices retained',ve<.001,float(ve))
    got=[]
    for section in j['sections']:got.extend([section['material']]*section['triangles'])
    ck(key+' native face material identity',all(n==m['triMaterial'][i] for n,i in zip(got,match)))
    native[key]=tr+np.array(A['components'][key]['localTransform']['translationCm']);metrics.append(dict(id=key,maxVertexErrorCm=float(ve),minFaceNormalDot=float(nd.min()),maxAuthoredNormalError=max(ne)))
# Door rotations use a right-handed math matrix: -angle for left, +angle for right;
# UE Rotator roll has the opposite sign. Closed origin data is assembly-root relative.
motion=[]
for key,sign in [('weapon_door_l',-1),('weapon_door_r',1)]:
    pivot=np.array(A['components'][key]['localTransform']['translationCm']);local=native[key]-pivot
    other=np.concatenate([tr for k,tr in native.items() if k not in ('weapon_door_l','weapon_door_r')]);minimum=1e9;bad=[];bottom=1e9;poses=[]
    for angle in np.linspace(0,90,181):
        theta=math.radians(sign*angle);c=math.cos(theta);si=math.sin(theta);rot=np.array([[1,0,0],[0,c,-si],[0,si,c]]);tr=local@rot.T+pivot
        gap,hits=clearance(tr,other);minimum=min(minimum,gap);bottom=min(bottom,float(tr[:,:,2].min()))
        if hits:bad.append(dict(angleDeg=float(angle),hits=hits[:2]))
        poses.append(dict(angleDeg=float(angle),minClearanceCm=gap,bottomZCm=float(tr[:,:,2].min())))
    radius=float(np.linalg.norm(local[:,:,[1,2]],axis=-1).max());between=2*radius*math.sin(math.radians(.25)/2)
    ck(key+' sweep no crossings',not bad,bad[:3]);ck(key+' clearance exceeds half-step movement',minimum>between,dict(sampledMinimumCm=minimum,halfStepDisplacementBoundCm=between,conservativeClearanceCm=minimum-between))
    motion.append(dict(id=key,stepDeg=.5,samples=181,bottomZCm=bottom,minClearanceCm=minimum,continuousClearanceLowerBoundCm=minimum-between,intersections=bad,poses=poses))
# Barrel shell components (one carriage, two tubes), actual render-buffer weld.
tr=native['weapon_barrels'];v,idx=np.unique(np.round(tr.reshape(-1,3),4),axis=0,return_inverse=True);idx=idx.reshape(-1,3);par=list(range(len(v)))
def root(i):
    while par[i]!=i:par[i]=par[par[i]];i=par[i]
    return i
for face in idx:
    for i in face[1:]:par[root(int(i))]=root(int(face[0]))
shells={}
for i,face in enumerate(idx):shells.setdefault(root(int(face[0])),[]).append(i)
carriage=max(shells.values(),key=lambda ids:tr[ids][:,:,1].max()-tr[ids][:,:,1].min())
# Rail is an intentional engagement; retain it in results but exclude ONLY its
# disconnected 12-triangle box shell from moving-carriage penetration rejection.
body=native['weapon_body'];bv,bi=np.unique(np.round(body.reshape(-1,3),4),axis=0,return_inverse=True);bi=bi.reshape(-1,3);par=list(range(len(bv)))
for face in bi:
    for i in face[1:]:par[root(int(i))]=root(int(face[0]))
bodygroups={}
for i,face in enumerate(bi):bodygroups.setdefault(root(int(face[0])),[]).append(i)
rail=min(bodygroups.values(),key=len);ck('only declared 12-triangle rail exempt',len(bodygroups)==2 and len(rail)==12,dict(shellTriangles=[len(x) for x in bodygroups.values()]))
others=np.concatenate([x for k,x in native.items() if k not in ('weapon_barrels','weapon_body','weapon_door_l','weapon_door_r')]+[np.delete(body,rail,axis=0)])
minbar=1e9;barbad=[];barposes=[]
for slide in np.linspace(0,99.83,201):
    moved=tr+np.array([slide,0,0]);gap,hits=clearance(moved,others);minbar=min(minbar,gap)
    if hits:barbad.append(dict(slideCm=float(slide),hits=hits[:2]))
    barposes.append(dict(slideCm=float(slide),clearanceCm=gap))
ck('barrel slide no wall crossing',not barbad,barbad[:3]);ck('barrel clearance between samples',minbar>99.83/400,dict(sampledMinCm=minbar,continuousLowerBoundCm=minbar-99.83/400))
motion.append(dict(id='weapon_barrels',travelCm=99.83,samples=201,minClearanceCm=minbar,continuousClearanceLowerBoundCm=minbar-99.83/400,exemption='original intentionally engaged slide rail only; not a free six-axis mechanism',intersections=barbad,poses=barposes))
left=native['weapon_door_l']-A['components']['weapon_door_l']['localTransform']['translationCm'];right=native['weapon_door_r']-A['components']['weapon_door_r']['localTransform']['translationCm']
leftmax=A['components']['weapon_door_l']['localTransform']['translationCm'][1]+float(np.linalg.norm(left[:,:,[1,2]],axis=-1).max());rightmin=A['components']['weapon_door_r']['localTransform']['translationCm'][1]-float(np.linalg.norm(right[:,:,[1,2]],axis=-1).max())
pairgap=rightmin-leftmax;ck('paired doors independent-angle separation',pairgap>0,dict(analyticMinimumGapCm=pairgap,method='disjoint Y intervals bounded by radius about each X hinge, valid for every pair of angles'))
doorz=max(float(native[k][:,:,2].max()) for k in ('weapon_door_l','weapon_door_r'));barrelz=float(native['weapon_barrels'][:,:,2].min());ck('barrel and both moving doors separated vertically',barrelz>doorz,dict(gapCm=barrelz-doorz,method='door upper Z decreases over 0-90 degrees; barrel slides in X only'))
markers=V.read(V.ART/'markers.json')['markers'];rayresults=[]
for n,m in markers.items():
    if n=='sensor_origin':continue
    for pose in (('closed',0),('deployed',99.83)) if n.startswith('muzzle') else (('fixed',0),):
        name,slide=pose;o=np.array(m['positionCm'])+[slide,0,0];d=np.array(m['forward']);obstacles=np.concatenate([x for k,x in native.items() if k!=m['component']]);ix,tt=V.ray(o,d,obstacles,2000)
        ck(n+' '+name+' outward ray clear',len(ix)==0,tt.tolist());rayresults.append(dict(name=n,pose=name,blockDistancesCm=tt.tolist()))
report=dict(task='MAIN221',checks=checks,passed=all(x['passed'] for x in checks),renderBufferMetrics=metrics,motion=motion,pairedDoorGapCm=pairgap,barrelDoorGapCm=barrelz-doorz,markerRays=rayresults,method='native reloaded render buffers; inclusive segment/triangle tests, vertex-face and edge-edge minimum distances; 0.5 degree / 0.49915 cm samples with half-step displacement clearance bound; no GPU',limitations=['No flight dynamics, ground clearance, combat balance or physical rotating-body sweep has been certified','Original intentional carriage/rail engagement remains; no claim of a manufactured mechanical fit','Native collision proposal is closed-pose coarse geometry, not per-part hit classification'])
V.write(V.OUT/'geometry-motion-review.json',report);V.guard();print(json.dumps(dict(checks=len(checks),failed=[x for x in checks if not x['passed']],motion=[{k:v for k,v in x.items() if k not in ('poses','intersections')} for x in motion]),ensure_ascii=False))
