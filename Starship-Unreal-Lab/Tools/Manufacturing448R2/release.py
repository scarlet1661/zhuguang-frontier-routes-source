"""Use exact accepted core/controller hashes; render only three new representative states."""
import ast,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Manufacturing448';OUT=E/'normal-r2'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow import plan
from Manufacturing448R2.capture import SHOTS
def prepare():
    core=read(LAB/'Automation/Evidence/Manufacturing445/native-current.json');panel=read(LAB/'Automation/Evidence/Manufacturing447/native-current.json')
    assert core['passed'] and panel['passed'] and core['hostRestored'] and panel['hostRestored']
    source=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
    # Exact native gameplay/serialization inputs; only view and read-only audit additions differ.
    for row in core['overlay']['changes']:assert sha(source/row['path'])==row['candidateSHA256'],row['path']
    allowed={'Private/WayfarerManufacturing446.inl','Private/WayfarerClientHUD.cpp','Public/WayfarerClientHUD.h','Public/WayfarerModelPreview.h','Private/WayfarerModelPreview.cpp','Private/WayfarerPackageAudit.cpp','Private/WayfarerManufacturing448Audit.inl'}
    expected=dict(core['productionSourceHashes']);expected.update({r['path']:r['candidateSHA256'] for r in panel['overlay']['changes']})
    now=sources();delta={k for k in set(expected)|set(now) if expected.get(k)!=now.get(k)};assert delta<=allowed,delta
    receipts={}
    for p in [Path(core['folder'])/'core-comparison.json',Path(core['folder'])/'save-core.json',Path(core['journeyFolder'])/'journey.json',Path(core['correctedFolder'])/'followup.json',Path(core['correctedFolder'])/'reopen.json',
              Path(read(LAB/'Automation/Evidence/Manufacturing446/native-current.json')['panelFolder'])/'panel.json',Path(panel['folder'])/'panel.json']:
        r=read(p)
        if p.name=='core-comparison.json':assert all(v['passed'] or v['failures']==v['baselineFailures'] for v in r.values())
        elif p.name=='journey.json':
            assert {x['name'] for x in r['checks'] if not x['passed']}=={'first explicit commit archives exact old bytes and uses envelope27','existing ore processing queue blocks module manufacturing in the opposite direction'}
            assert read(Path(core['correctedFolder'])/'followup.json')['passed']
        else:assert r['passed'],str(p)
        receipts[str(p)]=sha(p)
    baseline='Automation/Evidence/Quantum441/normal-r4/static.json';current=plan.source_hashes();previous=read(LAB/baseline)['sourceHashes']
    paths=[str(plan.SOURCE/k) for k,h in current.items() if previous.get(k)!=h]
    paths += [p.relative_to(LAB).as_posix() for p in Path(__file__).parent.iterdir() if p.suffix in ('.py','.inl')]
    paths += ['Tools/Session370/capture.py','Tools/UI298/release.py','Content/Wayfarer/Runtime/Manufacturing/SM_ColdChainComponent.uasset']
    scope='Manufacturing: first practical module from four own parts +150 CR, two actual port arrivals; shared processing queue; opt-in schema18/envelope27 and immutable prior backup. Full native/core/migration/transactions reused by exact rules and source identities, baseline failures disclosed. New F2 controller and 512x384 dirty-only preview. Three ordinary-client processes carry actual cargo, work and final installation; actual save-lock rejection/retry, independent restarts, real Slate preview pointer/scroll, idle render-count check. Three images each resolution. No changed flight rules, author art or personal save access.'
    p=plan.create(paths,task='MAIN448',publish=True,impacts=['core','shared-ui','transaction','visual'],surfaces=1,baseline=baseline,scope_review=scope)
    write(OUT/'acceptance-plan.json',p);write(OUT/'capture-plan.json',[dict(height=h,state=name) for h in (720,1080) for names in SHOTS.values() for name in names])
    write(OUT/'cpu.json',dict(passed=True,sourceHashes=current,receipts=receipts,scope=scope,noNewSharedCoreFailures=True,
        existingCoreFailures=read(Path(core['folder'])/'core-comparison.json'),nativeSourceDelta=sorted(delta),gpuVerified=False,installed=False))
    from Session370 import capture as runner
    runner.SHOTS=SHOTS;assert runner.campaign_flags(448)==['-WayfarerManufacturing448']
    with tempfile.TemporaryDirectory(prefix='receipt-',dir=E) as temp:
        target=Path(temp);assert not runner.accepted(target,'new',720)
        r=dict(passed=True,sha256='old',height=720,phases=list(SHOTS),pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
        write(target/'status.json',r);assert not runner.accepted(target,'new',720)
        r.update(sha256='new',pid=123);write(target/'status.json',r);assert not runner.accepted(target,'new',720)
    write(OUT/'audit-negative.json',dict(passed=True,sourceHashes=current,staleMissingRunningRejected=True))
    for path in paths:
        if path.endswith('.py'):ast.parse((LAB/path).read_text('utf-8-sig'))
    write(OUT/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True,captureCount=6))
    print('MAIN448 source identity and scoped release plan prepared.')
if __name__=='__main__':
    if len(sys.argv)==1:prepare()
    else:
        import ctypes
        sys.path.insert(0,str(LAB/'Tools/UI298'))
        import release
        ctypes.windll.kernel32.SetErrorMode(0x8003)
        release.OUT=OUT;release.DEST=LAB/'Builds/Wayfarer-Playable-448-r2'
        release.build(448)

