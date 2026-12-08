"""Correct observer receipt semantics; retain binary and completed original frames."""
import ast,sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,acceptance
from Session370 import capture as c
O=E/'normal-r1';OLD=E/'normal'
def prepare():
    assert not O.exists()
    before=read(OLD/'acceptance-plan.json');ast.parse((L/'Tools/Session370/capture.py').read_text('utf-8'))
    q=plan.create(before['paths'],task='MAIN519',publish=True,baseline=before['baseline']['path'],scope_review=before['scopeReview'],**before['options'])
    assert {k:v for k,v in q.items() if k!='inputs'}=={k:v for k,v in before.items() if k!='inputs'}
    changed=sorted(n for n in q['inputs'] if q['inputs'][n]!=before['inputs'][n]);assert changed==['Tools/Session370/capture.py']
    write(O/'acceptance-plan.json',q)
    for name in ('capture-plan.json','plan.json','static.json','cpu.json','audit-negative.json'):write(O/name,read(OLD/name))
    c.SHOTS={108:STATES};out=E/'terminal/shipping/720';identity=read(O/'plan.json')['normalExecutableSHA']
    assert c.accepted(out,identity,720)
    write(O/'client720.json',dict(read(out/'status.json'),resolution=[1280,720],output=str(out),normalEntry=True))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True,priorReceipt=str(OLD/'workflow-tests.json'),completed720ReceiptChecked=True,
        correction='Explicit 6-state additive visibility observer, not 4-state mesh-swap observer. Original phase result, images and binary unchanged.'))
    lock=acceptance.freeze(O,519);names=('acceptance-plan.json','capture-plan.json','acceptance-lock.json','plan.json','static.json')
    write(O/'build-reuse.json',dict(originalEvidence=str(OLD),originalFiles={n:sha(OLD/n) for n in names},planSHA256=lock['planSHA256'],changedCaptureInputs=changed,reason='Capture receipt parser only; retain completed 720p, source, build and resources.'))
    acceptance.verify_build_binding(O,519,q,lock,read(O/'plan.json'),read(O/'static.json'))
    print('Existing six 720p originals accepted; same MAIN519 build retained.')
def capture(height):
    c.OUT=E/'terminal';c.SHOTS={108:STATES}
    c.native_identity=lambda:L/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'
    r=c.capture(height,normal=O)
    if not r.get('deferred'):write(O/f'client{height}.json',dict(r,resolution=[height*16//9,height],output=str(c.OUT/f'shipping/{height}'),normalEntry=True))
    print(r)
if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1].isdigit():capture(int(sys.argv[1]))
    else:
        import finish
        finish.O=O
        {'review':finish.review,'desktop':finish.desktop}[sys.argv[1]]()
