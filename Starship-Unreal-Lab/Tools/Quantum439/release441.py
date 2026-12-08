"""Scoped MAIN441 release; prior native evidence reused only for unchanged gameplay source."""
import ast,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Quantum441';OUT=E/'normal-r1'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow import plan
from Quantum439.capture441 import SHOTS
def prepare():
    n=read(LAB/'Automation/Evidence/Quantum439/native-current.json');folder=Path(n['folder']);now=sources()
    assert n['passed'] and n['hostRestored']
    changed={p for p in set(now)|set(n['sources']) if now.get(p)!=n['sources'].get(p)}
    fix=read(E/'compile-r1/delta.json');assert fix['passed'] and not fix['gameplayBodyChanged']
    exempt={'Private/WayfarerPackageAudit.cpp','Private/WayfarerRapid441Audit.inl'}
    assert changed==set(fix['changes']),changed
    for key,r in fix['changes'].items():
        assert now[key]==r['after']
        if key not in exempt:
            assert r['before']==n['sources'][key] and r['ownHeaderFirst'] and r['followingBytesUnchanged']
    receipts={}
    for phase in ('journey','reopen','save-core'):
        r=read(folder/(phase+'.json'));s=read(folder/(phase+'-safety.json'))
        assert r['passed'] and s['exitCode']==s['windows']==s['endpoints']==0
        for p in (folder/(phase+'.json'),folder/(phase+'-safety.json')):receipts[str(p)]=sha(p)
    comparison=read(folder/'core-comparison.json');assert all(v['passed'] or v['failures']==v['baselineFailures'] for v in comparison.values())
    for name in ('core-comparison.json','baseline-provenance.json','all-departure-timing.json','routes.json'):receipts[str(folder/name)]=sha(folder/name)
    baseline='Automation/Evidence/Specialization437/normal-r1/static.json'
    current=plan.source_hashes();previous=read(LAB/baseline)['sourceHashes']
    paths=[str(plan.SOURCE/n) for n,h in current.items() if previous.get(n)!=h]
    paths += [p.relative_to(LAB).as_posix() for p in Path(__file__).parent.iterdir() if p.suffix in ('.py','.inl')]
    paths+=['Tools/Session370/capture.py','Tools/UI298/release.py']
    scope='Versioned rapid quantum after original swept launch. Canonical quantum may pass matter, safe entry/exit/manual sweep retained, automatic range subdivision without repeated charges or new fees. Existing saved route versions stay unchanged. Cross-process synthetic outer-supply freight, X safe stop/C resume, pause/refused checkpoint retry, actual outer berth and surface return freight; normal-time station/surface launch, other travel accelerated. Four frames per resolution. Published437 baseline transit failures are unchanged and explicitly retained. No new art/UI overhaul or personal save access.'
    p=plan.create(paths,task='MAIN441',publish=True,impacts=['core','navigation','visual'],surfaces=2,baseline=baseline,scope_review=scope)
    write(OUT/'acceptance-plan.json',p);write(OUT/'capture-plan.json',[dict(height=h,state=name) for h in (720,1080) for names in SHOTS.values() for name in names])
    receipts[str(E/'compile-r1/delta.json')]=sha(E/'compile-r1/delta.json')
    write(OUT/'cpu.json',dict(passed=True,sourceHashes=current,receipts=receipts,scope=scope,transactionRecovery=True,crossProcessReopen=True,noNewSharedCoreFailures=True,existingCoreFailures=comparison,nativeSourceDelta=sorted(changed),nativeReuseLimit='Own-header include-prefix reorder only; compiled ordinary client must validate actual behavior. Audit additions are separately exercised.',gpuVerified=False,installed=False))
    for path in paths:
        if path.endswith('.py'):ast.parse((LAB/path).read_text('utf-8-sig'))
    from Session370 import capture as runner
    runner.SHOTS=SHOTS;assert runner.campaign_flags(441)==['-WayfarerRapid441']
    with tempfile.TemporaryDirectory(prefix='receipt-',dir=E) as temp:
        target=Path(temp);assert not runner.accepted(target,'new',720)
        r=dict(passed=True,sha256='old',height=720,phases=list(SHOTS),pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
        write(target/'status.json',r);assert not runner.accepted(target,'new',720)
        r.update(sha256='new',pid=123);write(target/'status.json',r);assert not runner.accepted(target,'new',720)
    write(OUT/'audit-negative.json',dict(passed=True,sourceHashes=current,staleMissingRunningRejected=True))
    write(OUT/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True,captureCount=8))
    print('MAIN441 candidate planned; installed desktop437 remains unchanged.')
if __name__=='__main__':prepare()
