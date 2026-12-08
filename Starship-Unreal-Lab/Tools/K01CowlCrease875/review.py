"""Show the cowl crease in the unchanged rear-quarter Shipping frame."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01EngineShell872.review import main,plate
if __name__=='__main__':
    main('K01CowlBlend874',HERE.name)
    items=[]
    for case in ('K01CowlBlend874',HERE.name):
        root=plate.EVIDENCE/case
        key=Path(plate.read(root/'selected-assets.json')['directory']).name
        image=plate.original(root/'shipping'/('after-'+key)/'1080/stern-whole.png')
        items.append(('MAIN'+case[-3:]+(' · 改后' if items else ' · 改前'),image.crop((852,542,1007,667))))
    plate.board('crease.jpg',items,(465,375),2)
