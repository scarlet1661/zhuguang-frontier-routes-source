"""Review the actual near elbow on registered 1080p Shipping frames."""
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Glazing856.review import plate,review


def elbow(image):
    # Both captures have bright warm metal on the left, the dark gasket, and
    # the pale glazing return to its right. Locate the left edge on the
    # original pixels; a two-sided 4-pixel chord exposes the old local kink.
    grey=np.asarray(image.convert('L'),float)
    ys=np.arange(676,739)
    edge=[]
    for y in ys:
        x=int(np.interp(y,[676,692,706,716,738],[565,552,553,559,571]))-19
        row=grey[y,x:x+41]
        mask=(row[:-2]>=140)&(row[1:-1]<140)&(row[2:]<140)
        k=int(np.flatnonzero(mask)[0])
        edge.append(x+k+(140-row[k])/(row[k+1]-row[k]))
    edge=np.asarray(edge)
    ang=np.degrees(np.arctan((edge[4:]-edge[:-4])/4.))
    turn=np.abs(ang[4:]-ang[:-4])
    return dict(scanRange=[int(ys[0]),int(ys[-1])],chordPx=4,
                maximumLocalTurnDegrees=float(turn.max()),peakAtRow=int(ys[np.argmax(turn)+4]))


if __name__=='__main__':
    names=('MAIN860 · 改前','MAIN861 · 改后')
    wide=review(HERE.name,'K01Even860',names)
    close=[]
    for k in ('K01Even860',HERE.name):
        root=plate.EVIDENCE/k
        tag='after-'+Path(plate.read(root/'selected-assets.json')['directory']).name
        close.append(plate.original(root/'detail'/tag/'windshield-close.png'))
    for file,box in [('corner',(421,425,815,797)),('lower-turn',(490,594,708,782))]:
        imgs=[p.crop(box) for p in close]
        plate.board(file+'-pair.jpg',list(zip(names,imgs)),imgs[0].size,2)
    size=(420,326)
    ref=plate.original(plate.EVIDENCE/'K01Integral857/review/selected-A.png')
    imgs=[ref]+[im.crop((1250,445,1540,670)) for im in wide]
    plate.board('A-and-client.jpg',[(n,p.resize(size,Image.Resampling.LANCZOS))
        for n,p in zip(('A · 选定参考',*names),imgs)],size,3)
    (plate.OUT/'captured-bend.json').write_text(json.dumps({n:elbow(p) for n,p in zip(
        ('before','after'),close)},indent=2),encoding='utf-8')

