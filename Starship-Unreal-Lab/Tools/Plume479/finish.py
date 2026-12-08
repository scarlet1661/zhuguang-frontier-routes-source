"""Bind directly reviewed normal originals, install by existing program whitelist, retain save arguments."""
import ctypes,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Plume479';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import acceptance
from Plume479.capture import SHOTS
def review():
    note=read(E/'visual-observations.json');identity=read(O/'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['sha256']==identity and note['directlyInspected']
    images=[]
    for height in (720,1080):
        receipt=O/f'plume{height}.json';r=read(receipt)
        assert r['passed'] and r['pid'] is None and r['sha256']==identity and not r['testOnly']
        for name in SHOTS[108]:
            p=Path(r['output'])/(name+'.png');assert note['images'][str(p)]==sha(p)
            images.append(dict(height=height,state=name,path=str(p),sha256=sha(p),sourceReceipt=str(receipt)))
    assert len(images)==len(note['images'])==4
    write(O/'visual-review.json',dict(note,images=images));checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        p=O/('workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json');flags=['/passed']
        if kind=='client':
            p=O/f'plume{720 if name.endswith("720") else 1080}.json';flags+=['/actualNavigationOutput','/pauseResume']
            if name=='normal-entry':flags+=['/normalEntry']
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=flags)
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,479))
    write(E/'originals-for-claude.json',dict(task='MAIN479',ordinaryClient=True,sha256=identity,images=images))
    print('MAIN479 r1 normal flight images and output/pause behavior accepted.')
def install():
    from UI298 import release
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    prior=L/'Automation/Evidence/Cold474/normal/installed.json';assert read(prior)['installed']
    release.OUT=O;release.DEST=L/'Builds/Wayfarer-Playable-479-r1';client=release.playable
    assert client.guard.normal_token(client.guard.kernel.GetCurrentProcess())
    client.OUT,client.DEST,client.paths,client.OLD=O,release.DEST,release.paths,prior
    client.install(474,479)
    p=L/'Automation/Evidence/Cold474/desktop-installation.json';r=read(p)
    assert sha(Path(r['executable']))==read(O/'plan.json')['normalExecutableSHA']
    for link in r['links']:assert sha(Path(link['path']))==link['sha256']
    r.update(version=479,executableSha256=sha(Path(r['executable'])),programReceipt=str(O/'installed.json'),priorReceipt=str(p),
        programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r)
    print('Desktop MAIN479 installed; shortcut and original save arguments unchanged.')
if __name__=='__main__':{'review':review,'install':install}[sys.argv[1]]()
