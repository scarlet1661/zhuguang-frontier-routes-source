"""Put the reported clay crop and the registered aft Shipping photographs side by side."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01EngineShell872.review import main,plate
OLD='K01CowlCorner880'
def run():
    main(OLD,HERE.name)
    close=[];detail=[];clay=[];axial=[]
    for k,label in ((OLD,'MAIN880 · 改前'),(HERE.name,'MAIN881 · 改后')):
        root=plate.EVIDENCE/k;key=Path(plate.read(root/'selected-assets.json')['directory']).name
        im=plate.original(root/'shipping'/('after-'+key)/'1080/stern-whole.png')
        near=plate.original(root/'review/after/clay-near.png')
        close.append((label,near.crop((178,195,359,317))))
        detail.append((label,im.crop((659,535,839,675))))
        clay.append((label,near))
        axial.append((label,plate.original(root/'review/after/clay-axial.png')))
    plate.board('pinch-grey.jpg',close,(460,310),2)
    plate.board('joint.jpg',detail,(468,364),2)
    plate.board('clay-joint.jpg',clay,(560,335),2)
    plate.board('clay-aft.jpg',axial,(620,370),2)
if __name__=='__main__':run()
