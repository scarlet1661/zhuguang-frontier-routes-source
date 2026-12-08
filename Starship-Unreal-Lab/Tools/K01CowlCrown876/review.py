"""Compare the white cowl in registered Shipping and neutral-clay frames."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01EngineShell872.review import main,plate
if __name__=='__main__':
    pre='K01CowlCrease875'
    main(pre,HERE.name)
    crops=[];clay=[]
    for case in (pre,HERE.name):
        root=plate.EVIDENCE/case
        key=Path(plate.read(root/'selected-assets.json')['directory']).name
        tag='MAIN'+case[-3:]+(' · 改后' if crops else ' · 改前')
        whole=plate.original(root/'shipping'/('after-'+key)/'1080/stern-whole.png')
        crops.append((tag,whole.crop((763,498,1028,665))))
        clay.append((tag+' · 同角度灰模',plate.original(root/'review/clay-near.png')))
    plate.board('crown.jpg',crops,(530,334),2)
    plate.board('clay-compare.jpg',clay,(720,430),2)
