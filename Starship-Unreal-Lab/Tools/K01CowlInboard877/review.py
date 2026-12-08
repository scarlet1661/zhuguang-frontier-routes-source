"""Compare registered tail captures and the neutral clay photographs of the joint."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01EngineShell872.review import main,plate

def review():
    previous='K01CowlCrown876'
    main(previous,HERE.name)
    detail=[];clay=[];both=[]
    for base,state in [(previous,'before'),(HERE.name,'after')]:
        label='MAIN'+base[-3:]+(' · 改前' if state=='before' else ' · 改后')
        root=plate.EVIDENCE/base
        key=Path(plate.read(root/'selected-assets.json')['directory']).name
        picture=plate.original(root/'shipping'/('after-'+key)/'1080/stern-whole.png')
        detail.append((label+' · 尾斜实拍',picture.crop((659,535,839,675))))
        clay.append((label+' · 接口灰模',plate.original(plate.OUT/state/'clay-near.png')))
        both.append((label+' · 正尾灰模',plate.original(plate.OUT/state/'clay-axial.png')))
    plate.board('inboard.jpg',detail,(468,364),2)
    plate.board('clay-joint.jpg',clay,(560,335),2)
    plate.board('clay-aft.jpg',both,(640,382),2)
if __name__=='__main__':review()
