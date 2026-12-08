"""Independent OBJ versus native UE buffers; preserves frozen sources."""
from pathlib import Path
import json,sys,hashlib,collections,itertools
import numpy as np
class cKDTree:
    # Fixed-tolerance spatial buckets; no third-party package download.
    def __init__(self,p):
        self.p=np.asarray(p);self.grid={}
        for i,q in enumerate(np.floor(self.p/.01).astype(np.int64)):self.grid.setdefault(tuple(q),[]).append(i)
    def query(self,p):
        p=np.asarray(p);single=p.ndim==1;p=np.atleast_2d(p);ds=[];ids=[]
        for q in p:
            k=np.floor(q/.01).astype(np.int64);c=[]
            for d in itertools.product((-1,0,1),repeat=3):c.extend(self.grid.get(tuple(k+np.array(d)),[]))
            if not c:ds.append(float('inf'));ids.append(0);continue
            dist=np.linalg.norm(self.p[c]-q,axis=1);j=int(np.argmin(dist));ds.append(dist[j]);ids.append(c[j])
        return (ds[0],ids[0]) if single else (np.array(ds),np.array(ids))
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1];E=LAB/'Automation/Evidence/World269-20261031'
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p1'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def obj(p):
    v=[];f=[];names=[];mat=None
    for l in p.read_text().splitlines():
        a=l.split()
        if not a:continue
        if a[0]=='v':v.append([float(x) for x in a[1:4]])
        elif a[0]=='usemtl':mat=a[1]
        elif a[0]=='f':f.append([int(x.split('/')[0])-1 for x in a[1:]]);names.append(mat)
    return np.array(v),np.array(f),names
def main():
    run=read(E/'native-run.json');ev=Path(run['evidence']);plan=read(ART/'data/assembly.json')
    phases={ph:read(ev/(ph+'-result.json')) for ph in ('create','reload')}
    rows=[]
    materialrun=read(E/'materials-run.json');materialev=Path(materialrun['evidence'])
    mergedslots={c['name'].split(' all LOD')[0]:c['detail']['slots'] for c in read(materialev/'materials-create-result.json')['checks'] if ' all LOD named material binding' in c['name']}
    for u in plan['units']:
        for L in u['lods']:
            name=Path(L['fbx']).stem;s,f,mats=obj(ART/L['obj']);s=s[:,[1,0,2]]*100
            d=read(ev/('create-'+name+'-render.json'));v=np.array(d['verticesCm']);tri=np.array(d['triangles']).reshape(-1,3)
            # UE importer = raw(x,-y,z). Local yaw +90 = raw(y,x,z).
            w=v[:,[1,0,2]]*np.array([-1,1,1])+u['pivotUeCm']
            dist,ix=cKDTree(s).query(w);reverse=cKDTree(w).query(s)[0]
            canonical=lambda a:collections.Counter(tuple(sorted(map(int,t))) for t in a)
            # Coincident source points are canonicalized for section splits.
            _,canonical_id=np.unique(np.round(s,3),axis=0,return_inverse=True)
            topology=canonical(canonical_id[ix[tri]])==canonical(canonical_id[f])
            bytri={tuple(sorted(canonical_id[t])):m for t,m in zip(f,mats)}
            actualslots=next(r['slots'] for r in phases['create']['meshes'] if r['name']==name)
            cursor=0;matpass=True
            for sec in d['sections']:
                n=sec['triangles'];slot=actualslots[sec['slot']]
                matpass &= all(bytri.get(tuple(sorted(canonical_id[ix[t]])))==slot for t in tri[cursor:cursor+n]);cursor+=n
            witness=[]
            for q in u['axisWitnesses'] if L['lod']==0 else []:
                witness.append(float(cKDTree(w).query(q['ueCm'])[0]))
            reload=read(ev/('reload-'+name+'-render.json'))
            # Normals transformed through the same local rotation must face
            # outward. A reflected source triangle reverses its mathematical
            # cross product, hence the explicit minus below (UE handedness).
            sn=-np.cross(s[f[:,1]]-s[f[:,0]],s[f[:,2]]-s[f[:,0]]);sn/=np.linalg.norm(sn,axis=1)[:,None]
            normalbytri={tuple(sorted(canonical_id[t])):n for t,n in zip(f,sn)}
            expectedn=np.array([normalbytri[tuple(sorted(canonical_id[ix[t]]))] for t in tri])
            nn=np.array(d['normals'])[:,[1,0,2]]*np.array([-1,1,1]);avg=nn[tri].sum(axis=1);avg/=np.linalg.norm(avg,axis=1)[:,None]
            dots=np.sum(expectedn*avg,axis=1)
            merged=read(materialev/('create-'+u['unit']+'_ReadyLOD'+str(L['lod'])+'-render.json'))
            mv=np.array(merged['verticesCm']);mw=mv[:,[1,0,2]]*np.array([-1,1,1])+u['pivotUeCm'];md,mi=cKDTree(s).query(mw);mt=np.array(merged['triangles']).reshape(-1,3)
            mergedtop=canonical(canonical_id[mi[mt]])==canonical(canonical_id[f]);mergedmat=True;cursor=0
            for sec in merged['sections']:
                n=sec['triangles'];slot=mergedslots[u['unit']][sec['slot']]
                mergedmat &= all(bytri.get(tuple(sorted(canonical_id[mi[t]])))==slot for t in mt[cursor:cursor+n]);cursor+=n
            row=dict(name=name,positionMaxErrorCm=float(max(dist.max(),reverse.max())),topology=topology,semanticMaterial=bool(matpass),normalMinDot=float(dots.min()),normalsOutward=bool(np.all(dots>0)),mergedTopology=mergedtop,mergedSemanticMaterial=bool(mergedmat),mergedMaxErrorCm=float(md.max()),witnessMaxErrorCm=max(witness,default=0),reloadedIdentical=d==reload and merged==read(materialev/('reload-'+u['unit']+'_ReadyLOD'+str(L['lod'])+'-render.json')))
            row['passed']=bool(row['positionMaxErrorCm']<.01 and topology and matpass and row['witnessMaxErrorCm']<.01 and row['reloadedIdentical'] and row['normalsOutward'] and mergedtop and mergedmat and md.max()<.01);rows.append(row)
    out=dict(task='MAIN269',passed=all(r['passed'] for r in rows),meshCount=len(rows),meshes=rows,adaptation={'meshLocalYawDegrees':90,'pivotUeCm':'use directly, never rotate again','collision':'site axes to UE once; independent identity actor'},nativeRawAssertionFailures={ph:len([c for c in p['checks'] if not c['passed']]) for ph,p in phases.items()})
    (E/'native-independent.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf-8')
    print(json.dumps({k:v for k,v in out.items() if k!='meshes'},ensure_ascii=False))
    print('failed',json.dumps([r for r in rows if not r['passed']][:5],ensure_ascii=False))
if __name__=='__main__':main()
