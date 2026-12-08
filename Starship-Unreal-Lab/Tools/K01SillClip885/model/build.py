"""Fair the thickness of the lower exterior pressing over the measured legacy sill."""
from pathlib import Path
import json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from clearance import setup, prior, KEY, OUT

def smooth(a):
    a=np.clip(a,0.,1.)
    return a*a*(3.-2.*a)

def refit(v):
    p=v.copy()
    x,y,z=p.T.copy()
    # The legacy sill descends towards the nose. Blend the new draw depth
    # across the full pressing, including the rolled lip that returns inboard.
    centre=136.-.644*(x-865.)
    dz=z-centre
    inside=smooth((dz+24.)/12.)*smooth((24.-dz)/13.)
    length=smooth((x-835.)/52.)*smooth((938.-x)/20.)
    depth=length*inside*(2.34+1.62*smooth((x-883.)/25.))
    # Carry the tip forward round the jamb as the draw gains thickness.
    p[:,0]+=2.15*smooth((x-896.)/15.)*inside*length
    p[:,1]+=np.sign(y)*depth
    return p

def main():
    mesh,row,uv,F,S,mask,_,_=setup()
    fixed=prior.transform(F[mask],refit)
    delta=np.linalg.norm(F[mask,:,:3]-fixed[:,:,:3],axis=2)
    F[mask]=fixed
    mesh.faces=list(F)
    prior.io.HERE=HERE
    prior.io.ASSET=row['asset'].split('/Meshes/')[0]
    prior.io.ORIGINS[KEY]=np.asarray(row['pivotCm'])
    item=prior.io.register(KEY,mesh,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))
    assert item['triangles']==len(F)
    (HERE/'manifest.json').write_text(json.dumps({'parts':{KEY:item}},indent=2))
    (OUT/'mesh-change.json').write_text(json.dumps(dict(movedTriangles=int((delta.max(1)>.0001).sum()),totalTriangles=len(F),maxOffsetCm=float(delta.max())),indent=2))
if __name__=='__main__':main()
