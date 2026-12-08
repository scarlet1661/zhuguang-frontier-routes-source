"""Read matching client photos and compare brightness along the visible near-side fold."""
from pathlib import Path
import sys
import json
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Glazing856.review import plate, review


def levels(image):
    grey = np.asarray(image.convert('L'))
    def sample(xs):
        return [int(np.median(grey[y-2:y+3, x-2:x+3])) for x,y in xs]
    return {'upright': sample([(158,216),(157,245)]),
            'heel': sample([(154,255),(160,265),(171,274)]),
            'lowerLand': sample([(196,287),(225,311),(260,333),(300,361),(340,392)])}


if __name__ == '__main__':
    names = ('MAIN857 · 改前', 'MAIN858 · 改后')
    wide = review(HERE.name, 'K01Integral857', names)
    ref = plate.original(plate.EVIDENCE/'K01Integral857/review/selected-A.png')
    imgs = [ref] + [im.crop((1250,445,1540,670)) for im in wide]
    labels = ('A · 选定设计', *names)
    target = (660,512)
    photos = [im.resize(target, Image.Resampling.LANCZOS) for im in imgs]
    plate.board('A-and-client.jpg', list(zip(labels,photos)), target, 3)
    data = {l:levels(im) for l,im in zip(('design','before','after'),photos)}
    (plate.OUT/'luma.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    print(data)

