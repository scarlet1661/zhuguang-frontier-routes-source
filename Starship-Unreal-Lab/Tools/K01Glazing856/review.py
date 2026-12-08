"""Compare the corresponding Shipping views and report the measured jamb boundaries."""
from pathlib import Path
import json
import sys
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Brow852.review import main,plate,sha

def review(root,prior,names):
    root,prior=plate.EVIDENCE/root,plate.EVIDENCE/prior
    new,old=['after-'+Path(plate.read(d/'selected-assets.json')['directory']).name for d in (root,prior)]
    main(root,prior,old,tuple(n+'实拍' for n in names))
    ref=plate.original(plate.REFERENCE).resize((1920,1080),Image.Resampling.LANCZOS)
    wide=[plate.original(d/'shipping'/s/'1080/haven-glass.png') for d,s in ((prior,old),(root,new))]
    crop=(1260,455,1470,620)
    plate.board('window-and-hull.jpg',[(name,image.crop(crop).resize((490,385),Image.Resampling.LANCZOS))
                for name,image in zip(('选定设计原图',*names),(ref,*wide))],(490,385),3)
    angled=[plate.original(d/'detail'/s/'windshield-close.png').crop((410,222,1700,934))
            for d,s in ((prior,old),(root,new))]
    plate.board('oblique-pair.jpg',list(zip(names,angled)),(780,430),2)
    plate.board('three-views.jpg',[(label+' · 灰模',plate.original(plate.OUT/f'assembly-{k}.png'))
                for k,label in [('quarter','斜前'),('front','正前'),('overhead','俯斜')]],(450,307),3)
    frames=[d/'shipping'/s/'720' for d,s in ((prior,old),(root,new))]
    shots=[plate.read(d/'captures.json') for d in frames]
    samples=[next(v for v in shot['samples'] if v['file']=='haven-glass.png') for shot in shots]
    for k in ('camera','rotation','fov','exposure','vpWidth','vpHeight'):
        assert samples[0][k]==samples[1][k],k
    assert samples[1]['vpHeight']==720 and shots[0]['clientSha256']==shots[1]['clientSha256']
    for d,r in zip(frames,shots):
        assert r['images']['haven-glass.png']==sha(d/'haven-glass.png')
    record=plate.read(plate.OUT/'acceptance.json')
    record['boarding720']={n:str(d/'haven-glass.png') for n,d in zip(('before','after'),frames)}
    (plate.OUT/'acceptance.json').write_text(json.dumps(record,indent=2),encoding='utf8')
    return wide

if __name__=='__main__':
    review(HERE.name,'K01Retainer855',('MAIN855 · 改前','MAIN856 · 改后'))

