"""Independent native buffer/FBX round-trip comparison; frozen files are read only."""
import sys,json,hashlib,shutil
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;OUT=LAB/'Automation/Evidence/Review381'
PKG=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-OPT-02-model-detail-v1/candidate-p1'
sys.path.insert(0,str(PKG/'source'));import fbx_raw as f
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2),'utf8')
mapping=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-REPLACE-MAP-20261106/replacement-map.json'
assert sha(mapping)=='1930a2528749c1b80681f5056fc6d2663d98aa973a29d765c34211ec9c4872bf'
refs={}
def walk(o):
 if isinstance(o,dict):
  if 'path' in o and 'sha256' in o:
   p=ROOT/o['path'];assert p.is_file(),str(p);assert sha(p)==o['sha256'],str(p);refs[o['path']]=o['sha256']
  for v in o.values():walk(v)
 elif isinstance(o,list):
  for v in o:walk(v)
walk(json.loads(mapping.read_bytes()))
write(OUT/'replacement-map-review.json',dict(passed=True,sha256=sha(mapping),references=refs))
asset=LAB/'Content/Wayfarer/Meshes/batch_010_part_01838.uasset'
assert sha(asset)=='ca6d3a4184c2db01356a6ff03aa91745e7721fe6fcb47bda4c9fbd9bd52abd91'
backup=OUT/'rollback'/asset.name;backup.parent.mkdir(exist_ok=True)
if not backup.exists():shutil.copy2(asset,backup)
assert sha(backup)==sha(asset)
src=f.model_mesh(PKG/'fbx/batch_010_part_01838.fbx','part_01838')
dst=f.model_mesh(OUT/'native/native-roundtrip.fbx','batch_010_part_01838')
native=json.loads((OUT/'native/reload.json').read_bytes())
sv=np.asarray(src['vertices'])[np.asarray(src['polygons'])]*[100,-100,100]
dv=np.asarray(dst['vertices'])[np.asarray(dst['polygons'])]*[1,-1,1]
nv=np.asarray(native['positions'])[np.asarray(native['indices']).reshape(-1,3)]
assert len(src['uvs'])==len(dst['uvs'])==2
def compare_positions(a,b):
 result=[];used=set();maxerr=0
 for tri in a:
  delta=np.max(np.min(np.linalg.norm(b[:,None,:,:]-tri[None,:,None,:],axis=-1),axis=-1),axis=-1)
  ix=int(np.argmin(delta));assert ix not in used;used.add(ix);maxerr=max(maxerr,float(delta[ix]));assert delta[ix]<.002
  order=[int(np.argmin(np.linalg.norm(b[ix]-v,axis=-1))) for v in tri]
  result.append((ix,order))
 return result,maxerr
align,poserr=compare_positions(sv,dv);_,buffererr=compare_positions(sv,nv)
uv_errors=[];uv_half_errors=[]
for a,b in zip(src['uvs'].values(),dst['uvs'].values()):
 a=np.asarray(a).reshape(-1,3,2);b=np.asarray(b).reshape(-1,3,2)
 uv_errors.append(max(float(np.max(np.abs(a[i]-b[j,order]))) for i,(j,order) in enumerate(align)))
 expected=a.copy();expected[:,:,0]=a[:,:,0].astype(np.float16).astype(float);expected[:,:,1]=1-(1-a[:,:,1]).astype(np.float16).astype(float)
 uv_half_errors.append(max(float(np.max(np.abs(expected[i]-b[j,order]))) for i,(j,order) in enumerate(align)))
assert max(uv_half_errors)<.000001
sn=np.asarray(next(iter(src['normals'].values()))).reshape(-1,3,3)*[1,-1,1]
dn=np.asarray(next(iter(dst['normals'].values()))).reshape(-1,3,3)*[1,-1,1]
normalerr=max(float(np.max(np.abs(sn[i]-dn[j,order]))) for i,(j,order) in enumerate(align))
angles=[]
for i,(j,order) in enumerate(align):
 a=sn[i];b=dn[j,order];angles.extend(np.degrees(np.arccos(np.clip(np.sum(a*b,axis=-1)/np.linalg.norm(a,axis=-1)/np.linalg.norm(b,axis=-1),-1,1))).tolist())
# Default native tangent basis is packed, unlike source FBX float normals.
assert normalerr<1/127 and max(angles)<.5
# Winding must remain consistent in UE handedness, independent of corner order.
cos=[]
for i,(j,_) in enumerate(align):
 a=np.cross(sv[i,1]-sv[i,0],sv[i,2]-sv[i,0]);b=np.cross(dv[j,1]-dv[j,0],dv[j,2]-dv[j,0]);cos.append(float(np.dot(a,b)/np.linalg.norm(a)/np.linalg.norm(b)))
assert min(cos)>.9999
write(OUT/'native-buffer-review.json',dict(passed=True,triangles=142,positionMaxCm=poserr,bufferPositionMaxCm=buffererr,uvChannels=2,uvMax=uv_errors,uvHalfPrecisionMax=uv_half_errors,normalMax=normalerr,normalAngleMaxDegrees=max(angles),windingCosMin=min(cos),rollback=dict(path=str(backup),sha256=sha(backup))))
print(json.dumps(dict(references=len(refs),positionMaxCm=poserr,uvMax=uv_errors,normalMax=normalerr)))
