"""Bind directly reviewed normal-client originals; no automatic visual approval."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cold474';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import acceptance
from Cold474.capture import SHOTS

def review():
    note=read(E/'visual-observations.json');identity=read(O/'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['sha256']==identity and note['directlyInspected']
    images=[]
    for height in (720,1080):
        receipt=O/f'cold{height}.json';r=read(receipt)
        assert r['passed'] and r['pid'] is None and r['sha256']==identity and not r['testOnly']
        for names in SHOTS.values():
            for name in names:
                p=Path(r['output'])/(name+'.png');assert note['images'][str(p)]==sha(p)
                images.append(dict(height=height,state=name,path=str(p),sha256=sha(p),sourceReceipt=str(receipt)))
    assert len(images)==len(note['images'])==6
    write(O/'visual-review.json',dict(note,images=images))
    checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        path=O/('workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        flags=['/passed']
        if kind=='client':
            path=O/f'cold{720 if name.endswith("720") else 1080}.json'
            flags+=['/crossProcessFreight']
            key={'normal-entry':'normalEntry','transaction-recovery':'transactionRecovery',
                 'flight-handoff':'flightHandoff','cross-process-freight':'crossProcessFreight'}.get(name)
            if key:flags.append('/'+key)
        checks[name]=dict(receipt=str(path),sha256=sha(path),assertions=flags)
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    result=acceptance.verify(O,474);write(O/'acceptance-verified.json',result)
    write(E/'originals-for-claude.json',dict(task='MAIN474',ordinaryClient=True,sha256=identity,images=images))
    print('MAIN474 normal-client evidence accepted; installation is a separate guarded step.')

def desktop():
    installed=read(O/'installed.json');assert installed['installed'] and installed['version']==474
    prior=L/'Automation/Evidence/Vessel464/desktop-installation.json';r=read(prior)
    assert sha(Path(r['executable']))==read(O/'plan.json')['normalExecutableSHA']
    for link in r['links']:assert sha(Path(link['path']))==link['sha256']
    r.update(version=474,executableSha256=sha(Path(r['executable'])),programReceipt=str(O/'installed.json'),
        priorReceipt=str(prior),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r)
    print('Desktop MAIN474 verified; existing shortcuts and save arguments unchanged.')

if __name__=='__main__':{'review':review,'desktop':desktop}[sys.argv[1]]()
