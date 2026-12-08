"""Rebuild only the corrected fixed ledger observer; preserve first-run evidence."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Supply505';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha

def plan():
    from Supply505 import plan_release as p
    old=read(E/'normal/static.json')['sourceHashes']
    from Workflow.plan import source_hashes
    cur=source_hashes()
    delta=[n for n,h in cur.items() if old.get(n)!=h]
    assert delta==['WayfarerRuntime/Private/WayfarerSupply505Audit.inl'],delta
    failed=E/'client/terminal/shipping/720/phase-126.json'
    r=read(failed);m=r['presentationMetrics']
    assert not r['passed'] and m['completedSupply']==3 and m['flightHandoff']
    assert r['checks'][0]['name']=='final receipt expands on the existing ledger'
    write(E/'observer-correction.json',dict(reason='Disclosure registers the rendered caption, whereas Info registers info:<key>. Use the existing visible receipt caption.',
        changedSource=delta,failedReceipt=str(failed),failedReceiptSHA256=sha(failed),
        observedProgress=3,gameplayChanged=False,earlierNativeChecksReused=True))
    p.O=O;p.main()

def release(action):
    sys.path.insert(0,str(L/'Tools/UI298'))
    import release as b
    b.OUT=O;b.DEST=L/'Builds/Wayfarer-Playable-505-r1'
    if action=='build':b.build(505)
    else:
        prior=L/'Automation/Evidence/Review504/normal/installed.json'
        b.playable.OUT,b.playable.DEST,b.playable.paths,b.playable.OLD=O,b.DEST,b.paths,prior
        b.playable.install(504,505)

if __name__=='__main__':
    if sys.argv[1]=='plan':plan()
    else:release(sys.argv[1])
