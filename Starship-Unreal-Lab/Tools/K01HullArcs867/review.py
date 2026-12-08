from pathlib import Path
import sys,json
from hashlib import sha256
from PIL import Image
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate
def main():
    root=plate.EVIDENCE/HERE.name
    old=plate.EVIDENCE/'K01HullJoints866'
    def frames(p):
        dest=Path(plate.read(p/'selected-assets.json')['directory'])
        return p/'shipping'/('after-'+dest.name)
    plate.OUT=root/'review';plate.OUT.mkdir(exist_ok=True,parents=True)
    receipts={}
    for height in (1080,720):
        folders=[frames(p)/str(height) for p in (old,root)]
        reports=[plate.read(p/'captures.json') for p in folders]
        assert reports[0]['clientSha256']==reports[1]['clientSha256']
        for key,file,caption,box in [('side','haven-glass.png','登船侧',(318,336,1605,797)),
                ('stern','stern-whole.png','尾斜',(298,357,1286,853))]:
            pairs=[next(s for s in r['samples'] if s['file']==file) for r in reports]
            assert all(pairs[0][k]==pairs[1][k] for k in ('camera','rotation','fov','exposure','vpHeight','vpWidth'))
            imgs=[plate.original(p/file) for p in folders]
            assert all(sha256((p/file).read_bytes()).hexdigest()==r['images'][file] for p,r in zip(folders,reports))
            box=tuple(round(v*height/1080) for v in box)
            clips=[im.crop(box) for im in imgs]
            labels=[caption+' · MAIN866 改前',caption+' · MAIN867 改后']
            plate.board(f'{key}-{height}.jpg',list(zip(labels,clips)),clips[0].size,1)
            d=np.abs(np.array(clips[1],dtype=int)-np.array(clips[0],dtype=int)).max(2)
            receipts[f'{key}-{height}']={'images':[str((p/file).relative_to(plate.EVIDENCE)) for p in folders],
                 'insideCropMoreThan12':int((d>12).sum())}
            if height==1080 and key=='stern':
                close=(730,474,995,643)
                crops=[im.crop(close) for im in imgs]
                plate.board('crown-detail.jpg',list(zip(['喷口肩罩 · 改前','喷口肩罩 · 改后'],crops)),(530,338),2)
    imgs=[('尾部两肩','aft'),('舷板与前舱','fore'),('船顶','roof')]
    if all((plate.OUT/('clay-'+k+'.png')).exists() for n,k in imgs):
        plate.board('clay-views.jpg',[(n+' · 灰模',plate.original(plate.OUT/('clay-'+k+'.png'))) for n,k in imgs],(400,239),3)
    (plate.OUT/'photos.json').write_text(json.dumps(receipts,indent=2),encoding='utf8')
if __name__=='__main__':main()

