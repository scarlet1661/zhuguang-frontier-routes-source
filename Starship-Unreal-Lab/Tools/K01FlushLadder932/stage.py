from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01RoofLadder931 import client as last
gear,art,game=last.gear,last.art,last.game
out=art.EVIDENCE/here.name
old=game.read(last.OUT/'playable.json')
def stage():
    b=gear.mount(last.OUT);assert game.digest(b/'files.json')==old['bundleSha256']
    with art.background_scope(out,task='Import and reopen port ladder bay, flush cover and cumulative hull'):
        gear.base.client.stage_rows(game.read(out/'model/manifest.json')['parts'],out/'model',out,b,'z'*95+'K01Flush932_94_P',canopy=True)
if __name__=='__main__':gear.base.setup();stage()

