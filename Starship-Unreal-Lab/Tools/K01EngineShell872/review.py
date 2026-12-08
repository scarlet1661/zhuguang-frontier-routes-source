"""Registered crops from unchanged Shipping observer viewpoints, plus same-unit clay."""
from pathlib import Path
from hashlib import sha256
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate
def main(previous='K01ShoulderJoint871',current=HERE.name):
    roots=[plate.EVIDENCE/previous,plate.EVIDENCE/current]
    folders=[r/'shipping'/('after-'+Path(plate.read(r/'selected-assets.json')['directory']).name) for r in roots]
    plate.OUT=roots[1]/'review';plate.OUT.mkdir(exist_ok=True)
    for h in (720,1080):
        sub=[p/str(h) for p in folders];logs=[plate.read(p/'captures.json') for p in sub]
        assert logs[0]['clientSha256']==logs[1]['clientSha256']
        for name,fn,box,size,cols in [
            ('stern','stern-whole.png',(298,357,1286,853),(980,492),1),
            ('junction','stern-whole.png',(791,464,1069,835),(400,535),2),
            ('boarding','haven-glass.png',None,(840,472),1)]:
            sam=[next(s for s in v['samples'] if s['file']==fn) for v in logs]
            assert all(sam[0][k]==sam[1][k] for k in ('camera','rotation','fov','exposure','vpHeight','vpWidth'))
            assert all(sha256((p/fn).read_bytes()).hexdigest()==v['images'][fn] for p,v in zip(sub,logs))
            im=[plate.original(p/fn) for p in sub]
            if box:im=[v.crop(tuple(round(c*h/1080) for c in box)) for v in im]
            change=np.max(np.abs(np.array(im[0],int)-np.array(im[1],int)),axis=2)
            print(h,name,'changed >12',int((change>12).sum()))
            if h==1080:plate.board(name+'.jpg',list(zip(['MAIN'+previous[-3:]+' · 改前','MAIN'+current[-3:]+' · 改后'],im)),size,cols)
    if (plate.OUT/'clay-far.png').exists():
        plate.board('clay-pair.jpg',[(label,plate.original(plate.OUT/('clay-'+key+'.png'))) for label,key in
             [('登船侧动力肩 · 灰模','near'),('另一侧动力肩 · 灰模','far')]],(625,373),2)
if __name__=='__main__':main()
