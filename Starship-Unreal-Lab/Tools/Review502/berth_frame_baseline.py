"""Register the hall-side opening and its retained collision aperture on MAIN716 photographs."""
from pathlib import Path
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from counter_reach import read, sha, unit, xyz, lab, evidence

sys.path.insert(0,str(lab/'Tools/Outer561'))
from review import unpack

art=lab.parent/'Starship-Interior/artifacts/gameplay-art'
family=art/'ART-WORLD-06-industrial-port-v1'
out=evidence/'Counter716/berth-door'
wall_root='ART-WORLD-05-station-interior-v1/staging-p0/fbx'

def main():
    out.mkdir(exist_ok=True)
    scene=read(lab/'Content/Industrial495/Data/assembly.json')
    rows={r['id'].split('/')[-1]:r for r in scene['pieces']}
    bounds={r['id']:r for r in scene['contacts']}
    inputs={}
    tris=[]
    ids=[]
    for key,fbx,digest in [
        ('004',art/wall_root/'SM_W05_Spine_Walls.fbx',rows['004']['sourceSha256']),
        ('005',art/wall_root/'SM_W05_Ceiling_Spine.fbx',rows['005']['sourceSha256']),
        ('006',family/'candidate-hall-material-p0/fbx/SM_W06I_HallWalls.fbx',
         read(family/'candidate-hall-material-p0/data/bindings.json')['pieces']['SM_W06I_HallWalls']['sha256'])
    ]:
        assert sha(fbx)==digest
        row=rows[key]
        assert [row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')]==np.eye(3).tolist()
        part=unpack(fbx)['tris'][:,:,[1,0,2]]+row['locationUeCm']
        inputs[key]=dict(asset=row['asset'],sourceSHA256=digest)
        tris.extend(part)
        ids.extend([key]*len(part))
    tri=np.array(tris)
    left,right=[bounds['W05_'+key] for key in ('010','011')]
    x0,x1=left['max'][0],right['min'][0]
    floor=bounds['W05_001']['max'][2]
    lintel=bounds['W05_017']
    soffit=bounds[rows['005']['id']]['min'][2]
    end=left['max'][1]
    assert (x0,x1,floor,lintel['min'][2],soffit,end)==(-200,200,-165,136,135.5,9903)
    data=dict(inputs=inputs,contacts={'sideEndY':end,'sideX':[x0,x1],'floorZ':floor,
        'lintelFromToY':[lintel['min'][1],lintel['max'][1]],'lintelBaseZ':lintel['min'][2],
        'corridorCeilingZ':soffit},views={})
    for height in (720,1080):
        folder=evidence/'Counter716/normal/shipping'/str(height)
        receipt=read(folder/'captures.json')
        filename='industrial-hall-berth.png'
        photo=folder/filename
        assert sha(photo)==receipt['images'][filename]
        sample=next(s for s in receipt['samples'] if s['file']==filename)
        assert sample['fixedObserver']
        eye,aim=xyz(sample['eye']),xyz(sample['target'])
        offset=eye[2]-5
        eye[2]-=offset
        aim[2]-=offset
        fwd=unit(aim-eye)
        side=unit(np.cross([0,0,1],fwd))
        up=np.cross(fwd,side)
        im=Image.open(photo).convert('RGB')
        w,h=im.size
        focal=w/2/math.tan(math.radians(38))
        def pixel(point):
            ray=np.asarray(point)-eye
            return (w/2+focal*(ray@side)/(ray@fwd),h/2-focal*(ray@up)/(ray@fwd))
        def sample_line(xs,ys):
            rays=fwd+(xs[:,None]+.5-w/2)*side/focal-(ys[:,None]+.5-h/2)*up/focal
            dist=np.full(len(xs),np.inf)
            tags=np.full(len(xs),'',dtype=object)
            for owner,(a,b,c) in zip(ids,tri):
                ab,ac=b-a,c-a
                cross=np.cross(rays,ac)
                det=cross@ab
                ok=abs(det)>1e-7
                det=np.where(ok,det,1.)
                u=(cross@(eye-a))/det
                q=np.cross(eye-a,ab)
                v=(rays@q)/det
                t=float(ac@q)/det
                ok&=(u>=0)&(v>=0)&(u+v<=1)&(t>0)&(t<dist)
                if not ok.any():continue
                dist[ok]=t[ok]
                axis='XYZ'[int(np.argmax(abs(np.cross(ab,ac))))]
                tags[ok]=owner+axis
            luma=np.asarray(im.convert('L'))[ys,xs]
            runs=[]
            for group in np.split(np.arange(len(xs)),np.flatnonzero(tags[1:]!=tags[:-1])+1):
                i,j=group[[0,-1]]
                runs.append(dict(surface=tags[i],start=[int(xs[i]),int(ys[i])],end=[int(xs[j]),int(ys[j])],
                    pixels=len(group),medianLuma8=int(np.median(luma[group]))))
            return runs
        s=h/720
        xs=np.arange(round(414*s),round(839*s))
        ys=np.full_like(xs,round(405*s))
        across=sample_line(xs,ys)
        ys=np.arange(round(283*s),round(345*s))
        above=sample_line(np.full_like(ys,round(640*s)),ys)
        ends=[r for r in across if r['surface']=='004Y']
        assert len(ends)==2 and all(r['pixels']>5 for r in ends)
        data['views'][str(h)]=dict(photoSHA256=sha(photo),across=across,head=above)
        draw=ImageDraw.Draw(im)
        font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',round(17*s))
        def label(point,caption,color):
            x,y=point
            draw.text((x,y),caption,font=font,fill=color,stroke_width=2,stroke_fill='#18212a')
        for run in ends:
            a,b=run['start'],run['end']
            draw.line([tuple(a),tuple(b)],fill='#51e4c3',width=round(4*s))
            label((a[0]-30*s,a[1]+12*s),f"004 · {run['pixels']} px",'#51e4c3')
        line=[pixel([x,lintel['max'][1],lintel['min'][2]]) for x in (x0,x1)]
        draw.line(line,fill='#ffa65b',width=round(2*s))
        label((line[0][0]+45*s,line[0][1]-33*s),'门楣碰撞下沿 · Z 136 cm','#ffa65b')
        label((24*s,58*s),'MAIN716 实拍定位 · 青线为近门墙端截面','#ffffff')
        im.save(out/f'berth-frame-{h}.png')
    from json import dumps
    (out/'registration.json').write_bytes(dumps(data,ensure_ascii=False,indent=2).encode())
    for k,v in data['views'].items():print(k,v['across'],v['head'])

if __name__=='__main__':
    main()
