import sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance

def review():
    note=read(E/'ordinary-visual-observations.json');identity=read(O/'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['directlyInspected'] and note['sha256']==identity and note['benefitAtNormalDistance']
    note['reviewer']={'path':str(Path(__file__).resolve()),'sha256':sha(Path(__file__))}
    images=[]
    for h in (720,1080):
        receipt=O/f'client{h}.json';r=read(receipt)
        assert r['passed'] and r['pid'] is None and not r['testOnly'] and r['sha256']==identity
        out=Path(r['output']);a=read(out/'phase-108.json');m=a['presentationMetrics']
        assert a['passed'] and m['normalEntry'] and m['installedAssets'] and m['lightRestored'] and m['comparisonOnly']
        assert len(m['samples'])==6 and all(x['state']==m['samples'][0]['state'] for x in m['samples'])
        assert all(abs(x['candela']-(9.8 if x['after'] else 4.9))<.001 for x in m['samples'])
        for state in STATES:
            p=out/(state+'.png');assert note['images'][str(p)]==sha(p)
            images.append(dict(height=h,state=state,path=str(p),sha256=sha(p),sourceReceipt=str(receipt)))
    assert len(images)==len(note['images'])==12
    write(O/'visual-review.json',dict(note,images=images));checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        assertions=['/passed']
        if kind=='client':assertions.append('/normalEntry')
        if name=='focused-native':
            p=E/'terminal/shipping/1080/phase-108.json'
            assertions+=['/presentationMetrics/normalEntry','/presentationMetrics/installedAssets','/presentationMetrics/lightRestored']
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=assertions)
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,521))
    write(E/'originals-for-claude.json',dict(task='MAIN521',ordinaryClient=True,sha256=identity,images=images,syntheticSave=True,fixedCamera=True,baselineCandela=4.9,candidateCandela=9.8,lightRestored=True,manualFlightTest=False))
    print('C03 cockpit light comparison accepted at 720/1080.')

def desktop():
    prior=L/'Automation/Evidence/Closure519/desktop-installation.json';r=read(prior)
    assert read(O/'installed.json')['installed']
    identity=read(O/'plan.json')['normalExecutableSHA'];assert sha(Path(r['executable']))==identity
    assert all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=521,executableSha256=identity,programReceipt=str(O/'installed.json'),priorReceipt=str(prior),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r);print('Desktop MAIN521 verified; shortcuts/save parameters unchanged.')
if __name__=='__main__':{'review':review,'desktop':desktop}[sys.argv[1]]()
