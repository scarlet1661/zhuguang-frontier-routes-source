"""Reuse MAIN889's presentation and measure the highlight in the player's crop."""
from pathlib import Path
import sys
import json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01JambShoe889 import review

if __name__=='__main__':
    base='K01JambShoe889'
    review.main(HERE,base)
    # Rectangle from the player's excerpt on the 1080p stock camera.
    box=tuple(json.loads((review.plate.OUT.parent/'clip-match.json').read_bytes())['rectangleOnOriginal1080'])
    rect=(956,592,1002,633)
    imgs=[];patch=[]
    for case,label in [(base,'MAIN889 · 改前实拍'),(HERE.name,'MAIN890 · 改后实拍')]:
        im=review.plate.original(review.capture(case)/'1080/haven-glass.png')
        imgs.append((label,im.crop(rect)))
        patch.append(np.asarray(im.crop(box),float))
    review.plate.board('player-crop.jpg',imgs,(251,224),2)
    out=review.plate.OUT/'highlight.json'
    out.write_text(json.dumps(dict(roi=box,percentile90=[float(np.percentile(im.mean(2),90)) for im in patch],
        changedPixels=int((abs(patch[0]-patch[1]).max(2)>12).sum())),indent=2))
