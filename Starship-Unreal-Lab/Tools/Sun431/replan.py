"""Correct the capture harness without changing or rebuilding the ordinary client."""
import copy,sys
from pathlib import Path
from unittest.mock import patch
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Sun431'
OLD=E/'normal';OUT=E/'normal-r1'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan,acceptance

def prepare():
    assert not OUT.exists(),'Keep prior revision immutable'
    old=read(OLD/'acceptance-plan.json');built=read(OLD/'plan.json');static=read(OLD/'static.json')
    assert built['version']==431 and built['hostRestored'] and not built['testOnly']
    current=plan.create(old['paths'],task=old['task'],publish=True,baseline=old['baseline']['path'],scope_review=old['scopeReview'],**old['options'])
    assert {k:v for k,v in old.items() if k!='inputs'}=={k:v for k,v in current.items() if k!='inputs'}
    delta=sorted(k for k in current['inputs'] if current['inputs'][k]!=old['inputs'][k])
    assert delta==['Tools/Session370/capture.py','Tools/Sun431/capture.py']
    assert static['sourceHashes']==current['sourceHashes']
    write(OUT/'acceptance-plan.json',current);write(OUT/'capture-plan.json',read(OLD/'capture-plan.json'))
    lock=acceptance.freeze(OUT,431)
    # The original build still names its original frozen plan, intentionally.
    write(OUT/'plan.json',built);write(OUT/'static.json',static)
    names=['acceptance-plan.json','capture-plan.json','acceptance-lock.json','plan.json','static.json']
    write(OUT/'build-reuse.json',dict(originalEvidence=str(OLD),originalFiles={n:sha(OLD/n) for n in names},
        planSHA256=lock['planSHA256'],changedCaptureInputs=delta,
        reason='Register MAIN431 ordinary capture and explicit outer-region fixture flag; no program/source/config/resource change.'))
    acceptance.verify_build_binding(OUT,431,current,lock,built,static)
    results={'sameProgramAccepted':True}
    for field,value in [('sourceHashes',{}),('configHashes',{}),('requiredChecks',{}),('captureBudget',{})]:
        bad=copy.deepcopy(current);bad[field]=value
        try:acceptance.verify_build_binding(OUT,431,bad,lock,built,static)
        except ValueError:results[field+'ChangeRejected']=True
        else:raise AssertionError(field)
    bad=copy.deepcopy(current);bad['inputs']['Tools/UI298/release.py']='wrong'
    try:acceptance.verify_build_binding(OUT,431,bad,lock,built,static)
    except ValueError:results['packagerChangeRejected']=True
    else:raise AssertionError('packager')
    for label,b,s in [('binaryReceipt',dict(built,normalExecutableSHA='wrong'),static),('staticReceipt',built,dict(static,hashes={}))]:
        try:acceptance.verify_build_binding(OUT,431,current,lock,b,s)
        except ValueError:results[label+'ChangeRejected']=True
        else:raise AssertionError(label)
    from Sun431 import capture
    from Session370 import capture as runner
    assert runner.campaign_flags(431)==runner.campaign_flags(425)==['-WayfarerOuter425']
    assert runner.campaign_flags(424)==['-WayfarerProgression424'] and not runner.campaign_flags(405)
    # Exercise real candidate and source admission, then stop before GPU/process creation.
    with patch.object(runner,'gate',return_value=(None,dict(eligibleForSustainedGate=False))):
        assert capture.run(720)['deferred'] and capture.run(1080)['deferred']
    results.update(currentCandidateAdmittedWithoutLaunch=True,explicitRegionalFlag=True)
    write(OUT/'workflow-tests.json',dict(passed=True,inputHashes=current['inputs'],checks=results,
        noClientLaunched=True,programUnchanged=True,ordinaryClientSHA256=built['normalExecutableSHA'],
        tools={str(p.relative_to(LAB)):sha(p) for p in [Path(__file__),LAB/'Tools/Workflow/acceptance.py']}))
    print('Capture-only revision verified; same ordinary EXE '+built['normalExecutableSHA'])

def accept():
    p=read(OUT/'acceptance-plan.json');checks={}
    for name,kind in p['requiredChecks'].items():
        target=OUT/'workflow-tests.json' if name=='workflow-tests' else E/('audit-negative.json' if name=='audit-negative' else 'cpu.json')
        assertions=['/passed']
        if kind=='client':
            target=OUT/f'outer{720 if name.endswith("720") else 1080}.json'
            assertions+=['/ordinaryArtStartup']
            field={'normal-entry':'normalEntry','transaction-recovery':'transactionRecovery','flight-handoff':'flightHandoff','cross-process-freight':'crossProcessFreight'}.get(name)
            if field:assertions+=['/'+field]
        checks[name]=dict(receipt=str(target),sha256=sha(target),assertions=assertions)
    write(OUT/'acceptance.json',dict(planSHA256=sha(OUT/'acceptance-plan.json'),checks=checks,visualReview=str(OUT/'visual-review.json')))

if __name__=='__main__':{'prepare':prepare,'accept':accept}[sys.argv[1]]()
