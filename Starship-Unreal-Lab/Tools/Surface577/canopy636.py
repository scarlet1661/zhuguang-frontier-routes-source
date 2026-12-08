"""Project the three installed canopy source meshes into recorded game cameras."""
import sys
from pathlib import Path
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from diagnose import L,E,read,ref,write,module,sha
sys.path.insert(0,str(L/'Tools/Foundation574'))
from check_views import xyz,ue_basis

out=E.parent/'Canopy636'
shots=E/'glass-probe/720'
bindings=read(E/'glass-roles-native/read.json')
meshes=read(E/'material-roles-native/inputs.json')['meshPins']
for path,expected in (bindings['sourceHashes']|meshes).items():
    assert sha(L/path)==expected
receipt=read(E/'glass-probe/review.json')
assert sha(shots/'phase-108.json')==receipt['receipt']['sha256']
samples=read(shots/'phase-108.json')['presentationMetrics']
manifest={p['id']:p for p in read(L/'SourceData/import-manifest.json')['parts']}
parser=module('canopy636_fbx',L.parent/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1/staging-p1/source/fbx_raw.py')
parser.parse_fbx=lru_cache(maxsize=1)(parser.parse_fbx)

def read_panes():
    panes=[]
    for pid in ('part_01821','part_01822','part_01823'):
        p=manifest[pid]
        src=L/'SourceData/FBX'/p['fbx']
        mesh=parser.model_mesh(src,pid)
        points=np.asarray(mesh['vertices'])*[100,-100,100]+p['origin']
        assert np.allclose(points.min(0),p['boundsMin'],rtol=0,atol=.02) and np.allclose(points.max(0),p['boundsMax'],rtol=0,atol=.02)
        binding,=[b for b in samples['glassBindings'] if b['mesh'].endswith(pid)]
        material,=[m for m in bindings['materials'] if m['instance']==binding['material']]
        assert mesh['materials']==p['slots'] and binding['overrides']==0
        paths=[L/'SourceData/Textures'/(material['textures'][k]['path'].rsplit('.',1)[1]+'.png') for k in ('_MainTex','_RoughnessMap')]
        triangles=points[np.asarray(mesh['polygons'])]
        uv=np.asarray(mesh['uvs']['UVMap']).reshape(triangles.shape[0],3,2)
        panes.append((pid,triangles,uv,*[np.asarray(Image.open(f)) for f in paths],dict(fbx=ref(src),textures=[ref(f) for f in paths])))
    return panes

def measure(s,panes):
    filename=s['file']
    path=shots/filename
    assert ref(path) in receipt['images']
    im=Image.open(path).convert('RGB')
    w,h=im.size
    axes=ue_basis(xyz(s['rotation']))
    eye=xyz(s['camera'])
    focal=w*.5/np.tan(np.deg2rad(s['fov']/2))
    y,x=np.mgrid[0:h,0:w]
    rays=axes[0]+(x[...,None]+.5-w/2)*axes[1]/focal-(y[...,None]+.5-h/2)*axes[2]/focal
    length=np.linalg.norm(rays,axis=2)
    depth=np.full((h,w),np.inf)
    layer_count=np.zeros((h,w),dtype=int)
    role=np.zeros((h,w),dtype=int)
    alpha,rough,angle=np.zeros((3,h,w))
    for j,(pid,tris,uvs,bc,rm,_) in enumerate(panes):
        pane=np.zeros((h,w),dtype=bool)
        for tri,uv in zip(tris,uvs,strict=True):
            a,b,c=tri
            ab=b-a;ac=c-a
            normal=np.cross(ab,ac);normal/=np.linalg.norm(normal)
            denom=rays@normal
            t=np.divide((a-eye)@normal,denom,out=np.full_like(denom,np.inf),where=np.abs(denom)>1e-9)
            # Solve intersected points in the two triangle axes.
            weights=(eye-a+t[...,None]*rays)@np.linalg.pinv(np.stack((ab,ac)))
            mask=(t>0)&(weights.min(axis=-1)>=0)&(weights.sum(axis=-1)<=1)
            pane|=mask
            take=mask&(t<depth)
            if not take.any():continue
            u,v=(uv[0]+weights[take]@(uv[1:]-uv[0])).T
            tx=np.floor((u%1)*bc.shape[1]).astype(int)
            ty=np.floor(((1-v)%1)*bc.shape[0]).astype(int)
            role[take]=j+1;depth[take]=t[take]
            alpha[take]=bc[ty,tx,3];rough[take]=rm[ty,tx,0]
            angle[take]=np.rad2deg(np.arccos(np.clip(np.abs(denom[take])/length[take],0,1)))
        layer_count+=pane
    view=np.asarray(im).copy()
    summaries={}
    for j,(pid,*_) in enumerate(panes):
        mask=role==j+1
        if not mask.any():continue
        summaries[pid]=dict(projectedPixels=int(mask.sum()),alphaP10P50P90=np.percentile(alpha[mask],[10,50,90]).tolist(),
            roughnessRedP10P50P90=np.percentile(rough[mask],[10,50,90]).tolist(),angleDegreesP10P50P90=np.percentile(angle[mask],[10,50,90]).round(1).tolist(),
            alphaAboveHalfPixels=int((mask&(alpha>127)).sum()))
    pane=role>0;edge=pane&(alpha>127)
    view[pane]=view[pane]*.65+np.array([50,170,200])*.35
    view[edge]=view[edge]*.26+np.array([255,142,30])*.74
    board=Image.new('RGB',(w,h+58),'#172229')
    board.paste(Image.fromarray(view),(0,58))
    ImageDraw.Draw(board).text((15,10),'舷窗源网格投影  /  青色：窗面　琥珀：贴图 Alpha > 0.5　含被船体遮挡部分',font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21),fill='white')
    board.save(out/(path.stem+'.jpg'),quality=94)
    return dict(original=ref(path),panes=summaries,multiPanePixels=int((layer_count>1).sum()))

if __name__=='__main__':
    out.mkdir(exist_ok=True)
    panes=read_panes()
    views={s['file']:measure(s,panes) for s in samples['samples'] if not s['candidate']}
    write(out/'projection.json',dict(views=views,sources={p[0]:p[-1] for p in panes},material=ref(E/'glass-roles-native/read.json'),
        scope='LOD0 source projection before occlusion and HUD; nearest source texel. Alpha and roughness samples describe inputs, not final shader lighting or perceived opacity.'))
    print(views)
