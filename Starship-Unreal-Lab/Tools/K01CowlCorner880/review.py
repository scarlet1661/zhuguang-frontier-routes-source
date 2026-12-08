"""Register aft photographs and show the painted joint and its unfinished mesh."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01EngineShell872.review import main,plate
OLD='K01CowlFillet879'
def review():
    main(OLD,HERE.name)
    near=[];both=[];detail=[]
    for name,label in ((OLD,'MAIN879 · 改前'),(HERE.name,'MAIN880 · 改后')):
        root=plate.EVIDENCE/name
        key=Path(plate.read(root/'selected-assets.json')['directory']).name
        frame=plate.original(root/'shipping'/('after-'+key)/'1080/stern-whole.png')
        detail.append((label,frame.crop((659,535,839,675))))
        near.append((label,plate.original(root/'review/after/clay-near.png')))
        both.append((label,plate.original(root/'review/after/clay-axial.png')))
    plate.board('joint.jpg',detail,(468,364),2)
    plate.board('clay-joint.jpg',near,(560,335),2)
    plate.board('clay-aft.jpg',both,(620,370),2)
if __name__=='__main__':review()
