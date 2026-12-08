"""Reuse accepted core and native geometry; gate the changed service on real client ticks."""
import ast,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review497';O=E/'normal';sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan,acceptance
from Review497.capture import SHOTS
def main():
    earlier=read(L/'Automation/Evidence/Review496/normal/cpu.json'); assert earlier['passed']
    current=plan.source_hashes();old=earlier['sourceHashes']
    changed={p for p,h in current.items() if old.get(p)!=h}
    assert changed=={'WayfarerRuntime/Private/WayfarerGameRuntime.cpp','WayfarerRuntime/Private/WayfarerInterstellar492Audit.inl'},changed
    rel='Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerGameRuntime.cpp'
    before=(E/'release-before'/rel).read_bytes();after=(L/rel).read_bytes()
    assert after==before.replace(b'Game->Flight.State.Dock!=TEXT("outer_hub")||',b'Game->Flight.State.Dock!=Stations->DockedPort||',1)
    native=E/'native-r1/reload.json'; assert read(native)['passed']
    ai=read(E/'asset-integration.json')
    assert all(sha(L/p)==h for p,h in {**ai['assets'],**ai['data']}.items())
    prior=read(L/'Automation/Evidence/Review496/normal/acceptance-plan.json')
    paths=set(prior['paths']);paths.update(r['path'] for r in read(E/'release-integration.json')['files'])
    paths.update({*ai['assets'],*ai['data'],'Automation/Evidence/Review497/asset-integration.json'})
    paths.update(p.relative_to(L).as_posix() for p in Path(__file__).parent.glob('*.py'))
    paths.discard('Automation/Evidence/Review496/asset-integration.json')
    scope=prior['scopeReview']+' MAIN498 fixes observed next-tick closure at industrial counter: replace outer_hub-only guard with actual DockedPort identity, keeping reach/front/context checks. The same ordinary walk must keep page open for 60 ticks and close via E. Two industrial-only service-P1 counters replace P0: +976 triangles, unchanged envelope and existing collision boxes; source/north assets unchanged. Native/import/reopen and core economics reused; no unrelated rerun.'
    p=plan.create(sorted(paths),task='MAIN498',publish=True,impacts=['navigation','shared-ui','visual'],surfaces=4,baseline=L/'Automation/Evidence/Cabin483/normal/static.json',scope_review=scope)
    write(O/'acceptance-plan.json',p)
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for names in [*SHOTS.values(),['lift-deck-installed']] for n in names])
    for n in paths:
        if n.endswith('.py'):ast.parse((L/n).read_text('utf-8-sig'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True,assetIdentity=True))
    from Session370 import capture as runner
    assert runner.campaign_flags(498)==['-WayfarerInterstellar492','-WayfarerDisplay494','-WayfarerIndustrial497']
    runner.SHOTS=SHOTS
    with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as d:
        q=Path(d);assert not runner.accepted(q,'new',720)
        r=dict(passed=True,sha256='old',height=720,phases=list(SHOTS),pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
        write(q/'status.json',r);assert not runner.accepted(q,'new',720)
        r.update(sha256='new',pid=123);write(q/'status.json',r);assert not runner.accepted(q,'new',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=current,missingStaleRunningRejected=True))
    refs=[L/'Automation/Evidence/Review496/normal/cpu.json',native,E/'native-r1/assets.json',E/'cpu.json']
    write(O/'cpu.json',dict(passed=True,sourceHashes=current,reused={str(q):sha(q) for q in refs},reviewedSourceDelta=sorted(changed),runtimeServiceVerificationPending=True,
        noNewSharedCoreFailures=True,historicalSharedFailures=earlier['historicalSharedFailures'],scope=scope))
    acceptance.validate_plan(O,498);print(dict(checks=p['requiredChecks'],pictures=24))
if __name__=='__main__':main()
