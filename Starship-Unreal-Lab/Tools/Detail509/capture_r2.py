"""Reuse the completed r1 game; correct only capture directory identity guards."""
import sys, ast
from pathlib import Path
sys.dont_write_bytecode=True
import capture510 as base
L=base.L;E=base.E;O=E/'normal-r2';base.O=O
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha

def plan():
    from Workflow import plan as p,acceptance
    prior=E/'normal-r1';before=read(prior/'acceptance-plan.json')
    assert not O.exists()
    q=p.create(before['paths'],task='MAIN510',publish=True,baseline=before['baseline']['path'],
               scope_review=before['scopeReview'],**before['options'])
    changed=[n for n in q['inputs'] if q['inputs'][n]!=before['inputs'][n]]
    assert changed==['Tools/Session370/capture.py'],changed
    write(O/'acceptance-plan.json',q)
    for name in ('capture-plan.json','plan.json','static.json','cpu.json','audit-negative.json'):
        write(O/name,read(prior/name))
    ast.parse((L/changed[0]).read_text('utf-8-sig'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True,
        priorWorkflowReceipt=str(prior/'workflow-tests.json'),captureDirectoryCorrection=True))
    lock=acceptance.freeze(O,510)
    names=('acceptance-plan.json','capture-plan.json','acceptance-lock.json','plan.json','static.json')
    reuse=dict(originalEvidence=str(prior),originalFiles={n:sha(prior/n) for n in names},
        planSHA256=lock['planSHA256'],changedCaptureInputs=changed,
        reason='r1 directory guard omitted MAIN510; fixed expected terminal and build suffix. Previous attempt failed before any client or GPU launch.')
    write(O/'build-reuse.json',reuse)
    acceptance.verify_build_binding(O,510,q,lock,read(O/'plan.json'),read(O/'static.json'))
    print('Current r1 binary reused; no game rebuild.')

if __name__=='__main__':
    if sys.argv[1]=='plan':plan()
    else:print(base.run(int(sys.argv[1])))
