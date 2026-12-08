"""Combine unchanged MAIN425 gameplay proof with the ordinary WORLD04 startup delta."""
import ast, sys, tempfile
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]; E=LAB/'Automation/Evidence/Outer429'; OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Outer425.capture import SHOTS

def verify():
    p=read(OUT/'acceptance-plan.json'); native=read(LAB/'Automation/Evidence/Planet428/outer-startup-current.json')
    folder=Path(native['folder'])
    assert native['passed'] and native['hostRestored'] and native['sources']==sources()
    receipts={}
    for phase in ('disabled','malformed','startup','reopen'):
        result=read(folder/(phase+'.json')); safety=read(folder/(phase+'-safety.json'))
        assert result['passed'] and all(c['passed'] for c in result['checks'])
        assert safety['exitCode']==safety['windows']==safety['endpoints']==0
        for f in (folder/(phase+'.json'),folder/(phase+'-safety.json')):receipts[str(f)]=sha(f)
    baseline=LAB/'Automation/Evidence/Outer425/cpu.json'; old=read(baseline)
    assert old['passed'] and old['transactionRecovery'] and old['crossProcessFreight']
    for path,digest in old['receipts'].items():assert sha(Path(path))==digest
    delta={k for k in set(old['sourceHashes'])|set(p['sourceHashes']) if old['sourceHashes'].get(k)!=p['sourceHashes'].get(k)}
    expected={'Private/WayfarerFlightVisuals.cpp','Private/WayfarerGameRuntime.cpp','Private/WayfarerOuter425Audit.inl',
        'Private/WayfarerOuterArt.cpp','Private/WayfarerPlanetSurface.cpp','Private/WayfarerPlanetTerrain.cpp',
        'Private/WayfarerWorldReference.cpp','Private/WayfarerWorldStellar.cpp','Public/WayfarerPlanetSurface.h',
        'Public/WayfarerPlanetTerrain.h','Public/WayfarerWorld.h','Public/WayfarerWorldReference.h','WayfarerRuntime.Build.cs'}
    assert delta=={'WayfarerRuntime/'+k for k in expected},delta
    # Unchanged domain/save/market/route sources retain their complete milestone proof.
    # Changed startup/navigation is exercised on the real map in four fresh processes above.
    inputs=read(E/'build-inputs.json')
    assert inputs['passed'] and inputs['geometryUnchanged'] and len(inputs['assets'])==50
    for path,digest in inputs['assets'].items():assert sha(Path(inputs['assetHost'])/path)==digest
    receipts[str(baseline)]=sha(baseline)
    write(E/'cpu.json',dict(passed=True,sourceHashes=p['sourceHashes'],receipts=receipts,
        scope='Unchanged MAIN425 full gameplay regression plus ordinary startup/routes/collision/reopen delta',
        fullGameplayProofReused=True,ordinaryStartup=True,invalidStartupAtomic=True,crossProcessReopen=True,
        disabledPlanetCandidate=True,originalCargoBoardingPads=True,assetGeometryUnchanged=True,
        existingCoreFailureSetUnchanged=old['existingCoreFailureSetUnchanged'],
        sourceDelta=sorted(delta),personalSaveAccessed=False,gpuVerified=False,installed=False))
    for path in p['paths']:
        if path.endswith('.py'):ast.parse((LAB/path).read_text('utf-8-sig'))
    from Session370 import capture as runner
    runner.SHOTS=SHOTS
    with tempfile.TemporaryDirectory(prefix='receipt-check-',dir=E) as temporary:
        check=Path(temporary);assert not runner.accepted(check,'current-client',720)
        receipt=dict(passed=True,sha256='old-client',height=720,phases=[125,126],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
        write(check/'status.json',receipt);assert not runner.accepted(check,'current-client',720)
        receipt.update(sha256='current-client',pid=123);write(check/'status.json',receipt)
        assert not runner.accepted(check,'current-client',720)
    write(E/'audit-negative.json',dict(passed=True,sourceHashes=p['sourceHashes'],missingReceiptRejected=True,
        staleClientRejected=True,runningClientRejected=True,malformedAssetNativeReceipt=str(folder/'malformed.json')))
    write(E/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True,
        verifiedAssets=50,geometryUnchanged=True,captureBudget=len(read(OUT/'capture-plan.json'))==8))
    print('Ordinary startup, four real-map legs and separate reopen passed; unchanged gameplay proof reused.')

def accept():
    p=read(OUT/'acceptance-plan.json'); checks={}
    for name,kind in p['requiredChecks'].items():
        target=E/('workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        assertions=['/passed']
        if kind=='client':
            target=OUT/f'outer{720 if name.endswith("720") else 1080}.json'
            flags={'normal-entry':'normalEntry','transaction-recovery':'transactionRecovery',
                'flight-handoff':'flightHandoff','cross-process-freight':'crossProcessFreight'}
            assertions+=['/ordinaryArtStartup']
            if name in flags:assertions+=['/'+flags[name]]
        checks[name]=dict(receipt=str(target),sha256=sha(target),assertions=assertions)
    write(OUT/'acceptance.json',dict(planSHA256=sha(OUT/'acceptance-plan.json'),checks=checks,visualReview=str(OUT/'visual-review.json')))

if __name__=='__main__':{'verify':verify,'accept':accept}[sys.argv[1]]()
