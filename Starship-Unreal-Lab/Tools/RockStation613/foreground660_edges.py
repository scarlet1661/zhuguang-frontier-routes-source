"""Compare actual image contrast across the projected shared edges with the frozen FBX."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/'Tools/Outer561'))
from review import unpack
ev=lab/'Automation/Evidence'
out=ev/'Foreground660'
read=lambda path:json.loads(path.read_bytes())


def angle(a,b):
    return float(np.rad2deg(np.arccos(np.clip(a@b/(np.linalg.norm(a)*np.linalg.norm(b)),-1,1))))


def measure():
    source=read(out/'source.json')
    image=Image.open(source['photo']).convert('RGB')
    gray=np.asarray(image,dtype=float).mean(2)
    frozen=read(ev/'Rim621/admission.json')
    path=Path(frozen['fbx'])
    assert hashlib.sha256(path.read_bytes()).hexdigest()==frozen['fbxSHA']
    mesh=unpack(path)
    data=np.load(out/'near-faces.npz')
    faces=data['faces']
    offset=data['starts'][list(data['keys']).index('foundation574/rock00')]
    x0,x1,y0,y1=data['roi']
    edges={}
    for vertical in (True,False):
        a,b=(faces[:-1,:],faces[1:,:]) if vertical else (faces[:,:-1],faces[:,1:])
        yy,xx=np.where((a>=0)&(b>=0)&(a!=b))
        for y,x in zip(yy,xx):
            ids=tuple(sorted((int(a[y,x]-offset),int(b[y,x]-offset))))
            edges.setdefault(ids,[]).append((x0+x+(.5 if not vertical else 0),y0+y+(.5 if vertical else 0)))
    results=[]
    for (a,b),coords in edges.items():
        if len(coords)<24:
            continue
        # Use coordinates instead of control-point IDs; FBX may split a UV or normal seam.
        common=[(i,j) for i,pt in enumerate(mesh['tris'][a]) for j,other in enumerate(mesh['tris'][b]) if np.allclose(pt,other,atol=.001,rtol=0)]
        if len(common)!=2:
            continue
        xy=np.array(coords);center=xy.mean(0)
        axis=np.linalg.svd(xy-center,full_matrices=False)[2][0]
        along=(xy-center)@axis
        ends=center+np.array([[along.min()],[along.max()]])*axis
        perp=np.array([-axis[1],axis[0]])
        pa,pb=(np.rint(xy+sign*3*perp).astype(int) for sign in (-1,1))
        good=np.ones(len(xy),bool)
        for p in (pa,pb):
            good&=(p[:,0]>=x0)&(p[:,0]<x1)&(p[:,1]>=y0)&(p[:,1]<y1)
        pa,pb=pa[good],pb[good]
        fa,fb=(faces[p[:,1]-y0,p[:,0]-x0] for p in (pa,pb))
        good=((fa==a+offset)&(fb==b+offset))|((fa==b+offset)&(fb==a+offset))
        pa,pb=pa[good],pb[good]
        if len(pa)<20:
            continue
        diff=gray[pa[:,1],pa[:,0]]-gray[pb[:,1],pb[:,0]]
        normals=[np.cross(t[1]-t[0],t[2]-t[0]) for t in mesh['tris'][[a,b]]]
        results.append(dict(faces=[a,b],endsPx=np.round(ends,1).tolist(),lengthPx=round(float(np.ptp(along)),1),
            samples=len(pa),signedMedian=round(float(np.median(diff)),2),faceAngle=round(angle(*normals),3),
            cornerAngles=[round(angle(mesh['normals'][a,i],mesh['normals'][b,j]),3) for i,j in common],
            uvDelta=[(mesh['uv'][a,i]-mesh['uv'][b,j]).round(4).tolist() for i,j in common],
            slots=[mesh['names'][mesh['slots'][k]] for k in (a,b)]))
    results.sort(key=lambda r:r['lengthPx']*abs(r['signedMedian']),reverse=True)
    (out/'edges.json').write_text(json.dumps(dict(meshSHA=frozen['fbxSHA'],imageSHA=source['photoSHA'],edges=results),indent=2),encoding='utf8')
    annotated=image.copy();d=ImageDraw.Draw(annotated)
    for idx,row in enumerate(results[:3],1):
        ends=[tuple(v) for v in row['endsPx']]
        d.line(ends,fill=('#faba48','#74d3f4','#f88979')[idx-1],width=2)
        mid=tuple((np.array(ends).mean(0)+[4,-17]).astype(int))
        d.text(mid,str(idx),fill='white',stroke_width=2,stroke_fill='black')
    annotated.save(out/'near-edges.jpg',quality=95)
    print(json.dumps(results[:3]))


if __name__=='__main__':
    measure()
