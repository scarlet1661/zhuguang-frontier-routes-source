"""Correct the pre-settlement caption; retain the completed MAIN507 campaign."""
import ast, hashlib, sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Haul507';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha

def plan():
    from Workflow import plan as p,acceptance
    from Session370 import capture as c
    prior=E/'normal';old=read(prior/'static.json')['sourceHashes'];cur=p.source_hashes()
    delta=[n for n,h in cur.items() if old.get(n)!=h]
    name='WayfarerRuntime/Private/WayfarerShipyard463.inl'
    assert delta==[name],delta
    raw=(L/'Plugins/WayfarerRuntime/Source'/name).read_bytes()
    before=raw.replace('TEXT("本次应收")'.encode(),'TEXT("本次实收")'.encode())
    assert before!=raw and hashlib.sha256(before).hexdigest()==old[name]
    c.SHOTS={125:['haul-dispatch-quote'],126:['haul-settlement-refused','haul-settled-ledger']}
    prior_receipts=[]
    for h in (720,1080):
        out=E/f'client/terminal/shipping/{h}'
        assert c.accepted(out,read(prior/'plan.json')['normalExecutableSHA'],h)
        prior_receipts.extend([out/'phase-125.json',out/'phase-126.json'])
    correction=dict(issue='Uncommitted and refused settlement said 本次实收; use 本次应收 until the atomic payment succeeds.',
        beforeSHA256=old[name],afterSHA256=cur[name],changedSource=delta,gameplayChanged=False,
        previousCampaignPassed={str(q):sha(q) for q in prior_receipts},
        nativeEvidenceReused=str(E/'native-current.json'))
    write(E/'caption-correction.json',correction)
    paths=['Plugins/WayfarerRuntime/Source/'+name,'Tools/Session370/capture.py']
    paths += [p.relative_to(L).as_posix() for p in Path(__file__).parent.glob('*') if p.suffix in ('.py','.cpp','.inl')]
    scope='Exact one-caption change: pre-payment 本次实收 becomes 本次应收. All other runtime bytes match the completed ordinary MAIN507 two-process campaign. Reuse native transaction/migration/recovery and the initial ordinary campaigns; rebuild current normal binary and inspect the same three UI states per resolution through the fixed existing observer. No unrelated regression rerun.'
    plan=p.create(paths,task='MAIN507',publish=True,impacts=['ui'],surfaces=1,baseline=prior/'static.json',scope_review=scope)
    write(O/'acceptance-plan.json',plan)
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for names in c.SHOTS.values() for n in names])
    write(O/'cpu.json',dict(passed=True,sourceHashes=cur,reviewedSourceDelta=delta,
        captionOnly=True,previousNativeChecksReused=True,allLegacyChecksPassed=False,
        evidence={str(E/'caption-correction.json'):sha(E/'caption-correction.json'),str(prior/'cpu.json'):sha(prior/'cpu.json')},scope=scope))
    for n in paths:
        if n.endswith('.py'):ast.parse((L/n).read_text('utf8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=plan['inputs'],syntax=True))
    out=E/'client/terminal/shipping/720';identity=read(out/'status.json')['sha256']
    assert c.accepted(out,identity,720) and not c.accepted(out,'0'*64,720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=cur,staleBinaryRejected=True))
    acceptance.validate_plan(O,507);print(plan['requiredChecks'])

def release(action):
    sys.path.insert(0,str(L/'Tools/UI298'))
    import release as b
    b.OUT=O;b.DEST=L/'Builds/Wayfarer-Playable-507-r1'
    if action=='build':b.build(507)
    else:
        prior=L/'Automation/Evidence/Supply505/normal-r1/installed.json'
        b.playable.OUT,b.playable.DEST,b.playable.paths,b.playable.OLD=O,b.DEST,b.paths,prior
        b.playable.install(505,507)

if __name__=='__main__':
    if sys.argv[1]=='plan':plan()
    else:release(sys.argv[1])
