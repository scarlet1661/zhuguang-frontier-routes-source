"""Present MAIN873 and MAIN874 on the same recorded stern camera."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01EngineShell872.review import main,plate

if __name__=='__main__':
    main('K01EngineReturn873',HERE.name)
    items=[]
    for name in ('K01EngineReturn873',HERE.name):
        folder=plate.EVIDENCE/name
        key=Path(plate.read(folder/'selected-assets.json')['directory']).name
        img=plate.original(folder/'shipping'/('after-'+key)/'1080/stern-whole.png')
        items.append(('MAIN'+name[-3:]+(' · 改前' if not items else ' · 改后'),img.crop((873,525,1065,689))))
    plate.board('upper-corner.jpg',items,(384,328),2)
