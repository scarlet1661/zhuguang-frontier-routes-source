"""Compare native corners to P0; triangulation diagonals remain importer-owned."""
import math,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p2-lift-support-r1'
E=LAB/'Automation/Evidence/Vessel457/carriage-native'
sys.path[:0]=[str(P.parent/'candidate-p1-mechanisms/source'),str(LAB/'Tools')]
import numpy as np
import fbx_raw as f
from Session370.capture import read,write
manifest=read(P/'manifest.json');rows={}
for name,item in manifest['fbx'].items():
    a=f.model_mesh(P/item['fbx'],name);b=f.model_mesh(E/'roundtrip'/f'{name}.fbx',name)
    assert len(a['uvs'])==len(b['uvs'])==2
    ap=np.asarray([a['vertices'][i] for poly in a['polygons'] for i in poly]);bp=np.asarray([b['vertices'][i] for poly in b['polygons'] for i in poly])
    an=np.asarray(next(iter(a['normals'].values())));bn=np.asarray(next(iter(b['normals'].values())))
    au=[np.asarray(x) for x in a['uvs'].values()];bu=[np.asarray(x) for x in b['uvs'].values()]
    for x in au:
        x[:,0]=x[:,0].astype(np.float16).astype(float);x[:,1]=1-(1-x[:,1]).astype(np.float16).astype(float)
    key=lambda p:tuple(round(float(v),3) for v in p)
    lookup={}
    for i,p in enumerate(ap):lookup.setdefault(key(p),[]).append(i)
    uv=[0.,0.];position=0.;angles=[];used=set()
    for j,p in enumerate(bp):
        candidates=lookup.get(key(p)) or np.flatnonzero(np.max(abs(ap-p),axis=1)<.002).tolist();assert candidates,(name,'native vertex absent from source',p)
        i=min(candidates,key=lambda i:sum(float(np.max(abs(au[k][i]-bu[k][j]))) for k in range(2))+float(np.linalg.norm(an[i]-bn[j])))
        used.add(key(ap[i]));position=max(position,float(np.max(abs(ap[i]-p))))
        for k in range(2):uv[k]=max(uv[k],float(np.max(abs(au[k][i]-bu[k][j]))))
        angles.append(float(np.degrees(np.arccos(np.clip(np.dot(an[i],bn[j])/np.linalg.norm(an[i])/np.linalg.norm(bn[j]),-1,1)))))
    assert used==set(lookup) and position<.002 and max(uv)<1e-6 and max(angles)<.5,(name,position,uv,max(angles))
    winding=1.;offset=0
    for poly in b['polygons']:
        pts=np.asarray([b['vertices'][i] for i in poly]);n=np.cross(pts[1]-pts[0],pts[2]-pts[0]);length=np.linalg.norm(n)
        assert length>1e-9,(name,'degenerate native triangle');n/=length
        winding=min(winding,float(min(np.dot(n,bn[j]) for j in range(offset,offset+len(poly)))));offset+=len(poly)
    assert winding>.25,(name,winding)
    rows[name]=dict(positionMaxCm=position,uvAfterNativeHalfPrecisionMax=uv,normalAngleMaxDegrees=max(angles),windingNormalCosMin=winding)
write(E/'geometry-review.json',dict(passed=True,parts=rows,uvChannels=2,
    scope='All exported native corners match source position, both UV layers and normal. All source positions represented. Separate native checks compare triangle counts and slot order.',
    maxPositionCm=max(x['positionMaxCm'] for x in rows.values()),maxNormalDegrees=max(x['normalAngleMaxDegrees'] for x in rows.values()),
    limitation='No mechanism animation, collision, player/robot/rover sweep or visual lighting acceptance.',installed=False,gpuVerified=False))
print(dict(parts=len(rows),maxPositionCm=max(x['positionMaxCm'] for x in rows.values()),maxNormalDegrees=max(x['normalAngleMaxDegrees'] for x in rows.values())))
