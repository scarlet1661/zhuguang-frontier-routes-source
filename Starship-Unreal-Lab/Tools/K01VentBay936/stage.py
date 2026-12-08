from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01RoofService935.client import art,game,gear
out=art.EVIDENCE/here.name
prior=art.EVIDENCE/'K01RoofService935'
if __name__=='__main__':
    gear.base.setup()
    with art.background_scope(out,task='Import, reopen and cook the service bay and live louvre'):
        gear.base.client.stage_rows(game.read(out/'model/manifest.json')['parts'],out/'model',out,gear.mount(prior),'z'*99+'K01Vent936_98_P',canopy=True)

