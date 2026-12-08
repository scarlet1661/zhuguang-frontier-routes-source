"""Match the original 1080p observer frames, then assemble the B reference and review plates."""
from pathlib import Path
import sys
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Brow852.review import main,plate

if __name__=='__main__':
    root=plate.EVIDENCE/HERE.name
    prior=plate.EVIDENCE/'K01Recess854'
    tags=['after-'+Path(plate.read(d/'selected-assets.json')['directory']).name for d in (prior,root)]
    main(root,prior,tags[0],('MAIN854 改前','B 分段压框 · MAIN855 实拍'))
    before,after=[plate.original(d/'shipping'/tag/'1080/haven-glass.png') for d,tag in zip((prior,root),tags)]
    small=root/'shipping'/tags[1]/'720'
    evidence720=plate.read(small/'captures.json')
    sample=next(v for v in evidence720['samples'] if v['file']=='haven-glass.png')
    assert (sample['vpWidth'],sample['vpHeight'])==(1280,720)
    from K01Brow852.review import sha
    assert evidence720['images']['haven-glass.png']==sha(small/'haven-glass.png')
    import json
    record=plate.read(plate.OUT/'acceptance.json')
    record['boarding720']=dict(file=str(small/'haven-glass.png'),sha256=evidence720['images']['haven-glass.png'])
    (plate.OUT/'acceptance.json').write_text(json.dumps(record,indent=2),encoding='utf8')
    reference=plate.original(plate.OUT/'selected-B.png')
    crop=(1250,445,1540,670)
    plate.board('selected-and-shipping.jpg',[('MAIN854 改前 · 实拍',before.crop(crop)),('B 选定方案 · 概念',reference),('MAIN855 改后 · 实拍',after.crop(crop))],(500,388),3)
    views=[plate.original(d/'detail'/t/'windshield-close.png').crop((410,222,1700,934)) for d,t in zip((prior,root),tags)]
    plate.board('oblique-pair.jpg',list(zip(('MAIN854 改前 · 斜前','MAIN855 改后 · 斜前'),views)),(780,430),2)
    plate.board('three-views.jpg',[(title,plate.original(plate.OUT/('assembly-'+name+'.png'))) for name,title in [('quarter','斜前 · 灰模'),('front','正前 · 灰模'),('overhead','俯斜 · 灰模')]],(450,307),3)

