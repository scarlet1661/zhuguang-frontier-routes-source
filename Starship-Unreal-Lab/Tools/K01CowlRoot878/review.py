"""Registered Shipping and neutral-clay comparison of the cowl roots."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01EngineShell872.review import main,plate

def review():
    previous='K01CowlInboard877'
    main(previous,HERE.name)
    detail=[];near=[];axial=[]
    for name,state in [(previous,'改前'),(HERE.name,'改后')]:
        label='MAIN'+name[-3:]+' · '+state
        root=plate.EVIDENCE/name
        key=Path(plate.read(root/'selected-assets.json')['directory']).name
        picture=plate.original(root/'shipping'/('after-'+key)/'1080/stern-whole.png')
        detail.append((label+' · 尾斜实拍',picture.crop((659,535,839,675))))
        for images,eye in [(near,'near'),(axial,'axial')]:
            images.append((label+' · 灰模',plate.original(root/'review/after'/('clay-'+eye+'.png'))))
    plate.board('root.jpg',detail,(468,364),2)
    plate.board('clay-joint.jpg',near,(560,335),2)
    plate.board('clay-aft.jpg',axial,(640,382),2)

if __name__=='__main__':review()
