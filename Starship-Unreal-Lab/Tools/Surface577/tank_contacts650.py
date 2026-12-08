"""Check if the installed saddles would still meet each existing tank render LOD."""
import sys
import numpy as np
from diagnose import A, L, read, ref, write

sys.path.insert(0,str(A/'ART-WORLD-14-belt-environment-v1/source-material-rebuild-p0'))
import k6_fbxio as fbx


def tank_tris(path, row):
    obj=next(x for x in fbx.read(str(path))['top'] if x.name=='Objects')
    mesh=obj.one('Geometry')
    v=fbx.value(mesh.one('Vertices').props[0]).reshape(-1,3)[:,[1,0,2]]
    raw=fbx.value(mesh.one('PolygonVertexIndex').props[0])
    poly=np.split(np.where(raw<0,-raw-1,raw),np.flatnonzero(raw<0)[:-1]+1)
    faces=[[p[0],p[j],p[j+1]] for p in poly for j in range(1,len(p)-1)]
    axes=np.asarray([row['xAxisUe'],row['yAxisUe'],row['zAxisUe']])
    return (v[faces]@axes*row['scale']+row['locationUeCm'])/100


def sample(bearing, tris):
    # Each bearing cap has triangles (0,1,2) and (0,2,3), exactly as in the installed mesh.
    ids=[[0,1,2],[0,2,3]]
    weights=np.asarray([(i/32,j/32,(32-i-j)/32) for i in range(33) for j in range(33-i)])
    points=np.unique(np.round((weights@bearing[ids]).reshape(-1,3),9),axis=0)
    lo,hi=points[:,:2].min(0),points[:,:2].max(0)
    relevant=tris[np.all(tris[:,:,:2].max(1)>=lo,1)&np.all(tris[:,:,:2].min(1)<=hi,1)]
    a,b,c=relevant.transpose(1,0,2)
    e1,e2=b-a,c-a
    det=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]
    det[np.abs(det)<1e-10]=np.nan
    delta=points[:,None,:2]-a[:,:2]
    u=(delta[:,:,0]*e2[:,1]-delta[:,:,1]*e2[:,0])/det
    v=(e1[:,0]*delta[:,:,1]-e1[:,1]*delta[:,:,0])/det
    mask=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1.0000001)
    assert mask.any(1).all()
    lowest=np.where(mask,a[:,2]+u*e1[:,2]+v*e2[:,2],np.inf).min(1)
    return points[:,2]-lowest


def main():
    evidence=L/'Automation/Evidence'
    spec=read(evidence/'Tank647/feet/geometry.json')
    row=next(r for r in read(L/'Content/World428/Data/assembly.json')['pieces'] if r['id']=='outer_hub/reuse00')
    rows=[]
    for lod in (2,1,0):
        file=A/f'ART-WORLD-02-near-stations-v1/staging-p1/fbx/SM_W02_Meadow_Tanks_LOD{lod}.fbx'
        tris=tank_tris(file,row)
        if lod==2:
            with np.load(evidence/'Tank647/geometry/scene.npz') as old:
                assert np.allclose(tris,old['b_tris'][old['b_inst']==row['id']]/100)
        feet=[]
        for c in spec['contacts']:
            inset=sample(np.asarray(c['bearingSiteM']),tris)*100
            feet.append(dict(samples=len(inset),minInsetCm=round(float(inset.min()),2),maxInsetCm=round(float(inset.max()),2),
                             sampleGapCount=int((inset<0).sum())))
        rows.append(dict(lod=lod,source=ref(file),triangles=len(tris),bearings=feet))
    root=evidence/'Passage650'
    write(root/'tank-lod-contacts.json',dict(currentForcedLod=row['forcedLod'],rows=rows,
          scope='Sampled vertical difference across each installed support top, in station metres converted to cm. Positive = seated inside body, negative = local air gap. No LOD or material changed.'))
    for r in rows:
        fs=r['bearings'];print(r['lod'],r['triangles'],min(x['minInsetCm'] for x in fs),max(x['maxInsetCm'] for x in fs),sum(x['sampleGapCount'] for x in fs))


if __name__=='__main__':
    main()
