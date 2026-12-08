"""Locate the work-deck edges in both actual approach views before reviewing the side-cut concept."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from drift_lamp_study import E, LAB, scene

OUT = E/'Counter716/rear-wall/forecourt-edges'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def distances(tri, start, directions):
    """Nearest positive hit on the two-sided visual rock, in metres along each unit ray."""
    a,b,c = tri.transpose(1,0,2)
    ab,ac = b-a,c-a
    results = []
    for origin,direction in zip(start,directions,strict=True):
        p = np.cross(direction,ac)
        det = (ab*p).sum(1)
        inv = np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-10)
        tv = origin-a
        u = (tv*p).sum(1)*inv
        q = np.cross(tv,ab)
        v = (q*direction).sum(1)*inv
        t = (q*ac).sum(1)*inv
        valid = (abs(det)>1e-10)&(u>=0)&(v>=0)&(u+v<=1)&(t>1e-6)
        results.append(t[valid].min(initial=np.inf))
    return np.array(results)


def review():
    OUT.mkdir(parents=True,exist_ok=True)
    visual = E/'Foreground660/SM_MineRock_Foreground.fbx'
    rock_sha = json.loads((E/'Foreground660/reopen.json').read_bytes())['fbxSHA']
    tri = scene.loadfbx(visual,rock_sha)
    assembly = json.loads((LAB/'Content/World428/Data/assembly.json').read_bytes())
    rows = {row['id']:row for row in assembly['pieces']}
    rock_row = rows['belt_mine/foundation574/rock00']
    assert rock_row['visualAsset']=='/Game/Inspection660/SM_MineRock_Foreground'
    assert rock_row['locationUeCm']==[0,0,0] and rock_row['scale']==1
    tri=tri @ np.array([rock_row[k+'AxisUe'] for k in 'xyz'])
    cams=scene.cameras()
    frames={name:Image.open(cam['image']).convert('RGB') for name,cam in cams.items()}
    originals=json.loads((E/'BinFold715/normal/shipping/720/captures.json').read_bytes())
    for name,cam in cams.items():
        assert sha(Path(cam['image']))==originals['images'][name+'.png']
    report=dict(rockSHA=rock_sha, sourceFrames={n:originals['images'][n+'.png'] for n in cams},decks={},
                scope='Station metres, +X facing deck edge only. Rays test visual mother rock; clear rays do not exclude equipment, the vessel or HUD.')
    with np.load(E/'Mouth620/bench/site.npz') as objects:
        for key in ('008','009'):
            deck=objects[key]
            row=rows['belt_mine/'+key]
            low,high=deck.min((0,1)),deck.max((0,1))
            assert np.allclose([low,high],np.array(row['boundsUeCm'])/100)
            # Sample the centre of each one-metre interval, avoiding corner/tangent ambiguity.
            y=np.arange(low[1]+.5,high[1],1.)
            top=np.column_stack((np.full_like(y,high[0]),y,np.full_like(y,high[2])))
            bottom=top.copy();bottom[:,2]=low[2]
            floor_start=top.copy();floor_start[:,2]=10
            floor=10-distances(tri,floor_start,np.tile([0,0,-1],(len(y),1)))
            assert np.isfinite(floor).all()
            record=dict(edgeX=float(high[0]),extentY=[float(low[1]),float(high[1])],topZ=float(high[2]),undersideZ=float(low[2]),
                        sampledFloorZRange=[float(floor.min()),float(floor.max())],views={})
            for name,cam in cams.items():
                def visible(points):
                    v=points-cam['eye']
                    length=np.linalg.norm(v,axis=1)
                    return distances(tri,np.broadcast_to(cam['eye'],points.shape),v/length[:,None])>=length-.01
                top_clear,bottom_clear=visible(top),visible(bottom)
                xy,_=scene.proj(cam,top)
                lower,_=scene.proj(cam,bottom)
                draw=ImageDraw.Draw(frames[name])
                for i in range(len(y)-1):
                    # Cyan means the full vertical edge clears mother rock, amber
                    # means only its top clears, red means rock is in front of both.
                    color=('#3ddacf' if bottom_clear[i] else '#ffc264') if top_clear[i] else '#ee5850'
                    draw.line([tuple(xy[i]),tuple(xy[i+1])],fill=color,width=2)
                mid=tuple(xy[len(y)//2])
                draw.text((mid[0]-10,mid[1]+8),key,fill='white',stroke_width=2,stroke_fill='black')
                record['views'][name]=dict(samples=len(y),topClear=int(top_clear.sum()),bothClear=int((bottom_clear&top_clear).sum()),
                    contiguousFullyClearY=[[float(y[i]-.5),float(y[j]+.5)] for group in
                        np.split(np.flatnonzero(bottom_clear&top_clear),np.where(np.diff(np.flatnonzero(bottom_clear&top_clear))>1)[0]+1)
                        if group.size for i,j in [(group[0],group[-1])]],
                    edgeThicknessPixels=round(float(np.median(abs(xy[:,1]-lower[:,1]))),2))
            report['decks'][key]=record
    for name,im in frames.items():im.save(OUT/(name+'.png'))
    (OUT/'edge-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(report['decks']))


if __name__=='__main__':
    review()
