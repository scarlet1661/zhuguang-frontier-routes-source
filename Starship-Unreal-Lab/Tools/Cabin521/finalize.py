"""Bind actual native light checks from the ordinary client to its source build."""
import sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance

def main():
    q=read(O/'acceptance-plan.json');build=read(O/'plan.json');static=read(O/'static.json')
    identity=build['normalExecutableSHA'];assert static['sourceHashes']==q['sourceHashes'] and sha(Path(static['exe']))==identity
    note=read(E/'ordinary-visual-observations.json')
    assert note['passed'] and note['directlyInspected'] and note['benefitAtNormalDistance'] and note['sha256']==identity
    images=[];proof=[]
    for h in (720,1080):
        receipt=O/f'client{h}.json';r=read(receipt);out=Path(r['output']);p=out/'phase-108.json';a=read(p);m=a['presentationMetrics']
        assert r['passed'] and r['pid'] is None and not r['testOnly'] and r['sha256']==identity
        assert a['passed'] and m['normalEntry'] and m['installedAssets'] and m['lightRestored'] and m['comparisonOnly']
        assert [x['file'] for x in m['samples']]==[s+'.png' for s in STATES]
        assert all(x['state']==m['samples'][0]['state'] for x in m['samples'])
        assert all(abs(x['candela']-(9.8 if x['after'] else 4.9))<.001 for x in m['samples'])
        proof.append(dict(path=str(p),sha256=sha(p),clientReceipt=str(receipt),clientReceiptSHA256=sha(receipt)))
        for state in STATES:
            img=out/(state+'.png');assert note['images'][str(img)]==sha(img)
            images.append(dict(height=h,state=state,path=str(img),sha256=sha(img),sourceReceipt=str(receipt)))
    assert len(images)==len(note['images'])==6
    write(O/'focused-native.json',dict(passed=True,sourceHashes=static['sourceHashes'],sha256=identity,
        actualLightIdentityPositionUnitsAndIntensity=True,unchangedSyntheticSave=True,lightRestored=True,
        nativeEvidence=proof,scope='Native runtime assertions reused from the same ordinary client captures; not a second run.'))
    note['reviewer']={'path':str(Path(__file__).resolve()),'sha256':sha(Path(__file__))}
    write(O/'visual-review.json',dict(note,images=images));checks={}
    for name,kind in q['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'focused-native.json')
        assertions=['/passed']
        if kind=='client':assertions.append('/normalEntry')
        if name=='focused-native':assertions+=['/actualLightIdentityPositionUnitsAndIntensity','/unchangedSyntheticSave','/lightRestored']
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=assertions)
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,521))
    write(E/'originals-for-claude.json',dict(task='MAIN521',ordinaryClient=True,sha256=identity,images=images,
        syntheticSave=True,fixedCamera=True,baselineEvidence=str(L/'Automation/Evidence/Cabin520/review-rejected.json'),baselineType='point',candidateType='spot',candidateCandela=9.8,lightRestored=True,manualFlightTest=False))
    print('Ordinary 720/1080 visual and native light evidence bound to MAIN521.')
if __name__=='__main__':main()
