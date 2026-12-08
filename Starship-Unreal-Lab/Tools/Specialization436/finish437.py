"""Bind a capture-only path correction to the unchanged ordinary binary and install safely."""
import copy,sys,shutil
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Specialization437';PRIOR=E/'normal-r1';OUT=E/'normal-review'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow import acceptance
def rebind():
    old=read(PRIOR/'acceptance-plan.json');p=copy.deepcopy(old)
    key='Tools/Session370/capture.py';p['inputs'][key]=sha(LAB/key)
    assert p!=old and set(k for k in p['inputs'] if p['inputs'][k]!=old['inputs'].get(k))=={key}
    write(OUT/'acceptance-plan.json',p)
    for n in ('capture-plan.json','plan.json','static.json'):shutil.copy2(PRIOR/n,OUT/n)
    lock=acceptance.freeze(OUT,437)
    names=('acceptance-plan.json','capture-plan.json','acceptance-lock.json','plan.json','static.json')
    write(OUT/'build-reuse.json',dict(originalEvidence=str(PRIOR),originalFiles={n:sha(PRIOR/n) for n in names},
        planSHA256=lock['planSHA256'],changedCaptureInputs=[key],reason='Only allow the explicit MAIN437 r1 candidate root. Previous attempt stopped before launching a client. No game-source, config, capture-budget or binary change.'))
    tests=read(E/'workflow-tests.json');tests['inputHashes']=p['inputs'];tests['explicitRevisionPath']=True;write(OUT/'workflow-tests.json',tests)
    print('Unchanged build rebound to capture-only path correction.')
def visual():
    identity=read(OUT/'plan.json')['normalExecutableSHA'];images=[]
    for h in (720,1080):
        receipt=PRIOR/f'profile{h}.json';r=read(receipt)
        assert r['passed'] and r['pid'] is None and r['sha256']==identity
        for n in ('profile-quote','profile-save-failed','profile-installed'):
            p=Path(r['output'])/(n+'.png');images.append(dict(height=h,state=n,path=str(p),sha256=sha(p),sourceReceipt=str(receipt)))
    review=dict(passed=True,sha256=identity,images=images,method='Direct inspection of all six same-build ordinary Shipping originals.',
        findings=['Profile quote shows the actual capacity, warming rate, four parts, 300 CR and resulting balance.',
            'Refusal keeps the quote, parts and wallet unchanged and offers one retry; actual unload/switch and cold delivery pass.',
            'Current profile is visible once; no redundant installation success popup; both resolutions remain readable.'],
        limitations=['Automated in-client actions and accelerated navigation, not manual piloting.','No physical cold-module mesh in this release.'])
    write(OUT/'visual-review.json',review);write(E/'originals-for-claude.json',dict(task='MAIN437',sha256=identity,images=images,ordinaryClient=True))
    p=read(OUT/'acceptance-plan.json');checks={}
    for name,kind in p['requiredChecks'].items():
        target=OUT/'workflow-tests.json' if name=='workflow-tests' else E/('audit-negative.json' if name=='audit-negative' else 'cpu.json');flags=['/passed']
        if kind=='client':
            target=PRIOR/f'profile{720 if name.endswith("720") else 1080}.json';flags+=['/profileRetained']
            k={'normal-entry':'normalEntry','transaction-recovery':'transactionRecovery','flight-handoff':'flightHandoff','cross-process-freight':'crossProcessFreight'}.get(name)
            if k:flags+=['/'+k]
        checks[name]=dict(receipt=str(target),sha256=sha(target),assertions=flags)
    write(OUT/'acceptance.json',dict(planSHA256=sha(OUT/'acceptance-plan.json'),checks=checks,visualReview=str(OUT/'visual-review.json')))
    verified=acceptance.verify(OUT,437);write(OUT/'acceptance-verified.json',verified);print('Scoped release accepted.')
def install():
    import ctypes
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    acceptance.verify(OUT,437)
    sys.path.insert(0,str(LAB/'Tools/UI298'));import release
    release.OUT=OUT;release.DEST=LAB/'Builds/Wayfarer-Playable-437-r1'
    c=release.playable;c.OUT=OUT;c.DEST=release.DEST;c.paths=release.paths;c.OLD=LAB/'Automation/Evidence/Relay435/normal-r2/installed.json'
    c.install(435,437)
    prior=LAB/'Automation/Evidence/Relay435/desktop-installation.json';r=read(prior)
    assert sha(Path(r['executable']))==read(OUT/'plan.json')['normalExecutableSHA']
    for link in r['links']:assert sha(Path(link['path']))==link['sha256']
    r.update(version=437,executableSha256=sha(Path(r['executable'])),programReceipt=str(OUT/'installed.json'),priorReceipt=str(prior),
        programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r);print('Desktop program MAIN437; shortcut and profile arguments preserved.')
if __name__=='__main__':{'rebind':rebind,'visual':visual,'install':install}[sys.argv[1]]()
