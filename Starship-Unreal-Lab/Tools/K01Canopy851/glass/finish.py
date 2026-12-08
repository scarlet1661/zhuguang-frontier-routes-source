"""Fit a continuous optical normal field to each formed side pane in its mounted aperture."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from K01Boarding843.model import build as door
io=door.io

def finish():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE=HERE
    io.ASSET='/Game/Wayfarer'
    parts={}
    for n,side in [(1821,1),(1823,-1)]:
        k=f'batch_010_part_{n:05}'
        old,row,uv,_=door.load_mesh(HERE.parent/'model',k,np.zeros(3))
        triangles=np.array(old.faces)
        positions=triangles[:,:,:3]
        area=np.linalg.norm(np.cross(positions[:,1]-positions[:,0],positions[:,2]-positions[:,0]),axis=1)/2
        # Stratified area samples prevent the more finely chopped strip next
        # to the seal from biasing the fit. All original positions stay seated.
        samples=np.concatenate(
            [positions[:,i]*.60+positions[:,(i+1)%3]*.20+positions[:,(i+2)%3]*.20 for i in range(3)])
        weights=np.tile(area/3,3)
        normal=np.array([.62,.42*side,.66])
        cache={}
        for face in old.faces:
            for p in face:
                key=tuple(p[:3].round(5))
                if key not in cache:
                    d=samples-p[:3]
                    w=weights*np.exp(-np.sum(d*d,axis=1)/(2*34.**2))
                    d=d-np.average(d,axis=0,weights=w)
                    eig,vec=np.linalg.eigh((w[:,None]*d).T@d)
                    v=vec[:,0]
                    cache[key]=v*np.sign(v@normal)
                p[3:6]=cache[key]
        assert np.array_equal(np.asarray(old.faces)[:,:,:3],positions)
        io.ORIGINS[k]=np.zeros(3)
        parts[k]=io.register(k,old,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=[0,0,0]))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=parts),indent=2),encoding='utf8')

if __name__=='__main__':finish()
