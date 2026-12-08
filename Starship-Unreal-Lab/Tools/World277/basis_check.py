"""Compare Unreal's serialized render basis to authored FBX corner data, CPU only."""
from pathlib import Path
import sys,json,gzip,importlib.util,itertools,math
import numpy as np
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/MiningTrial277-20261031'
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-03-mining-surroundings-v1'
spec=importlib.util.spec_from_file_location('raw277',ART/'staging-p0/source/fbx_raw.py')
F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)
def read(p):return json.loads(p.read_text('utf-8-sig'))
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-30)
def angle(a,b):return np.degrees(np.arccos(np.clip(np.sum(unit(a)*unit(b),axis=1),-1,1)))
def load(p):
 with gzip.open(p,'rt',encoding='utf-8') as f:return json.load(f)

def one(row,native):
 top=F.parse_fbx(row['source']);objs=F.find(top,'Objects')[0][2]
 geo=F.find(objs,'Geometry');assert len(geo)==1
 geo=geo[0]
 model=F.find(objs,'Model');assert len(model)==1
 name=model[0][1][1].split(b'\x00')[0].decode()
 m=F.model_mesh(row['source'],name)
 raw=np.array(m['vertices'],dtype=np.float64)
 ids=np.array([i for tri in m['polygons'] for i in tri],dtype=np.int64)
 positions=(raw*np.array([100.,-100.,100.]))[ids]
 normals=np.array(next(iter(m['normals'].values())))*[1.,-1.,1.]
 tl=F._layer(geo,'LayerElementTangent','Tangents','TangentsIndex')
 tangents=np.array(next(iter(tl.values())))*[1.,-1.,1.]
 assert len(positions)==len(normals)==len(tangents)
 current=load(native/'buffers'/('create-'+row['name']+'.json.gz'))
 reopened=load(native/'buffers'/('reload-'+row['name']+'.json.gz'))
 stable=current==reopened
 vv=np.array(current['vertices']);nn=np.array(current['normals']);tt=np.array(current['tangents'])
 # Source remains float64. A 1 cm bin covers float32 quantization at 8 km;
 # neighbouring bins are searched and the nearest authored corner chosen.
 bins={}
 for i,key in enumerate(map(tuple,np.floor(positions).astype(np.int64))):bins.setdefault(key,[]).append(i)
 matched=[];position_errors=[];missing=[]
 offsets=list(itertools.product((-1,0,1),repeat=3))
 for j,v in enumerate(vv):
  key=tuple(np.floor(v).astype(np.int64));cand=bins.get(key,[])
  if not cand or np.min(np.linalg.norm(positions[cand]-v,axis=1))>.1:
   cand=[i for delta in offsets for i in bins.get(tuple(key[k]+delta[k] for k in range(3)),[])]
  if not cand:missing.append(j);matched.append(0);position_errors.append(float('inf'));continue
  dist=np.linalg.norm(positions[cand]-v,axis=1);d=float(np.min(dist))
  near=np.array(cand)[dist<=d+1e-6]
  # Multiple corners at the same position may carry different hard-edge/UV
  # bases. Require the normal AND tangent to match one identical corner.
  score=angle(normals[near],np.repeat(nn[j:j+1],len(near),axis=0))+angle(tangents[near],np.repeat(tt[j:j+1],len(near),axis=0))
  matched.append(int(near[np.argmin(score)]));position_errors.append(d)
 ix=np.array(matched);na=angle(nn,normals[ix]);ta=angle(tt,tangents[ix])
 zero=(np.linalg.norm(tangents[ix],axis=1)<1e-4)|(np.linalg.norm(tt,axis=1)<1e-4)
 result=dict(name=row['name'],vertices=len(vv),corners=len(ids),missing=len(missing),reopenIdentical=stable,
   maxPositionErrorCm=max(position_errors),maxNormalAngleDeg=float(na.max()),maxValidTangentAngleDeg=float(ta[~zero].max()),zeroTangentVertices=int(zero.sum()),
   p99NormalAngleDeg=float(np.quantile(na,.99)),p99TangentAngleDeg=float(np.quantile(ta,.99)),
   positionLimitCm=.1,basisLimitDeg=.02,sourceNormalAndTangentSameCorner=True)
 bad=np.where((na>.02)|(ta>.02))[0]
 result['badBasisFirst']=[dict(vertex=int(j),sourceCorner=int(ix[j]),sourceVertex=int(ids[ix[j]]),sourceTriangle=int(ix[j]//3),position=vv[j].tolist(),sourceNormal=normals[ix[j]].tolist(),nativeNormal=nn[j].tolist(),sourceTangent=tangents[ix[j]].tolist(),nativeTangent=tt[j].tolist(),normalAngle=float(na[j]),tangentAngle=None if zero[j] else float(ta[j]),reason='zero tangent; angle undefined' if zero[j] else 'basis mismatch') for j in bad[:8]]
 result['badBasisCount']=int(len(bad))
 result['passed']=bool(not missing and stable and result['maxPositionErrorCm']<=.1 and na.max()<=.02 and not zero.any() and ta.max()<=.02)
 return result

def main():
 s=read(OUT/'native-run.json');assert s['passed'] and s['inputsUnchanged'] and s['productionUnchanged']
 native=Path(s['evidence']);plan=read(native/'plan.json');results=[]
 for row in plan['files']:
  result=one(row,native);results.append(result);print(json.dumps(result),flush=True)
 report=dict(task='MAIN277',method='Actual native render buffers versus authored per-corner FBX, same-corner paired basis; second process reopen',meshes=results,passed=all(x['passed'] for x in results),gpu=False,installed=False)
 (native/'basis-comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
 assert report['passed']
if __name__=='__main__':main()
