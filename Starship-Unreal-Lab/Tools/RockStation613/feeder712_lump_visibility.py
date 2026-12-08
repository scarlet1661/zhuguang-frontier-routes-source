"""Measure a visible stone against the same pixels when all four recorded slots were elsewhere."""
import json
import sys
import warnings
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image
from feeder712_fall_review import LAB, LUMA, capture, projector

batch=LAB/'Automation/Evidence/Feeder711/uv/splash/batch'


def review(height):
    folder=batch/'client712'/str(height)
    read=lambda p:json.loads(p.read_bytes())
    rows=read(folder/'phase-108.json')['presentationMetrics']['samples']
    rows=[r for r in rows if 'feederStream' in r]
    frames,size=capture(folder,'rotor-*.png')
    project=projector(frames[0],size)
    stones=read(batch/'import/import-table.json')['stones']
    ballistics=read(batch/'ore-local.json')
    assert len(rows)==len(frames)==48
    times=np.array([r['streamSimSeconds'] for r in rows])
    np.testing.assert_allclose(np.diff(times),1/30,rtol=0,atol=1e-5)
    lip=np.asarray(ballistics['trajectory']['lipUeCm'])
    lip_px=project(lip/100)[0]
    scale=height/720
    origin=np.floor(lip_px-[18*scale,12*scale]).astype(int)
    width,h=round(60*scale),round(52*scale)
    ys,xs=np.indices((h,width))
    xs,ys=xs+.5,ys+.5
    rgb=[]; occupied=[]; observed=[]
    for idx,(r,f) in enumerate(zip(rows,frames,strict=True)):
        assert Path(f['file']).name==r['file'] and r['feederStream']['simTimeSec']==times[idx]
        assert r['fixedAsset'].endswith('SM_Feeder_FixedGuard.SM_Feeder_FixedGuard')
        slots=r['feederStream']['slots']
        assert len(slots)==4 and sum(s['visible'] for s in slots)==r['feederStream']['visibleCount']
        with Image.open(f['file']) as im:
            rgb.append(np.asarray(im.convert('RGB').crop((*origin,*(origin+[width,h])))))
        active=np.zeros((h,width),bool)
        for s in slots:
            if not s['visible']:continue
            i=s['lumpId']; centre=np.array(s['centerUeCm'])
            low,high=stones[i]['localBoundsCm']
            corners=np.array(list(product(*zip(low,high))))
            box=project((centre+corners)/100)-origin
            # Exclude the whole projected bounds plus an antialiasing pixel from empty samples.
            x0,y0=box.min(0)-1; x1,y1=box.max(0)+1
            active|=(xs>=x0)&(xs<=x1)&(ys>=y0)&(ys<=y1)
            z0=ballistics['lumps'][i]['startUeCm'][2]
            age=np.sqrt(max(0,2*(z0-centre[2])/ballistics['trajectory']['gravityCmPerSec2']))
            x,y=project(centre[None,:]/100)[0]-origin
            observed.append((idx,i,float(age),x,y))
        occupied.append(active)
    values=np.array(rgb)@LUMA
    empty=np.where(np.array(occupied),np.nan,values)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',RuntimeWarning)
        background=np.nanmedian(empty,axis=0)
    # Require at least three independently observed clear frames per sampled pixel.
    background[np.isfinite(empty).sum(0)<3]=np.nan
    comparisons=[]
    for idx,i,age,x,y in observed:
        mask=(xs-x)**2+(ys-y)**2 <= max(1.,scale)**2
        d=(values[idx]-background)[mask]
        if not np.isfinite(d).any():continue
        comparisons.append(dict(frame=idx,id=i,age=round(age,4),medianAbsoluteGreyChange=round(float(np.nanmedian(abs(d))),2)))
    tracks={}
    for i in {s['id'] for s in comparisons}:
        path=[s for s in comparisons if s['id']==i]
        upper=[s for s in path if s['age']<=.30]
        lower=[s for s in path if .60<=s['age']<=.82]
        if upper and lower:
            tracks[str(i)]={k:round(float(np.median([s['medianAbsoluteGreyChange'] for s in part])),2)
                            for k,part in [('upperMedian',upper),('lowerMedian',lower)]}
    durations=[round((i+1)*1000/30)-round(i*1000/30) for i in range(len(rgb))]
    clip=[Image.fromarray(a) for a in rgb]
    clip[0].save(folder/'fall-native.webp',save_all=True,append_images=clip[1:],duration=durations,loop=0,lossless=True)
    result=dict(height=height,frames=len(rows),nativeCrop=[*origin.tolist(),width,h],dt=float(np.median(np.diff(times))),
                greyChangeComparedWithEmpty=tracks,observations=comparisons)
    (folder/'lump-visibility.json').write_text(json.dumps(result,indent=1),'utf8')
    print(tracks)


if __name__=='__main__':review(int(sys.argv[1]))
