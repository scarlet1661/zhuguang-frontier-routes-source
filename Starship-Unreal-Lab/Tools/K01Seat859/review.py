"""Compare matching gameplay frames and use one fixed front clay camera for the two cheeks."""
from pathlib import Path
import sys
import json
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Glazing856.review import plate,review


if __name__ == '__main__':
    names = ('MAIN858 · 改前','MAIN859 · 改后')
    wide = review(HERE.name,'K01Fold858',names)
    focus = (1250,445,1540,670)
    ref = plate.original(plate.EVIDENCE/'K01Integral857/review/selected-A.png')
    panels = [ref] + [im.crop(focus) for im in wide]
    size = (520,404)
    plate.board('A-and-client.jpg',
                [(name,im.resize(size,Image.Resampling.LANCZOS))
                 for name,im in zip(('选定 A 图',*names),panels)],size,3)
    # Same crop of the frontal clay render on both revisions. Keep both ends
    # in the image so the amount of proud metal can be read symmetrically.
    crop=(138,222,962,568)
    plate.board('front-side-pair.jpg',
                [(n+' · 单看船头',plate.original(plate.OUT/('front-cockpit-'+v+'.png')).crop(crop))
                 for n,v in zip(names,('before','after'))],(660,277),2)
    contour = {}
    for v in ('before','after'):
        view = plate.original(plate.OUT/('front-cockpit-'+v+'.png'))
        row = np.asarray(view.convert('RGB'), dtype=float)[350]
        occupied = np.flatnonzero(np.linalg.norm(row-row[50], axis=1)>25.)
        contour[v] = [int(occupied[0]), int(occupied[-1])]
    (plate.OUT/'front-width.json').write_text(json.dumps(dict(nativeWidth=view.width,
                    scanline=350,edges=contour),indent=2),encoding='utf-8')
    plate.board('front-depth.jpg',
                [(label,plate.original(plate.OUT/v).crop(crop)) for label,v in
                 [('MAIN859 · 含后方动力肩','assembly-front.png'),
                  ('MAIN859 · 单看船头','front-cockpit-after.png')]],(660,277),2)

