"""Publish only an independently exercised, visually reviewed normal Shipping build."""
import os,sys
from pathlib import Path
import release as rel
sys.path.insert(0,str(rel.TOOLS/'Workflow'))
import share
from builds import digest,load,write

def review():
    s=load(rel.OUT/'static.json');exe=Path(s['exe']);h=digest(exe)
    assert not s['testOnly'] and s['version']==300 and s['sourceHashes']==rel.playable.candidate.hashes(rel.LAB)
    assert load(rel.E/'Workbench300/installed-final.json')['installed']
    assert load(rel.E/'Workbench300/verified.json')['candidateAccepted']
    required_images=set()
    for name,phases in [('flow',[0,1,2,3]),('workbench1080',[48,49]),('workbench720',[48,49]),('unload720',[50]),('unload1080',[50]),('flight1080',[28,29]),('flight720',[28,29])]:
        run=load(rel.OUT/(name+'.json'))
        assert run['passed'] and run['pid'] is None and run['sha256']==h and run['phases']==phases and not run['personalSaveAccessed'],name
        for phase in phases:
            ack=load(Path(run['output'])/f'phase-{phase}.json')
            assert ack['passed'] and ack['actualPackagedClient'] and not ack['nativeWindow']
        if name.startswith(('workbench','unload')):
            files=('c2-trade.png','c2-ledger.png') if name.startswith('workbench') else [f'c4-unload-{i}.png' for i in range(1,5)]
            required_images.update((Path(run['output'])/n).resolve() for n in files)
    visual=load(rel.OUT/'workbench-visual.json')
    assert visual['passed'] and visual['exeSHA']==h and required_images=={Path(p).resolve() for p in visual['images']}
    for p,sha in visual['images'].items():assert digest(Path(p))==sha
    write(rel.OUT/'visual-review.json',dict(task='MAIN300',passed=True,crossProcessFreightAccepted=True,normalExecutableSHA=h,workbench=visual))

if __name__=='__main__':
    assert rel.playable.guard.normal_token(rel.playable.guard.kernel.GetCurrentProcess())
    review()
    if sys.argv[1:]==['zip']:
        print(share.package(rel.OUT/'static.json',300))
    elif sys.argv[1:]==['install']:
        receipt=load(share.OUT/'share-300.json')
        assert digest(Path(receipt['zip']))==receipt['archiveSHA']
        qa=load(share.OUT/'share-qa-300/flight720.json');assert qa['passed'] and qa['sha256']==load(rel.OUT/'visual-review.json')['normalExecutableSHA']
        prev=rel.playable;prev.OUT,prev.DEST,prev.paths=rel.OUT,rel.DEST,rel.paths
        prev.OLD=rel.E/'Dock288-20261101/normal/installed.json'
        prev.install(288,300)
    else:raise SystemExit('zip | install')
