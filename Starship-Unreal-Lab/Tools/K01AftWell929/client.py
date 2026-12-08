"""Show both aft wells with the same lights and gear poses as MAIN928."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01KeelEdge928 import client as previous
keel=previous.keel
OUT=keel.art.EVIDENCE/HERE.name

def main():
    keel.gear.base.setup()
    base=keel.gear.mount(previous.OUT)
    read=keel.game.read
    assert keel.game.digest(base/'files.json')==read(previous.OUT/'playable.json')['bundleSha256']
    for op in sys.argv[1:]:
        if op=='stage':
            model=OUT/'model'
            rows=read(model/'manifest.json')['parts']
            assert set(rows)=={'SM_K01_ForwardShell829'}
            with keel.art.background_scope(OUT,task='Import and reopen the ship hull without the aft fairings'):
                keel.gear.base.client.stage_rows(rows,model,OUT,base,'z'*92+'K01AftWell929_91_P',canopy=True)
        elif op=='playable':
            keel.transom.playable(OUT,previous.OUT,'K01-AftWell929')
        else:
            height=int(op)
            old=read(previous.OUT/f'result-{height}.json')
            assert old['bundle']==base.parent.name
            keel.capture(height,True,OUT,old['directory'])
            path=Path(read(OUT/f'result-{height}.json')['directory'])
            def samples(folder):return read(folder/'phase-110.json')['presentationMetrics']['samples']
            for a,b in zip(samples(Path(old['directory'])),samples(path),strict=True):
                ma,mb=a['meshParts'],b['meshParts']
                assert ma.keys()==mb.keys()
                assert all(ma[k]==mb[k] for k in ma if k!='forward')
                assert mb['forward']==dict(ma['forward'],triangles=78629)
if __name__=='__main__':main()
