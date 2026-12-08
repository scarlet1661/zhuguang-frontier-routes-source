"""Take up the old cabin return under the new port-side glazing opening, at all three LODs."""
import hashlib
import json
from pathlib import Path
import numpy as np
from K01Flush853.model.build import io,aperture as geom,canopy
from model import export_surface

def trim_upper_return():
    key='part_02241'
    folder=Path(__file__).resolve().parent
    original=geom.liner
    entry=next(p for p in json.loads((original/'data/replacement-map.json').read_bytes())['parts'] if p['id']==key)
    prior=json.loads((geom.LAB/'Automation/Evidence/Cabin608/native/reopen.json').read_bytes())[key]
    assert entry['candidate']['features'][0]['boxUeCm'][1][2]<186
    result=[]
    for lod in entry['candidate']['lods']:
        src=original/lod['fbx']
        assert hashlib.sha256(src.read_bytes()).hexdigest()==lod['sha256']
        raw=io.source.batch_models(src,{key})[key]
        before=io.read_surface(raw,100,np.zeros(3))
        mesh=io.Surface()
        for face,slot in zip(before.faces,before.slots):
            if face[:,2].max()<=186 or face[:,0].max()<=738:
                mesh.faces.append(face);mesh.slots.append(slot);continue
            cells=[face]
            for axis,z in [(0,738),(2,186),(2,222)]:
                cells=[p for c in cells for p in canopy.canopy.split(c,c[:,axis]-z) if p is not None]
            for c in cells:
                p=c.copy()
                # Move only the foremost edge ABOVE the existing service panel aft.
                # Its fold ends inside the metal land instead of emerging through the glass.
                weight=np.clip((p[:,2]-186.)/36.,0.,1.)
                length=np.maximum(0.,p[:,0]-738.)
                p[:,0]-=.58*length*weight
                for i,n in enumerate(c[:,3:6]):
                    jac=np.eye(3)
                    if c[i,0]>738:jac[0,0]-=.58*weight[i]
                    if 186<c[i,2]<222:jac[0,2]-=.58*length[i]/36.
                    v=np.linalg.solve(jac.T,n);p[i,3:6]=v/max(np.linalg.norm(v),1e-12)
                mesh.add(p,slot)
        index=lod['lod'];path=folder/(key+('' if index==0 else '_LOD'+str(index))+'.fbx')
        row=export_surface(key,mesh,np.zeros(3),list(raw['slots']),list(raw['UV']),path)
        xyz=np.asarray(mesh.faces)[:,:,:3].reshape(-1,3)
        witnesses=[xyz[np.argmax(xyz@d)].round(5).tolist() for d in [(-1,.2,.1),(.1,-1,.2),(.8,-.2,.6)]]
        row.update(fbx=path.name,baseSha256=lod['sha256'],sectionTriangles={'mat_0229':row['triangles']},
                   orientationWitnessesLocalCm=witnesses)
        result.append(row)
    row=result[0].copy()
    row.update(part=key,asset='/Game/Wayfarer/Inspection608/Liner/'+key,uvChannels=2,sourcePivotCm=[0,0,0],
               pivotCm=[0,0,0],pivot=[0,0,0],slotAssets={'mat_0229':entry['current']['materials'][0]},
               extraLods=result[1:],screenSizes=prior['screenSizes'])
    return row

