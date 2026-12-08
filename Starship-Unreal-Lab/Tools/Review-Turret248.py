"""Fixed frozen GP010 CPU review and isolated native import preparation (MAIN248)."""
from pathlib import Path
import sys, os, json, math, hashlib, importlib.util, collections
sys.dont_write_bytecode=True
import numpy as np
ROOT=Path(__file__).resolve().parents[2];LAB=ROOT/'Starship-Unreal-Lab'
PKG=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/staging-p0'
OUT=LAB/'Automation/Evidence/Deliveries248-20261030'
def J(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def W(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf-8')
def mod(n,p):
    sp=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
F=mod('fbx248',PKG/'source/k01d_fbx.py')
sys.path.insert(0,str(PKG/'source'));import k01_ref as K, k01d_geom as G
ASM=J(PKG/'data/assembly.json');SITES=J(PKG/'data/sites.json');MK=J(PKG/'data/markers.json');COL=J(PKG/'data/collision-proposal.json')
CHECKS=[]
def ck(n,b,d=None):CHECKS.append(dict(name=n,passed=bool(b),detail=d))
def ry(deg):
    c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg));return np.array([[c,0,-s],[0,1,0],[s,0,c]])
def rz(deg):
    c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg));return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def hierarchy(yaw,arm,pitch):
    worlds={}
    for part in ASM['parts']:
        pid=part['partId'];par=part['parent'];R=rz(yaw) if pid=='yaw' else ry(arm) if pid=='arm' else ry(pitch) if pid=='carrier' else np.eye(3)
        t=np.array(part['translationCm'],float)
        if par:pr,pt=worlds[par];R,t=pr@R,pr@t+pt
        worlds[pid]=(R,t)
    return worlds
def stow(s,y,e):
    sm=lambda t:(max(0,min(1,t)))**2*(3-2*max(0,min(1,t)))
    return (y*(1-sm(s/.3)),0,e*(1-sm(s/.3))) if s<=.3 else (0,90*sm((s-.3)/.7),-90*sm((s-.3)/.7))
def main():
    before=J(OUT/'turret-hashes-before.json');assert all(sha(PKG/p)==h for p,h in before.items())
    rows=[];meshes={}
    for p in sorted((PKG/'fbx').glob('*.fbx')):
        m=F.component(p);pid=p.stem.removeprefix('SM_K01Def_');v=m['vertices']*[1,-1,1];t=m['triangles'];meshes[pid]=(v,t)
        edges=collections.Counter(tuple(sorted((int(a),int(b)))) for tri in t for a,b in zip(tri,np.roll(tri,-1)))
        areas=np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=1)/2
        ck(pid+' manifold and nondegenerate',all(n==2 for n in edges.values()) and areas.min()>1e-6,dict(triangles=len(t),minAreaCm2=float(areas.min())))
        ck(pid+' raw unit and axis',m['global']['UnitScaleFactor']==[1.0] and np.allclose(m['lcl']['Lcl Rotation'],[0,0,180]))
        rows.append(dict(id=pid,name=p.stem,file=p.name,sha256=sha(p),triangles=len(t),bounds=[v.min(0).tolist(),v.max(0).tolist()],materials=m['materials'],usedMaterials=sorted(set(m['triMaterial']))))
    ship=K.Ship(str(ROOT));ai=[i for i in range(len(ship.objects)) if ship.source_id(i)=='n01894'];ant=ship.cur[np.isin(ship.cur_ids,ai)]
    R,t=hierarchy(-67.5,0,-5)['barrels'];v,tr=meshes['barrels'];pos=v@R.T+t+SITES['T1']['originUeCm'];dist=G.soup(pos[tr],ant,30)
    ck('T1 critical antenna gap on actual FBX',dist['min'] is not None and abs(dist['min']-9.3)<.15,dist)
    # Dense local neighbourhood around reported closest pose, unrelated to author sample indices.
    best=(1e9,None)
    for y in np.arange(-70,-64.999,.25):
        for e in (-5,-4.5,-4):
            R,t=hierarchy(float(y),0,e)['barrels'];d=G.soup((v@R.T+t+SITES['T1']['originUeCm'])[tr],ant,30)
            if d['min'] is not None and d['min']<best[0]:best=(d['min'],[float(y),e])
    ck('T1 local dense antenna sampling no overlap',best[0]>0,dict(minimumCm=best[0],yawElevation=best[1],scope='sampled local neighbourhood, not whole firing arc'))
    # Coverage matters for a gameplay collision handoff; corners and edge/interior barycentric samples.
    cover={};bary=np.array([(i/8,j/8,1-(i+j)/8) for i in range(9) for j in range(9-i)])
    for site in ('T1','T2'):
        for pid in ('base','yaw','arm','carrier','barrels'):
            vv,tt=meshes[pid+'_'+site if pid=='base' else pid];pts=np.einsum('ki,tij->tkj',bary,vv[tt]).reshape(-1,3);inside=np.zeros(len(pts),bool)
            shapes=[s for s in COL['shapes'] if s['owner']==pid and s.get('site',site)==site]
            for s in shapes:
                if s['shape']=='box':
                    assert all(abs(x)<1e-8 for x in s['rotationDegrees'].values())
                    inside|=np.all(np.abs(pts-s['centreCm'])<=np.array(s['halfExtentCm'])+.001,axis=1)
                elif s['shape']=='capsule':
                    q=pts-s['centreCm'];axis=np.array(s['axisLocal']);along=np.clip(q@axis,-s['cylinderLengthCm']/2,s['cylinderLengthCm']/2)
                    inside|=np.linalg.norm(q-along[:,None]*axis,axis=1)<=s['radiusCm']+.001
                elif s['shape']=='convex':
                    cv=np.array(s['verticesCm']);n=len(cv)//2
                    assert len(cv)==2*n and np.allclose(cv[:n,:2],cv[n:,:2]) and np.ptp(cv[:n,2])==0 and np.ptp(cv[n:,2])==0
                    polygon=cv[:n,:2];edge=np.roll(polygon,-1,axis=0)-polygon;norm=np.stack([edge[:,1],-edge[:,0]],axis=1);norm/=np.linalg.norm(norm,axis=1)[:,None]
                    dot=np.sum(norm*polygon,axis=1);center=polygon.mean(0);sgn=np.where(norm@center-dot<=0,1,-1);norm*=sgn[:,None];dot*=sgn
                    assert np.all(polygon@norm.T-dot<=.001)
                    inside|=np.all(pts[:,:2]@norm.T-dot<=.001,axis=1)&(pts[:,2]>=cv[:,2].min()-.001)&(pts[:,2]<=cv[:,2].max()+.001)
                else:raise ValueError(s['shape'])
            miss=pts[~inside];cover[site+'/'+pid]=dict(samples=len(pts),uncovered=len(miss),uncoveredBoundsCm=[miss.min(0).tolist(),miss.max(0).tolist()] if len(miss) else None)
    poses=[dict(name='ready',yaw=0,arm=0,pitch=0),dict(name='stowed',yaw=0,arm=90,pitch=-90),dict(name='yaw-positive',yaw=60,arm=0,pitch=30),dict(name='antenna-critical',yaw=-67.5,arm=0,pitch=-5)]
    for s in [0,.15,.3,.5,.62,.2,1]:
        y,a,p=stow(s,45,30);poses.append(dict(name='S-'+str(s),yaw=y,arm=a,pitch=p))
    for pose in poses:
        pose['parts']={k:dict(rotationMatrix=r.tolist(),translationCm=t.tolist()) for k,(r,t) in hierarchy(pose['yaw'],pose['arm'],pose['pitch']).items()}
    # Independent coordinates vs author marker tables; exact normal sign convention is explicit FRotator.
    for site in ('T1','T2'):
        for mid,m in MK['markers'].items():
            if 'world' not in m:continue
            for pname,args in [('ready',(0,0,0)),('aim yaw +60 el +30',(60,0,30)),('stowed',(0,90,-90))]:
                R,t=hierarchy(*args)['barrels'];got=R@np.array(m['localPositionCm'])+t+SITES[site]['originUeCm'];d=R@np.array(m['localForward']);ex=m['world'][site][pname]
                err=max(float(np.max(np.abs(got-ex['positionUeCm']))),float(np.max(np.abs(d-ex['forwardUe']))))
                ck(site+'/'+mid+'/'+pname+' full hierarchy marker',err<.001,err)
    W('turret-native-plan.json',dict(task='MAIN248',meshes=rows,assembly=ASM,sites=SITES,markers=MK,collision=COL,poses=poses))
    W('turret-independent.json',dict(passed=all(c['passed'] for c in CHECKS),checks=CHECKS,collisionCoverage=cover,scope='CPU actual FBX; proposed collision coverage only, no game installation',pending=['native import/reload','actual mechanism sweep','D5 thermal and D7 structural meaning absent','GPU']))
    assert all(sha(PKG/p)==h for p,h in before.items())
    print(json.dumps(dict(checks=len(CHECKS),failed=[c for c in CHECKS if not c['passed']],collisionCoverage=cover),ensure_ascii=False),flush=True)
if __name__=='__main__':main()
