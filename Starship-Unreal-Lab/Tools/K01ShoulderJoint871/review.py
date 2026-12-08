"""Make registered before/after plates directly from the two Shipping capture sets."""
from pathlib import Path
from hashlib import sha256
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate

def main():
    roots=[plate.EVIDENCE/'K01ShoulderLanding870',plate.EVIDENCE/HERE.name]
    folders=[r/'shipping'/('after-'+Path(plate.read(r/'selected-assets.json')['directory']).name) for r in roots]
    plate.OUT=roots[-1]/'review'
    for h in (720,1080):
        paths=[d/str(h) for d in folders]
        file='stern-whole.png'
        logs=[plate.read(p/'captures.json') for p in paths]
        assert logs[0]['clientSha256']==logs[1]['clientSha256']
        assert all(sha256((p/file).read_bytes()).hexdigest()==v['images'][file] for p,v in zip(paths,logs))
        samples=[next(s for s in v['samples'] if s['file']==file) for v in logs]
        assert all(samples[0][k]==samples[1][k] for k in ('camera','rotation','fov','exposure','vpHeight','vpWidth'))
        images=[plate.original(p/file) for p in paths]
        for name,box,size,cols in [('joint',(828,475,1041,626),(533,378),2),('stern',(298,357,1286,853),(900,452),1)]:
            rect=tuple(round(v*h/1080) for v in box)
            clips=[im.crop(rect) for im in images]
            if name=='joint':
                diff=np.max(np.abs(np.array(clips[0],int)-np.array(clips[1],int)),axis=-1)
                print(h,'joint pixels above 12',int((diff>12).sum()))
            if h==1080:
                plate.board(name+'.jpg',list(zip(['MAIN870 · 改前','MAIN871 · 改后'],clips)),size,cols)
    views=[('尾斜','heel-aft'),('舷侧','heel-side')]
    plate.board('clay.jpg',[(a+' · '+t,plate.original(plate.OUT/f'clay-{k}-{v}.png')) for a,v in views
                            for k,t in [('before','原装配灰模'),('after','新收口灰模')]],(500,299),2)
if __name__=='__main__':main()
