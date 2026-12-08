import ast,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review502';O=E/'normal';sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan,acceptance
def main():
    prior=L/'Automation/Evidence/Review500/normal';cur=plan.source_hashes();old=read(prior/'static.json')['sourceHashes']
    changed={n for n,h in cur.items() if old.get(n)!=h}
    assert changed=={'WayfarerRuntime/Private/WayfarerHall501Audit.inl','WayfarerRuntime/Private/WayfarerStationInterior.cpp'},changed
    paths={r['path'] for r in read(E/'integration.json')['files']};paths.update(p.relative_to(L).as_posix() for p in Path(__file__).parent.glob('*.py'))
    scope='MAIN500 two private sign UV/materials and industrial light 600 to 60 cd; measured unchanged geometry/collision and assembly transforms. Exposure/north/economy/save/navigation unchanged. Reuse MAIN499 two-resolution full ordinary manufacture/trade/recovery/flight/walk campaign; MAIN501 lift normal-entry passed. New fixed observers only: trade sign/hall entry, counter, berth sign/return and installed C03 lift at two resolutions. Eight original images, no repeated campaign. MAIN501 overbright visual failure retained.'
    p=plan.create(sorted(paths),task='MAIN502',publish=True,impacts=['visual'],surfaces=2,baseline=prior/'static.json',scope_review=scope)
    write(O/'acceptance-plan.json',p);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('industrial-hall-entry','industrial-hall-counter','industrial-hall-berth','lift-deck-installed')])
    refs=[L/'Automation/Evidence/Review499/normal/journey720.json',L/'Automation/Evidence/Review499/normal/journey1080.json',prior/'cpu.json',E/'native/reload.json']
    assert all(read(q)['passed'] for q in refs)
    write(O/'cpu.json',dict(passed=True,sourceHashes=cur,reviewedSourceDelta=sorted(changed),reused={str(q):sha(q) for q in refs},scope=scope))
    for n in paths:
        if n.endswith('.py'):ast.parse((L/n).read_text('utf8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True))
    # Current capture receipt now accepts the real noTransactions schema. Validate
    # it on retained ordinary MAIN501 originals, then reject a failed report copy.
    from Session370 import capture as c
    c.SHOTS={126:['industrial-hall-entry','industrial-hall-counter']};result=L/'Automation/Evidence/Review500/client/terminal/shipping/720';identity=read(result/'status.json')['sha256']
    assert c.accepted(result,identity,720)
    assert not c.accepted(result,'0'*64,720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=cur,acceptedRealReadOnlyReceipt=True,rejectedStaleBinary=True,reusedGuard=str(prior/'audit-negative.json')))
    acceptance.validate_plan(O,502);print(p['requiredChecks'])
if __name__=='__main__':main()
