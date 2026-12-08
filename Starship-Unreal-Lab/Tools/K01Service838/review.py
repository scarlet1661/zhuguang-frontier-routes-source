"""Make the three-way reference comparison and pair the fixed Shipping cameras."""
import json
import sys
from pathlib import Path

from PIL import Image
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Nozzle832 import review as photo

BASE = photo.EVIDENCE/'K01Shoulder837/shipping/after'
CASE = photo.EVIDENCE/'K01Service838'
OUT = CASE/'review'


def main():
    photo.OUT = OUT
    parts = photo.read(HERE/'model/manifest.json')['parts']
    grey = photo.read(OUT/'clay.json')
    assert grey == {key: photo.sha(HERE/'model'/row['fbx']) for key, row in parts.items()}
    facts = {}
    playable = photo.read(CASE/'playable.json')
    ref = photo.picture(photo.REF).resize((1920,1080), Image.Resampling.LANCZOS)
    captions = ['改前 · MAIN837 实拍','改后 · MAIN838 实拍']
    for height in (720,1080):
        before = BASE/str(height)
        after = CASE/'shipping/after'/str(height)
        pins = photo.read(after/'inputs.json')
        overlay = photo.read(CASE/'assets'/pins['assetRecipe']/'overlay.json')
        assert {k:r['fbxSHA256'] for k,r in overlay['parts'].items()} == grey
        assert pins['mountedSHA256'] == overlay['mountedSHA256'] == playable['bundleSha256']
        assert pins['baselineImages'] == photo.read(before/'captures.json')['images']
        for name in pins['baselineImages']:
            a, old, source = photo.shipping(before,name)
            b, current, result = photo.shipping(after,name)
            assert a.size == b.size == (height*16//9, height) and old == current
            delta = np.abs(np.asarray(a,dtype=np.int16)-np.asarray(b,dtype=np.int16)).max(2)
            record = dict(before=source,after=result,camera=current,changedOver12=int((delta>12).sum()))
            facts[f'{height}/{name}'] = record
            if height != 1080:
                continue
            if name == photo.SIDE:
                region = (474,494,723,612)
                photo.board('reference.jpg',[(label,im.crop(region)) for label,im in
                            zip(['选定原图 · 设计参考',*captions],[ref,a,b])],465,222,3)
                photo.board('boarding.jpg',[(label,im.crop(photo.SIDE_ALL)) for label,im in zip(captions,[a,b])],
                            1050,355,1)
            elif name == photo.REAR:
                photo.board('stern.jpg',[(label,im.crop((332,350,1340,847))) for label,im in zip(captions,[a,b])],
                            680,336,2)
            elif name == 'shoulder-service.png':
                photo.board('service.jpg',[(label,im.crop((365,420,1235,762))) for label,im in zip(captions,[a,b])],
                            910,358,1)
    tiles = [(view+' · '+state,photo.picture(OUT/(v+'-'+s+'.png'))) for v,view in
             [('side','登船侧'),('rear','尾斜')] for s,state in [('assembly','装配灰模'),('parts','拆件灰模')]]
    photo.board('grey.jpg',tiles,560,292,2)
    row = dict(base='MAIN837',candidate='MAIN838',photos=facts,
               geometry=photo.read(HERE/'model/geometry.json'),launcher=playable['launcher'],
               desktopInstalled=playable['installedOnDesktop'])
    (OUT/'acceptance.json').write_text(json.dumps(row,indent=2,ensure_ascii=False),encoding='utf-8')


if __name__ == '__main__':
    main()
