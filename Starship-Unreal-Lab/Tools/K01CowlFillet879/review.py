"""Registered originals: compare the last disconnected-looking lip and the connected reference."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01EngineShell872.review import main,plate

def review():
    previous='K01CowlRoot878'
    main(previous,HERE.name)
    near=[];both=[];crops=[]
    for name,caption in [('K01CowlInboard877','原接边'),(previous,'改前'),(HERE.name,'本次')]:
        label='MAIN'+name[-3:]+' · '+caption
        root=plate.EVIDENCE/name
        key=Path(plate.read(root/'selected-assets.json')['directory']).name
        pic=plate.original(root/'shipping'/('after-'+key)/'1080/stern-whole.png')
        crops.append((label,pic.crop((659,535,839,675))))
        near.append((label,plate.original(root/'review/after/clay-near.png')))
        both.append((label,plate.original(root/'review/after/clay-axial.png')))
    plate.board('three-roots.jpg',crops,(372,289),3)
    plate.board('clay-joint.jpg',near[1:],(560,335),2)
    plate.board('clay-aft.jpg',both[1:],(640,382),2)
if __name__=='__main__':review()
