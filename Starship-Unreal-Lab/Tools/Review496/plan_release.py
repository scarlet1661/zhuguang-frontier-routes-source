"""Freeze reviewed deltas and reuse unchanged native evidence, no author reruns."""
import ast,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Review496';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan,acceptance
from Review496.capture import SHOTS
def main():
    native=read(E/'native-current.json');assert native['passed']
    nr=Path(native['folder']);actual=read(nr/'source-hashes.json')
    current=plan.source_hashes()
    # Only the opt-in ordinary audit changed after the successful native run.
    delta={k for k,v in current.items() if actual.get(k.removeprefix('WayfarerRuntime/'))!=v}
    assert delta=={'WayfarerRuntime/Private/WayfarerInterstellar492Audit.inl'},delta
    before=E/'release-before/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerInterstellar492Audit.inl'
    assert sha(before)==actual['Private/WayfarerInterstellar492Audit.inl']
    earlier=read(L/'Automation/Evidence/Interstellar492/normal/cpu.json');assert earlier['passed']
    reused=dict(earlier['receipts'])
    for name in ('Interstellar494/native-current.json','Loading493/review.json'):
        p=L/'Automation/Evidence'/name;reused[str(p)]=sha(p)
    for p,h in reused.items():assert sha(Path(p))==h
    paths=set()
    for name in ('Interstellar492/source-integration.json','Interstellar494/source-integration.json','Interstellar494/audit-integration.json','Review496/source-integration.json','Review496/interior-integration.json','Review496/release-integration.json'):
        paths.update(r['path'] for r in read(L/'Automation/Evidence'/name)['files'])
    old=read(L/'Automation/Evidence/Cabin483/normal/static.json')['sourceHashes']
    paths.update((plan.SOURCE/n).as_posix() for n,h in current.items() if old.get(n)!=h)
    for p in T.iterdir():
        if p.suffix in ('.py','.cpp','.json'):paths.add(p.relative_to(L).as_posix())
    ai=read(E/'asset-integration.json');paths.update(Path(n).as_posix() for n in [*ai['assets'],*ai['data']])
    paths.update(('Tools/UI298/release.py','Tools/Session370/capture.py','Config/DefaultGame.ini','Content/Vessels/C03/bindings.json','Automation/Evidence/Interstellar494/ordinary-assets.json','Automation/Evidence/Review496/asset-integration.json'))
    scope='Combined MAIN494-497 release: unchanged accepted core manufacture/cross-system storage/trade/navigation reused from MAIN487-491 and actual MAIN492 720p; no new core failures (12 historical failures remain). Focused new native map proves private industrial exterior, independent interior context, route capsule, trade-only service, snapshot cancellation/resume and core preview asset. Ordinary continuous campaign checks current preview/labels, physical walking and window, both resolutions, 11 pictures per resolution plus 1 installed lift-deck picture. No unrelated art/UI regression; fixed observers explicitly labelled. No personal saves or frozen author package changes.'
    pl=plan.create(sorted(paths),task='MAIN497',publish=True,impacts=['navigation','shared-ui','visual'],surfaces=4,baseline=L/'Automation/Evidence/Cabin483/normal/static.json',scope_review=scope)
    write(O/'acceptance-plan.json',pl)
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for names in [*SHOTS.values(),['lift-deck-installed']] for n in names])
    for name in paths:
        if name.endswith('.py'):ast.parse((L/name).read_text('utf-8-sig'))
    for name,h in {**ai['assets'],**ai['data']}.items():assert sha(L/name)==h
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=pl['inputs'],syntax=True,assetIdentity=True))
    from Session370 import capture as runner
    assert runner.campaign_flags(497)==['-WayfarerInterstellar492','-WayfarerDisplay494','-WayfarerIndustrial497']
    runner.SHOTS=SHOTS
    with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as d:
        p=Path(d);assert not runner.accepted(p,'new',720)
        r=dict(passed=True,sha256='old',height=720,phases=list(SHOTS),pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
        write(p/'status.json',r);assert not runner.accepted(p,'new',720)
        r.update(sha256='new',pid=123);write(p/'status.json',r);assert not runner.accepted(p,'new',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=current,missingStaleRunningRejected=True))
    write(O/'cpu.json',dict(passed=True,sourceHashes=current,scope=scope,nativeReceipt=str(nr/'scene-result.json'),nativeSHA256=sha(nr/'scene-result.json'),reused=reused,transactionRecovery=True,crossProcessReopen=True,noNewSharedCoreFailures=True,historicalSharedFailures=earlier['historicalSharedFailures'],ordinaryClientPending=True))
    acceptance.validate_plan(O,497)
    print(dict(checks=pl['requiredChecks'],pictures=24,sourceDelta=len(pl['sourceDelta'])))
if __name__=='__main__':main()
