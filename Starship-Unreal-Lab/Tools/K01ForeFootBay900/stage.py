from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFootShip899.stage import setup,art,game,client
OUT=art.EVIDENCE/HERE.name
PRIOR=art.EVIDENCE/'K01ForeFootShip899'
if __name__=='__main__':
    setup()
    base=Path(game.read(PRIOR/'selected-assets.json')['directory'])/'mounted'
    assert game.digest(base/'files.json')==game.read(PRIOR/'playable.json')['bundleSha256']
    with art.background_scope(OUT,task='Cook recessed starboard fore landing gear and opening covers'):
        client.stage_rows(game.read(HERE/'model/manifest.json')['parts'],HERE/'model',OUT,base,'z'*74+'K01ForeFoot900_73_P')

