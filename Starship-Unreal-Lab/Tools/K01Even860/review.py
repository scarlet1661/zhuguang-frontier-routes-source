"""Compare the changed border in two corresponding Shipping frames without relighting or retouching."""
from pathlib import Path
import sys
import json
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Glazing856.review import plate, review


def photographed_edge(image):
    # Trace the warm-metal / ivory boundary on the unaltered 1080p photograph.
    # R-B is stable over both paints even where the seam casts a narrow shadow.
    pix=np.asarray(image,dtype=float)
    chroma=pix[:,:,0]-pix[:,:,2]
    xs=np.arange(720,1351)
    ys=[]
    for x in xs:
        start=round(469.-.27*(x-695))-18
        column=chroma[start:start+38,x]
        on=column>=14.
        k=int(np.flatnonzero(~on[:-3] & on[1:-2] & on[2:-1] & on[3:])[0])
        ys.append(start+k+(14.-column[k])/(column[k+1]-column[k]))
    residual=ys-np.polyval(np.polyfit(xs,ys,2),xs)
    return dict(x=[int(xs[0]),int(xs[-1])],rmsPx=float(np.sqrt(np.mean(residual**2))),
                maxDeviationPx=float(np.max(np.abs(residual))))


if __name__=='__main__':
    names=('MAIN859 · 改前','MAIN860 · 改后')
    wide=review(HERE.name,'K01Seat859',names)
    roots=[plate.EVIDENCE/k for k in ('K01Seat859',HERE.name)]
    angled=[]
    for root in roots:
        build=Path(plate.read(root/'selected-assets.json')['directory']).name
        angled.append(plate.original(root/'detail'/('after-'+build)/'windshield-close.png'))
    # Keep both images at native pixel scale so the black bead is not smoothed
    # by the resizing of the overview pictures.
    for name,box in [('corner',(422,430,850,787)),('upper',(730,244,1460,550))]:
        views=[im.crop(box) for im in angled]
        plate.board(name+'-compare.jpg',list(zip(names,views)),views[0].size,2)
    results={k:photographed_edge(im) for k,im in zip(('before','after'),angled)}
    (plate.OUT/'captured-edge.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    ref=plate.original(plate.EVIDENCE/'K01Integral857/review/selected-A.png')
    pics=[ref]+[im.crop((1250,445,1540,670)) for im in wide]
    size=(520,404)
    plate.board('A-and-client.jpg',[(label,p.resize(size,Image.Resampling.LANCZOS))
        for label,p in zip(('选定 A 图',*names),pics)],size,3)

