"""Compare only matched original Shipping frames, including the 1:1 fold details."""
import json,sys
from pathlib import Path
from hashlib import sha256
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate


def shipping(before,after,labels):
    plate.OUT=after/'review'
    plate.OUT.mkdir(exist_ok=True,parents=True)
    def captures(p,h):
        build=Path(plate.read(p/'selected-assets.json')['directory']).name
        return p/'shipping'/('after-'+build)/str(h)
    checks={}
    for h in [1080,720]:
        dirs=[captures(p,h) for p in (before,after)]
        rs=[plate.read(d/'captures.json') for d in dirs]
        assert rs[0]['clientSha256']==rs[1]['clientSha256']
        assert len({plate.read(d/'inputs.json')['seedSHA256'] for d in dirs})==1
        for name,file,cap,box in [
            ('side','haven-glass.png','登船侧',(318,336,1605,797)),
            ('aft','stern-whole.png','尾斜',(298,357,1286,853))]:
            frames=[next(s for s in r['samples'] if s['file']==file) for r in rs]
            assert all(frames[0][k]==frames[1][k] for k in ['camera','rotation','fov','exposure','vpHeight','vpWidth'])
            assert all(sha256((d/file).read_bytes()).hexdigest()==r['images'][file] for d,r in zip(dirs,rs))
            originals=[plate.original(d/file) for d in dirs]
            crop=tuple(round(i*h/1080) for i in box)
            views=[im.crop(crop) for im in originals]
            plate.board(f'{name}-{h}.jpg',[(cap+' · '+label,view) for label,view in zip(labels,views)],views[0].size,1)
            a,b=[np.array(im,dtype=np.int16) for im in views]
            change=np.max(abs(a-b),axis=2)
            dark=(a.mean(axis=2)-b.mean(axis=2))>18
            checks[f'{name}-{h}']=dict(before=rs[0]['images'][file],after=rs[1]['images'][file],darker18=int(dark.sum()),changed12=int((change>12).sum()))
            if h==1080:
                panel=(525,465,805,600) if name=='aft' else (425,423,825,589)
                close=[im.crop(panel) for im in originals]
                plate.board(f'{name}-detail.jpg',[(cap+'局部 · '+label,view) for label,view in zip(labels,close)],(close[0].width*2,close[0].height*2),1)
                if name=='side':
                    roof=[im.crop((957,416,1308,492)) for im in originals]
                    plate.board('roof-detail.jpg',[('顶盖折边 · '+label,view) for label,view in zip(labels,roof)],(702,152),1)
            assert dark.sum()>40,(name,h,dark.sum())
    (plate.OUT/'photos.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')

def main():
    shipping(plate.EVIDENCE/'K01HullArcs867',plate.EVIDENCE/HERE.name,['MAIN867','MAIN868 黑色勾线'])
    grays=[(title,plate.original(plate.OUT/f'clay-{name}.png')) for name,title in
           [('aft','尾肩与尾盖'),('fore','船首与侧板'),('roof','顶盖折线')]]
    plate.board('clay-views.jpg',grays,(470,281),3)
if __name__=='__main__':main()
