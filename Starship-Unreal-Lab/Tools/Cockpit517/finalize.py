import sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance
# Post-build receipt correction only: UE writes UTF-16 BOM JSON.
# Retain finish.py and the immutable build plan; verify the original native bytes.
def read(p):return json.loads(p.read_bytes())
O=E/'normal'
def review():
    note=read(E/'ordinary-visual-observations.json');note['reviewer']={'path':str(Path(__file__).resolve()),'sha256':sha(Path(__file__))};identity=read(O/'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['directlyInspected'] and note['sha256']==identity and note['benefitAtNormalDistance']
    images=[]
    for h in (720,1080):
        receipt=O/f'client{h}.json';r=read(receipt)
        assert r['passed'] and r['pid'] is None and not r['testOnly'] and r['sha256']==identity
        out=Path(r['output']);a=read(out/'phase-108.json');m=a['presentationMetrics']
        assert a['passed'] and m['normalEntry'] and m['installedAssets'] and m['meshesRestored'] and m['comparisonOnly']
        assert len(m['samples'])==4 and all(x['state']==m['samples'][0]['state'] for x in m['samples'])
        for state in ('approach-before','approach-after','seated-before','seated-after'):
            p=out/(state+'.png');assert note['images'][str(p)]==sha(p)
            images.append(dict(height=h,state=state,path=str(p),sha256=sha(p),sourceReceipt=str(receipt)))
    assert len(images)==len(note['images'])==8
    write(O/'visual-review.json',dict(note,images=images));checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        assertions=['/passed']
        if kind=='client':assertions.append('/normalEntry')
        if name=='focused-native':assertions+=['/nativeImportedAndReopened','/materialBindings','/geometryAndNormalsUnchanged','/protectedScreenBinding','/normalReused']
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=assertions)
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,517))
    write(E/'originals-for-claude.json',dict(task='MAIN517',ordinaryClient=True,sha256=identity,images=images,syntheticSave=True,fixedCamera=True,baselineMeshSwaps=True,candidateMeshRestored=True,manualFlightTest=False))
    print('P22 ordinary comparison accepted at 720/1080.')
def desktop():
    prior=L/'Automation/Evidence/Surface515/desktop-installation.json';r=read(prior)
    assert read(O/'installed.json')['installed']
    identity=read(O/'plan.json')['normalExecutableSHA'];assert sha(Path(r['executable']))==identity
    assert all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=517,executableSha256=identity,programReceipt=str(O/'installed.json'),priorReceipt=str(prior),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r);print('Desktop MAIN517 verified; shortcuts/save parameters unchanged.')
if __name__=='__main__':{'review':review,'desktop':desktop}[sys.argv[1]]()
