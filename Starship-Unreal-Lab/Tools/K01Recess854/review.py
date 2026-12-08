"""Compare native Shipping frames and preserve the geometry camera evidence."""
from pathlib import Path
import sys
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Brow852.review import main,plate
root=plate.EVIDENCE/HERE.name
prior=plate.EVIDENCE/'K01Flush853'
old='after-'+Path(plate.read(prior/'selected-assets.json')['directory']).name
if __name__=='__main__':
    main(root,prior,old,('MAIN853 · 改前','MAIN854 · 嵌入式窗框'))
    key='after-'+Path(plate.read(root/'selected-assets.json')['directory']).name
    close=[plate.original(d/'detail'/tag/'windshield-close.png') for d,tag in ((prior,old),(root,key))]
    # Identical sensor crop and resize on both Shipping frames.
    plate.board('oblique-pair.jpg',[(name,img.crop((410,222,1700,934))) for name,img in
                zip(('MAIN853 改前 · 斜前','MAIN854 改后 · 斜前'),close)],(780,430),2)
    plate.board('three-views.jpg',[(txt,plate.original(plate.OUT/('assembly-'+name+'.png'))) for name,txt in
                [('quarter','斜前 · 装配灰模'),('front','正前 · 装配灰模'),('overhead','俯斜 · 装配灰模')]],(450,307),3)

