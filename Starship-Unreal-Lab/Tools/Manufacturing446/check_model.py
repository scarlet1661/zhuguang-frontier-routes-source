"""Compare actual imported/exported triangles and both UV layers against frozen FBX."""
import sys,math
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-16-module-manufacturing-v1/candidate-preview-p0';E=LAB/'Automation/Evidence/Manufacturing446/model-native'
sys.path[:0]=[str(P/'source'),str(LAB/'Tools')]
import fbx_raw as f
import numpy as np
from Session370.capture import read,write
a=f.model_mesh(P/'fbx/SM_ColdChainComponent.fbx','SM_ColdChainComponent');b=f.model_mesh(E/'native-roundtrip.fbx','SM_ColdChainComponent')
assert len(a['uvs'])==len(b['uvs'])==2
assert sum(len(p)-2 for p in a['polygons'])==sum(len(p)-2 for p in b['polygons'])==1492
# Source contains quads/ngons. Native triangulation may choose another valid
# diagonal, so compare every corner's position, UV seam and normal together.
ap=np.asarray([a['vertices'][v] for p in a['polygons'] for v in p]);bp=np.asarray([b['vertices'][v] for p in b['polygons'] for v in p])
an=np.asarray(next(iter(a['normals'].values())));bn=np.asarray(next(iter(b['normals'].values())))
au=[np.asarray(x) for x in a['uvs'].values()];bu=[np.asarray(x) for x in b['uvs'].values()]
for x in au:
 x[:,0]=x[:,0].astype(np.float16).astype(float);x[:,1]=1-(1-x[:,1]).astype(np.float16).astype(float)
key=lambda p:tuple(round(float(v),3) for v in p)
lookup={}
for i,p in enumerate(ap):lookup.setdefault(key(p),[]).append(i)
uv=[0.,0.];position=0.;angles=[];used=set()
for j,p in enumerate(bp):
 candidates=lookup.get(key(p)) or np.flatnonzero(np.max(abs(ap-p),axis=1)<.002).tolist();assert candidates
 i=min(candidates,key=lambda i:sum(float(np.max(abs(au[k][i]-bu[k][j]))) for k in range(2))+float(np.linalg.norm(an[i]-bn[j])))
 used.add(key(ap[i]));position=max(position,float(np.max(abs(ap[i]-p))))
 for k in range(2):uv[k]=max(uv[k],float(np.max(abs(au[k][i]-bu[k][j]))))
 angles.append(float(np.degrees(np.arccos(np.clip(np.dot(an[i],bn[j])/np.linalg.norm(an[i])/np.linalg.norm(bn[j]),-1,1)))))
assert used==set(lookup) and position<.002 and max(uv)<1e-6 and max(angles)<.5,(position,uv,max(angles))
winding=1.;offset=0
for poly in b['polygons']:
 pts=np.asarray([b['vertices'][i] for i in poly]);n=np.cross(pts[1]-pts[0],pts[2]-pts[0]);n/=np.linalg.norm(n)
 winding=min(winding,float(min(np.dot(n,bn[j]) for j in range(offset,offset+len(poly)))));offset+=len(poly)
assert winding>.5,winding
write(E/'geometry-review.json',dict(passed=True,triangles=1492,positionMaxCm=position,windingNormalCosMin=winding,uvChannels=2,uvAfterHalfPrecisionMax=uv,normalAngleMaxDegrees=max(angles),orientation='Every native corner matches source position plus both UVs and normal; all source positions represented. Ngon triangulation diagonals are importer-owned.',warning='FBX lacks smoothing-group metadata. Explicit imported corner normals match within packed basis precision; no re-export requested for warning alone.',gpuVerified=False))
print('Native positions, handedness, winding, two UVs and explicit normals match.')
