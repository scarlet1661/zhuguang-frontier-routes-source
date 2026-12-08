"""Release the reviewed regional art with its star-aligned scene light; reuse unchanged proof."""
import ast,sys,tempfile
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Sun431';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow import plan
from Outer425.capture import SHOTS

def prepare():
    native=read(E/'native-current.json');folder=Path(native['folder'])
    assert native['passed'] and native['hostRestored'] and native['sources']==sources()
    result=read(folder/'sun.json');safety=read(folder/'sun-safety.json')
    assert result['passed'] and all(c['passed'] for c in result['checks'])
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    prior=LAB/'Automation/Evidence/Outer429/cpu.json';proof=read(prior)
    assert proof['passed'] and proof['ordinaryStartup'] and proof['crossProcessReopen']
    for path,digest in proof['receipts'].items():assert sha(Path(path))==digest
    previous=read(LAB/'Automation/Evidence/Outer429/normal/acceptance-plan.json')['sourceHashes']
    current=plan.source_hashes()
    changed={n for n in set(previous)|set(current) if previous.get(n)!=current.get(n)}
    assert changed=={'WayfarerRuntime/Private/WayfarerFlightVisuals.cpp','WayfarerRuntime/Public/WayfarerFlightVisuals.h'},changed
    baseline='Automation/Evidence/Outer425/normal/static.json';old=read(LAB/baseline)['sourceHashes']
    paths=[str(plan.SOURCE/n) for n in sorted(set(old)|set(current)) if old.get(n)!=current.get(n)]
    paths += ['Plugins/WayfarerRuntime/WayfarerRuntime.uplugin','Tools/UI298/release.py',
        'Tools/Planet428/verify.py','Tools/Outer429/capture.py','Tools/Session370/capture.py',
        'Tools/Sun431/release.py','Tools/Sun431/native.inl','Tools/Sun431/capture.py',
        'Automation/Evidence/Outer429/build-inputs.json','Automation/Evidence/Outer429/content/World428/Data/assembly.json']
    scope='MAIN429 reviewed normal WORLD04 startup plus two-source scene-sun alignment. Same star position/location frame/ship attitude as celestial rendering; no photometry, material, navigation, save or market changes. Reuse MAIN429 actual-map startup/routes/reopen and MAIN425 full gameplay proof; native MAIN431 actual-map light directions, free look/freeze/invalid frames and teardown. Ordinary client two processes per resolution completes the first new-region milestone with four representative images per resolution. Planet surface remains disabled. No new art candidates installed.'
    p=plan.create(paths,task='MAIN431',publish=True,impacts=['core','navigation','visual'],surfaces=2,baseline=baseline,scope_review=scope)
    write(OUT/'acceptance-plan.json',p)
    write(OUT/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for names in SHOTS.values() for n in names])
    receipts={str(x):sha(x) for x in [prior,folder/'sun.json',folder/'sun-safety.json',E/'native-current.json']}
    write(E/'cpu.json',dict(passed=True,sourceHashes=current,receipts=receipts,
        scope=scope,reusedRegionalProof=True,ordinaryStartup=True,crossProcessReopen=True,
        sunAligned=True,photometryPreserved=True,teardownRestored=True,sourceDeltaFrom429=sorted(changed),
        existingCoreFailureSetUnchanged=proof['existingCoreFailureSetUnchanged'],personalSaveAccessed=False,gpuVerified=False,installed=False))
    for path in paths:
        if path.endswith('.py'):ast.parse((LAB/path).read_text('utf-8-sig'))
    from Session370 import capture as runner
    runner.SHOTS=SHOTS
    with tempfile.TemporaryDirectory(prefix='receipt-',dir=E) as tmp:
        target=Path(tmp);assert not runner.accepted(target,'new',720)
        r=dict(passed=True,sha256='old',height=720,phases=[125,126],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
        write(target/'status.json',r);assert not runner.accepted(target,'new',720)
        r.update(sha256='new',pid=123);write(target/'status.json',r);assert not runner.accepted(target,'new',720)
    write(E/'audit-negative.json',dict(passed=True,sourceHashes=current,staleMissingRunningRejected=True,
        invalidSunFramePreserved=all(x['passed'] for x in result['checks'] if 'invalid frame' in x['name'])))
    assets=read(LAB/'Automation/Evidence/Outer429/build-inputs.json')
    assert assets['passed'] and all(sha(Path(assets['assetHost'])/n)==h for n,h in assets['assets'].items())
    write(E/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True,verifiedAssets=len(assets['assets']),captureCount=8))
    print('MAIN431 prepared: same regional resources, two-source lighting delta; CPU passed, ordinary GPU acceptance pending.')

def accept():
    from Outer429 import evidence
    evidence.E=E;evidence.OUT=OUT;evidence.accept()

if __name__=='__main__':{'prepare':prepare,'accept':accept}[sys.argv[1]]()
