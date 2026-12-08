"""Bind directly reviewed ordinary-client images, then retain the existing desktop profile."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Quantum441';OUT=E/'normal-r4'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow import acceptance
def review():
    observation=read(E/'visual-observations-r4.json')
    identity=read(OUT/'plan.json')['normalExecutableSHA']
    assert observation['passed'] and observation['sha256']==identity and observation['directlyInspected']
    images=[]
    for h in (720,1080):
        receipt=OUT/f'rapid{h}.json';r=read(receipt)
        assert r['passed'] and r['pid'] is None and r['sha256']==identity
        for n in ('quantum-cockpit','quantum-braking','quantum-chain-exterior','surface-quantum'):
            p=Path(r['output'])/(n+'.png')
            assert observation['images'][str(p)]==sha(p)
            images.append(dict(height=h,state=n,path=str(p),sha256=sha(p),sourceReceipt=str(receipt)))
    assert len(observation['images'])==len(images)
    write(OUT/'visual-review.json',dict(observation,images=images))
    write(E/'originals-for-claude.json',dict(task='MAIN441',sha256=identity,images=images,ordinaryClient=True))
    p=read(OUT/'acceptance-plan.json');checks={}
    for name,kind in p['requiredChecks'].items():
        target=OUT/('workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json');flags=['/passed']
        if kind=='client':
            target=OUT/f'rapid{720 if name.endswith("720") else 1080}.json';flags+=['/realHullSweeps']
            key={'normal-entry':'normalEntry','transaction-recovery':'transactionRecovery','flight-handoff':'flightHandoff','cross-process-freight':'crossProcessFreight'}.get(name)
            if key:flags.append('/'+key)
        checks[name]=dict(receipt=str(target),sha256=sha(target),assertions=flags)
    write(OUT/'acceptance.json',dict(planSHA256=sha(OUT/'acceptance-plan.json'),checks=checks,visualReview=str(OUT/'visual-review.json')))
    write(OUT/'acceptance-verified.json',acceptance.verify(OUT,441))
    print('Ordinary MAIN441 accepted against the scoped plan.')
def desktop_receipt():
    installed=read(OUT/'installed.json');assert installed['installed'] and installed['version']==441
    prior=LAB/'Automation/Evidence/Specialization437/desktop-installation.json';r=read(prior)
    assert sha(Path(r['executable']))==read(OUT/'plan.json')['normalExecutableSHA']
    for link in r['links']:assert sha(Path(link['path']))==link['sha256']
    r.update(version=441,executableSha256=sha(Path(r['executable'])),programReceipt=str(OUT/'installed.json'),priorReceipt=str(prior),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r)
    print('Desktop program MAIN441; exact shortcut bytes and profile arguments retained.')
if __name__=='__main__':{'review':review,'desktop':desktop_receipt}[sys.argv[1]]()
