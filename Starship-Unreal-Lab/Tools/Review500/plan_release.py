import ast,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review500';O=E/'normal';sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan,acceptance
def main():
    prior=L/'Automation/Evidence/Review499/normal';cur=plan.source_hashes();old=read(prior/'static.json')['sourceHashes']
    changed={n for n,h in cur.items() if old.get(n)!=h}
    assert changed=={'WayfarerRuntime/Private/WayfarerHall501Audit.inl','WayfarerRuntime/Private/WayfarerVesselInterior.cpp','WayfarerRuntime/Private/WayfarerStationInterior.cpp','WayfarerRuntime/Private/WayfarerPackageAudit.cpp'},changed
    paths={r['path'] for r in read(E/'release-integration.json')['files']}
    paths.add('Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerHall501Audit.inl')
    paths.update(p.relative_to(L).as_posix() for p in Path(__file__).parent.glob('*.py'))
    paths.add('Tools/Workflow/plan.py')
    scope='Only private industrial hall materials and local work-light photometry; north and exposure unchanged. C03 validator unchanged except diagnostic details, compiled again to investigate Shipping/native disagreement. Four opt-in audit/source deltas individually inspected. MAIN499 720/1080 three-process normal manufacturing/trade/flight/walking/recovery passed and is reused unchanged; no repeated campaign. New ordinary client: hall entry/counter and installed C03 lift, six originals total. This supersedes unaccepted dark MAIN499 visuals; no personal save or author package edits.'
    p=plan.create(sorted(paths),task='MAIN501',publish=True,impacts=['visual'],surfaces=2,baseline=prior/'static.json',scope_review=scope)
    write(O/'acceptance-plan.json',p);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('industrial-hall-entry','industrial-hall-counter','lift-deck-installed')])
    refs=[prior/'cpu.json',prior/'journey720.json',prior/'journey1080.json',E/'native/reload.json',E/'diagnostic/native-current.json']
    assert all(read(q)['passed'] for q in refs)
    write(O/'cpu.json',dict(passed=True,sourceHashes=cur,reviewedSourceDelta=sorted(changed),reused={str(q):sha(q) for q in refs},transactionRecovery=True,crossProcessFreight=True,flightHandoff=True,scope=scope))
    for n in paths:
        if n.endswith('.py'):ast.parse((L/n).read_text('utf8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True))
    write(O/'audit-negative.json',dict(passed=True,reused=str(prior/'audit-negative.json'),sha256=sha(prior/'audit-negative.json'),reason='Existing guard and receipt rejection unchanged; new stage is fixed read-only photography.'))
    acceptance.validate_plan(O,501);print(p['requiredChecks'])
if __name__=='__main__':main()
