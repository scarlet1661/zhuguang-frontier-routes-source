import sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance
O=E/'normal'

def review():
    note=read(E/'ordinary-visual-observations.json');identity=read(O/'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['directlyInspected'] and note['sha256']==identity and note['benefitAtNormalDistance']
    images=[]
    for h in (720,1080):
        receipt=O/f'client{h}.json';r=read(receipt)
        assert r['passed'] and r['pid'] is None and not r['testOnly'] and r['sha256']==identity
        out=Path(r['output']);m=read(out/'phase-108.json')['presentationMetrics']
        baseline=read(L/f'Automation/Evidence/Cabin526/terminal/shipping/{h}/phase-108.json')['presentationMetrics']
        assert m['normalEntry'] and m['installedAssets'] and len(m['meshes'])==2
        assert len(m['samples'])==3 and all(x['state']==m['samples'][0]['state'] for x in m['samples'])
        # The already published comparison used exactly these ship-local views.
        for now,old in zip(m['samples'],baseline['samples']):
            assert all(now[k]==old[k] for k in ('file','camera','rotation','fov','state'))
        for state in STATES:
            p=out/(state+'.png');assert note['images'][str(p)]==sha(p)
            images.append(dict(height=h,state=state,path=str(p),sha256=sha(p),sourceReceipt=str(receipt)))
    assert len(images)==len(note['images'])==6
    write(O/'visual-review.json',dict(note,images=images));checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        assertions=['/passed']
        if kind=='client':assertions.append('/normalEntry')
        if name=='focused-native':assertions+=['/nativeImportedAndReopened','/oldSceneRowsUnchanged']
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=assertions)
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,529))
    write(E/'originals-for-claude.json',dict(task='MAIN529',ordinaryClient=True,sha256=identity,images=images,syntheticSave=True,fixedCamera=True,baselineSource='Cabin526/originals-for-claude.json',baselineCamerasAndStatesEqual=True,manualFlightTest=False))
    print('P26/P27 ordinary comparison accepted at 720/1080.')

def desktop():
    prior=L/'Automation/Evidence/Cabin526/desktop-installation.json';r=read(prior)
    assert read(O/'installed.json')['installed']
    identity=read(O/'plan.json')['normalExecutableSHA'];assert sha(Path(r['executable']))==identity
    assert all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=529,executableSha256=identity,programReceipt=str(O/'installed.json'),priorReceipt=str(prior),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r)
    print('Desktop MAIN529 verified; shortcuts and save parameters unchanged.')

if __name__=='__main__':{'review':review,'desktop':desktop}[sys.argv[1]]()
