"""Mount the edge revision over MAIN927 and reuse its matched gameplay evidence."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Keel927 import client as keel

OUT=keel.art.EVIDENCE/HERE.name
def main():
    keel.gear.base.setup()
    base=keel.gear.mount(keel.OUT)
    assert keel.game.digest(base/'files.json')==keel.game.read(keel.OUT/'playable.json')['bundleSha256']
    for op in sys.argv[1:]:
        if op=='stage':
            model=OUT/'model'
            rows=keel.game.read(model/'manifest.json')['parts']
            assert set(rows)=={'batch_013_part_02483'}
            with keel.art.background_scope(OUT,task='Import and reopen the revised keel edges'):
                keel.gear.base.client.stage_rows(rows,model,OUT,base,'z'*91+'K01KeelEdge928_90_P',canopy=True)
        elif op=='playable':
            keel.transom.playable(OUT,keel.OUT,'K01-KeelEdge928')
        else:
            height=int(op)
            old=keel.game.read(keel.OUT/f'result-{height}.json')
            assert old['bundle']==base.parent.name
            keel.capture(height,True,OUT,old['directory'])
if __name__=='__main__':main()
