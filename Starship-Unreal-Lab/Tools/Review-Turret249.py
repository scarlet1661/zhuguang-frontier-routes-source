"""Independent exact-support-plane coverage of the frozen collision supplement."""
from pathlib import Path
import sys,json,hashlib,importlib.util,itertools
sys.dont_write_bytecode=True
import numpy as np
ROOT=Path(__file__).resolve().parents[2];LAB=ROOT/'Starship-Unreal-Lab';OUT=LAB/'Automation/Evidence/Turret249-20261030'
PKG=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/staging-p0-collision-fix'
sp=importlib.util.spec_from_file_location('m248',LAB/'Tools/Review-Turret248.py');M=importlib.util.module_from_spec(sp);sp.loader.exec_module(M)
def J(p):return json.loads(p.read_text('utf-8-sig'))
def W(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf-8')
def planes(v):
    # All supporting triples, no randomized joggle and no outward plane padding.
    v=np.unique(np.array(v,float),axis=0);ijk=np.array(list(itertools.combinations(range(len(v)),3)))
    n=np.cross(v[ijk[:,1]]-v[ijk[:,0]],v[ijk[:,2]]-v[ijk[:,0]]);length=np.linalg.norm(n,axis=1);ok=length>1e-8
    ijk=ijk[ok];n=n[ok]/length[ok,None];d=np.sum(n*v[ijk[:,0]],axis=1)
    maximum=(v@n.T-d).max(0);minimum=(v@n.T-d).min(0)
    flip=minimum>=-1e-7;keep=(maximum<=1e-7)|flip;n=n[keep];d=d[keep];flip=flip[keep];n[flip]*=-1;d[flip]*=-1
    p=np.unique(np.round(np.column_stack([n,d]),7),axis=0);n=p[:,:3];d=p[:,3]
    assert len(p)>=4 and np.max(v@n.T-d)<2e-5
    extreme=[]
    for i,x in enumerate(v):
        if np.linalg.matrix_rank(n[np.abs(n@x-d)<2e-5],tol=1e-5)>=3:extreme.append(i)
    return n,d,v[extreme]

def main():
    before=J(OUT/'package-before.json');assert before=={x.relative_to(PKG).as_posix():M.sha(x) for x in PKG.rglob('*') if x.is_file()}
    c=J(PKG/'data/collision-proposal.json');shapes=[]
    for s in c['shapes']:
        v=np.array(s['verticesCm']) if s['shape']=='convex' else np.array(list(itertools.product(*zip(np.array(s['centreCm'])-s['halfExtentCm'],np.array(s['centreCm'])+s['halfExtentCm']))))
        if s['shape']=='box':assert all(abs(t)<1e-8 for t in s['rotationDegrees'].values())
        n,d,ext=planes(v);shapes.append(dict(**s,exactPlanes=np.column_stack([n,d]).tolist(),extremeVerticesCm=ext.tolist(),rawVertices=len(v),extremeVertices=len(ext)))
    meshes={}
    for p in (M.PKG/'fbx').glob('*.fbx'):
        a=M.F.component(p);meshes[p.stem.removeprefix('SM_K01Def_')]=(a['vertices']*[1,-1,1],a['triangles'])
    bary=np.array([(i/8,j/8,1-(i+j)/8) for i in range(9) for j in range(9-i)])
    rows=[];owner_points={}
    for site in ('T1','T2'):
        for pid in ('base','yaw','arm','carrier','barrels'):
            key=pid+'_'+site if pid=='base' else pid;v,t=meshes[key];points=np.einsum('ki,tij->tkj',bary,v[t]).reshape(-1,3);inside=np.zeros(len(points),bool)
            for s in shapes:
                if s['owner']!=pid or s.get('site',site)!=site:continue
                pl=np.array(s['exactPlanes']);inside|=np.all(points@pl[:,:3].T-pl[:,3]<=.001,axis=1)
            rows.append(dict(site=site,owner=pid,samples=len(points),uncovered=int((~inside).sum())))
            owner_points[key]=np.unique(np.round(np.vstack([v,v[t].mean(1)]),5),axis=0).tolist()
    budgets={site:dict(shapes=sum(s.get('site',site)==site for s in shapes),maxExtremeVertices=max(s['extremeVertices'] for s in shapes if s.get('site',site)==site)) for site in ('T1','T2')}
    negative=[]
    for s in shapes:
        if s['owner']=='barrels':
            p=np.array(s['exactPlanes']);q=np.array(s['extremeVerticesCm']);outside=q.mean(0);outside[0]=q[:,0].max()+1
            negative.append(dict(shape=s['id'],outsideRejected=bool(np.any(p[:,:3]@outside-p[:,3]>.001))))
    result=dict(task='MAIN249',passed=all(x['uncovered']==0 for x in rows),method='Independent deterministic support planes from original FBX, no joggle/padding; vertices and 45 barycentric points per triangle',coverage=rows,budgets=budgets,
        shapes=[{k:s[k] for k in ('id','owner','rawVertices','extremeVertices')} for s in shapes],negative=negative,
        contractInterpretation='T2 is selected candidate and must meet 24 shapes/64 actual convex extreme vertices. T1 is retained comparison only; not accepted for installation under this budget.')
    W('independent.json',result);assert result['passed'] and all(x['outsideRejected'] for x in negative)
    plan=J(LAB/'Automation/Evidence/Deliveries248-20261030/turret-native-plan.json');plan.update(task='MAIN249',collision=c,shapes=shapes,ownerPoints=owner_points)
    W('native-plan.json',plan)
    print(json.dumps(dict(passed=result['passed'],budgets=budgets,maxRaw=max(s['rawVertices'] for s in shapes)),ensure_ascii=False))
if __name__=='__main__':main()
