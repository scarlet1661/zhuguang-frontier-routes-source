"""Use both untouched Shipping captures for registered wide and detail comparisons."""
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Transom920 import review

OUT = review.OUT.parent/HERE.name
review.DEST = OUT/'review'


def main():
    review.DEST.mkdir(exist_ok=True, parents=True)
    labels=('改前 · B 版双把手','改后 · 两侧齐平工具锁')
    checks={}
    active = Path(json.loads((OUT/'selected-assets.json').read_bytes())['directory']).name
    for height in (720,1080):
        r = json.loads((OUT/f'result-{height}.json').read_bytes())
        assert r['bundle']==active
        pictures = [Image.open(Path(r[k])/'aft-000.png').convert('RGB') for k in ('before','directory')]
        assert pictures[0].size==pictures[1].size==(height*16//9,height)
        box = tuple(round(x*height/1080) for x in (427,384,716,666))
        detail = [im.crop(box) for im in pictures]
        delta = np.abs(np.asarray(detail[0],int)-np.asarray(detail[1],int)).max(2)
        checks[height] = dict(before=r['before'],after=r['directory'],crop=box,pixelsOver12=int((delta>12).sum()))
        assert checks[height]['pixelsOver12']>50
        if height==1080:
            review.board(list(zip(pictures,labels)),'aft-whole.jpg',832)
            review.board(list(zip(detail,labels)),'aft-detail.jpg',490)
    (review.DEST/'comparison.json').write_text(json.dumps(checks,indent=2))
    review.board([(Image.open(review.DEST/'clay-panel.png'),'尾板 · 双锁位置'),
                  (Image.open(review.DEST/'clay-hex.png'),'斜侧灰模 · 内六角锁孔')],
                 'aft-clay.jpg',500)

if __name__=='__main__':
    main()
