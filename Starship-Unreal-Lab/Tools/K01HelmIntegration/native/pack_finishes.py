"""Encode the source Cycles material swatches with mip-safe borders and tiled normals."""
from pathlib import Path
import json,sys
import numpy as np
from PIL import Image

out=Path(sys.argv[1]);tex=out/'textures'
records=json.loads((out/'material-plan.json').read_text(encoding='utf8'))
base=np.load(out/'base.npy');packed=np.load(out/'ormheight.npy')
def png(name,a):
    Image.fromarray(np.round(np.clip(a,0,1)*255).astype('uint8')).save(tex/name)
def srgb(a):
    return np.where(a<=.0031308,a*12.92,1.055*np.maximum(a,0)**(1/2.4)-.055)
normal=np.zeros_like(base);normal[:,:,2]=1
orm=np.zeros_like(base);orm[:,:,0]=1
for m in records.values():
    row,col=divmod(m['tile'],16);sl=np.s_[row*128:(row+1)*128,col*128:(col+1)*128]
    h=packed[sl][:,:,2];dy,dx=np.gradient(h)
    fac=m.get('bumpCm',0.)*128/8
    vec=np.stack((-dx*fac,-dy*fac,np.ones_like(dx)),axis=2)
    normal[sl]=vec/np.linalg.norm(vec,axis=2,keepdims=True)
    orm[sl][:,:,1]=np.clip(packed[sl][:,:,0],.025,1)
    orm[sl][:,:,2]=np.clip(packed[sl][:,:,1],0,1)
    # Border samples enlarge the tile instead of exposing a neighbour's material.
    for atlas in [base,normal,orm]:
        tile=atlas[sl];tile[:3]=tile[3];tile[-3:]=tile[-4];tile[:,:3]=tile[:,3:4];tile[:,-3:]=tile[:,-4:-3]
png('T_K01NativeCoating.png',srgb(base))
png('T_K01NativeORM.png',orm)
png('T_K01NativeNormal.png',normal*.5+.5)
