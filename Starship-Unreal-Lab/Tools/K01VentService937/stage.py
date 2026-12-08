from pathlib import Path
import sys
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here.parent))
from K01RoofService935.client import art,game,gear,last
previous=art.EVIDENCE/'K01VentBay936';out=art.EVIDENCE/here.name
if __name__=='__main__':
    gear.base.setup()
    with art.background_scope(out,task='Stage service socket, cartridge and revised drive fittings'):
        gear.base.client.stage_rows(game.read(out/'model/manifest.json')['parts'],out/'model',out,gear.mount(previous),'z'*100+'K01VentService937_99_P',canopy=True)

