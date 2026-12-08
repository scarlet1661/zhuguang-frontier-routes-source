"""Review current ordinary images, install verification, and MAIN515 closeout."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Surface515';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import acceptance


def review():
    note=read(E/'ordinary-visual-observations.json');identity=read(O/'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['directlyInspected'] and note['sha256']==identity and note['benefitAtNormalDistance']
    images=[]
    for h in (720,1080):
        receipt=O/f'client{h}.json';r=read(receipt)
        assert r['passed'] and r['pid'] is None and not r['testOnly'] and r['sha256']==identity
        out=Path(r['output']);a=read(out/'phase-108.json');m=a['presentationMetrics']
        assert a['passed'] and m['normalEntry'] and m['installedAssets'] and m['meshesRestored'] and m['comparisonOnly']
        assert len(m['samples'])==2 and all(x['state']==m['samples'][0]['state'] for x in m['samples'])
        for state in ('aisle-before','aisle-after'):
            p=out/(state+'.png');assert note['images'][str(p)]==sha(p)
            images.append(dict(height=h,state=state,path=str(p),sha256=sha(p),sourceReceipt=str(receipt)))
    assert len(images)==len(note['images'])==4
    write(O/'visual-review.json',dict(note,images=images))
    checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        assertions=['/passed']
        if kind=='client':assertions.append('/normalEntry')
        if name=='focused-native':assertions+=['/nativeImportedAndReopened','/materialBindings','/aoUnchanged']
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=assertions)
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,515))
    write(E/'originals-for-claude.json',dict(task='MAIN515',ordinaryClient=True,sha256=identity,images=images,
        syntheticSave=True,fixedCamera=True,baselineMeshSwaps=True,candidateMeshRestored=True,manualFlightTest=False,
        scope='Aisle viewpoint at two resolutions; same light/geometry, camera collision shortened when necessary.'))
    print('P21 ordinary comparison accepted at 720/1080.')


def desktop():
    prior=L/'Automation/Evidence/Surface514/desktop-installation.json';r=read(prior)
    assert read(O/'installed.json')['installed']
    identity=read(O/'plan.json')['normalExecutableSHA'];assert sha(Path(r['executable']))==identity
    assert all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=515,executableSha256=identity,programReceipt=str(O/'installed.json'),priorReceipt=str(prior),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r);print('Desktop MAIN515 verified; original shortcuts/save parameters unchanged.')


if __name__=="__main__": {"review":review,"desktop":desktop}[sys.argv[1]]()
