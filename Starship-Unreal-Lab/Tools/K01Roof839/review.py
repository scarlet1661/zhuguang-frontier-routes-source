"""Pair ordinary-client photographs with their original camera, exposure and mounted FBX."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Nozzle832 import review as photo

BASE = photo.EVIDENCE/'K01Service838/shipping/after'
CASE = photo.EVIDENCE/'K01Roof839'
OUT = CASE/'review'
HIGH = 'roof-service.png'
BOARDING_ROOF = (703,389,1313,502)
STERN_ROOF = (476,322,1240,565)
LABELS = ['改前 · MAIN838 实拍','改后 · MAIN839 实拍']


def boarding_read(before, after, hull_hash):
    projection = photo.read(OUT/'boarding-groups.json')
    assert projection['fbxSHA256'] == hull_hash
    with np.load(OUT/'boarding-groups.npz') as raster:
        mask, (x,y), groups = raster['mask'], raster['origin'], raster['names'].tolist()
    w,h = mask.shape[::-1]
    old,new = [np.asarray(frame.crop((x,y,x+w,y+h)).convert('L')) for frame in (before,after)]
    crown = mask == groups.index('starboard 08 continuous hem, edge brake and crown')
    measured = {}
    for i,name in enumerate(groups):
        selected = mask == i
        if not selected.any():
            continue
        info = dict(firstHitPixels=int(selected.sum()),oldMedianAtSamePixels=float(np.median(old[selected])),
                    finalMedian=float(np.median(new[selected])))
        if 'recessed latch' in name:
            yy,xx = np.where(selected)
            nearby = np.zeros_like(crown)
            nearby[max(0,yy.min()-4):yy.max()+5,max(0,xx.min()-5):xx.max()+6] = True
            info['nearbyCoverMedian'] = float(np.median(new[nearby & crown]))
            info['latchDarkQuartile'] = float(np.percentile(new[selected],25))
        measured[name] = info
    return measured


def raster_pair(baseline, updated, name, height):
    a,cam,src = photo.shipping(baseline,name)
    b,current,dst = photo.shipping(updated,name)
    assert cam==current and a.size==b.size==(height*16//9,height)
    bbox = BOARDING_ROOF if name==photo.SIDE else STERN_ROOF if name==photo.REAR else (0,200,1630,904)
    bbox = tuple(round(v*height/1080) for v in bbox)
    delta = np.max(np.abs(np.asarray(a.crop(bbox),dtype=np.int16)-
                          np.asarray(b.crop(bbox),dtype=np.int16)),axis=2)
    return a,b,dict(before=src,after=dst,camera=cam,roofCrop=bbox,
                    cropPixelsOver12=int(np.sum(delta>12)))


def grey_board():
    photos = [(axis+' · '+state,photo.picture(OUT/f'{v}-{s}.png')) for v,axis in
              [('boarding','登船侧俯斜'),('roof','尾斜俯视')] for s,state in [('assembly','装配灰模'),('parts','改件灰模')]]
    photo.OUT = OUT
    photo.board('grey.jpg',photos,585,324,2)


def main():
    photo.OUT = OUT
    manifest = photo.read(HERE/'model/manifest.json')['parts']
    src = {k:photo.sha(HERE/'model'/row['fbx']) for k,row in manifest.items()}
    assert src == photo.read(OUT/'clay.json')
    playable = photo.read(CASE/'playable.json')
    assert photo.sha(photo.REF)=='05ca4769ea0d7b1f1ff4948447e1f37ceb545d2ce36933ca4ded3eeeb4810f56'
    design = photo.picture(photo.REF).resize((1920,1080),Image.Resampling.LANCZOS)
    facts = {}
    high_before = photo.read(CASE/'shipping/before/1080/inputs.json')
    for height in (720,1080):
        after = CASE/'shipping/after'/str(height)
        pins = photo.read(after/'inputs.json')
        baseline = photo.read(BASE/str(height)/'inputs.json')
        assert high_before['mountedSHA256'] == baseline['mountedSHA256']
        assert pins['seedSHA256'] == high_before['seedSHA256'] == baseline['seedSHA256']
        overlay = photo.read(CASE/'assets'/pins['assetRecipe']/'overlay.json')
        assert {k:r['fbxSHA256'] for k,r in overlay['parts'].items()} == src
        assert pins['mountedSHA256'] == overlay['mountedSHA256'] == playable['bundleSha256']
        for frame in (photo.SIDE,photo.REAR,HIGH) if height==1080 else (photo.SIDE,photo.REAR):
            before = CASE/'shipping/before'/str(height) if frame==HIGH else BASE/str(height)
            a,b,record = raster_pair(before,after,frame,height)
            facts[f'{height}/{frame}']=record
            if height!=1080:
                continue
            if frame==photo.SIDE:
                record['visibleRoofGroups'] = boarding_read(a,b,src['part_02484'])
                photo.board('reference.jpg',[(title,im.crop(BOARDING_ROOF)) for title,im in
                            zip(['选定原图 · 设计参考',*LABELS],[design,a,b])],910,169,1)
                photo.board('boarding.jpg',[(s,im.crop(photo.SIDE_ALL)) for s,im in zip(LABELS,[a,b])],
                            980,332,1)
            elif frame==photo.REAR:
                photo.board('stern.jpg',[(s,im.crop((323,310,1370,840))) for s,im in zip(LABELS,[a,b])],
                            700,355,2)
            else:
                photo.board('roof-close.jpg',[(s,im.crop(record['roofCrop'])) for s,im in zip(LABELS,[a,b])],
                            1060,457,1)
    grey_board()
    summary = dict(base='MAIN838',candidate='MAIN839',matchingCameras=facts,sourceFBX=src,
                   launcher=playable['launcher'],installedOnDesktop=playable['installedOnDesktop'])
    (OUT/'acceptance.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':
    main()
