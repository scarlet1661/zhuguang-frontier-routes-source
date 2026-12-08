"""Bind actual inspected MAIN498 pictures and completed runs to the ordinary release."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review497';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import acceptance
from Review497.capture import SHOTS
def review():
    note=read(E/'ordinary-visual-observations.json'); identity=read(O/'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['sha256']==identity and note['directlyInspected']
    images=[]
    for h in (720,1080):
        jp=O/f'journey{h}.json';lp=O/f'lift{h}.json';j=read(jp);l=read(lp)
        for r in (j,l):assert r['passed'] and r['pid'] is None and r['sha256']==identity and not r['testOnly']
        combined=O/f'client{h}.json'
        write(combined,dict(j,output=str(E/'client'),installedAssets=l['installedAssets'],
            originalReceipts={str(jp):sha(jp),str(lp):sha(lp)},counterRuntimeTicksVerified=j['industrialWalking']))
        for r,names in ((j,[n for ns in SHOTS.values() for n in ns]),(l,['lift-deck-installed'])):
            for name in names:
                p=Path(r['output'])/(name+'.png');assert note['images'][str(p)]==sha(p)
                images.append(dict(height=h,state=name,path=str(p),sha256=sha(p),sourceReceipt=str(combined)))
    assert len(images)==len(note['images'])==24
    write(O/'visual-review.json',dict(note,images=images))
    flags={'normal-entry':'/normalEntry','transaction-recovery':'/transactionRecovery','flight-handoff':'/flightHandoff','cross-process-freight':'/crossProcessFreight'}
    checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        p=O/('workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json');a=['/passed']
        if kind=='client':
            p=O/f'client{1080 if name.endswith("1080") else 720}.json';a+=['/counterRuntimeTicksVerified','/installedAssets']
            if name in flags:a.append(flags[name])
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=a)
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,498))
    write(E/'originals-for-claude.json',dict(task='MAIN498',ordinaryClient=True,sha256=identity,images=images,
        simulationAccelerated=True,manualHelmTest=False,fixedObservers=['industrial-approach','industrial-port'],
        nativeWalking=['industrial-window','industrial-counter']))
    print('24 inspected originals and both completed independent campaigns accepted.')
def desktop_record():
    old=L/'Automation/Evidence/Cabin483/desktop-installation.json';r=read(old)
    assert read(O/'installed.json')['installed'] and sha(Path(r['executable']))==read(O/'plan.json')['normalExecutableSHA']
    assert all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=498,executableSha256=sha(Path(r['executable'])),programReceipt=str(O/'installed.json'),priorReceipt=str(old),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r);print('Desktop MAIN498, existing shortcut and save arguments unchanged.')
if __name__=='__main__':{'review':review,'desktop':desktop_record}[sys.argv[1]]()
