from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent))
from K01ForeFootShip899.stage import setup,art,game,client
OUT=art.EVIDENCE/HERE.name
PRIOR=art.EVIDENCE/'K01ForeFootBay900'
if __name__=='__main__':
    setup();parent=game.read(PRIOR/'selected-assets.json')
    base=Path(parent['directory'])/'mounted'
    assert game.digest(base/'files.json')==game.read(PRIOR/'playable.json')['bundleSha256']
    with art.background_scope(OUT,task='Import, reopen and cook the boxed foreleg for isolation'):
        client.stage_rows(game.read(HERE/'model/manifest.json')['parts'],HERE/'model',OUT,base,'z'*75+'K01ForeFoot902_74_P')
