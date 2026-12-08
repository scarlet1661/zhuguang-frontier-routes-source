"""Reuse the frozen normal program after fixing the signed representation of due aft."""
import shutil, sys
import publish as p
old=p.normal
p.normal=dest=p.out/'normal-r2'
dest.mkdir(exist_ok=True)
def prepare():
    original=p.read(old/'acceptance-plan.json')
    plan=p.plan.create(original['paths'],task='MAIN725',publish=True,baseline=original['baseline']['path'],
                       scope_review=original['scopeReview'],**original['options'])
    changed=sorted(k for k in plan['inputs'] if plan['inputs'][k]!=original['inputs'][k])
    assert changed==['Tools/Distribution725/publish.py']
    p.write(dest/'acceptance-plan.json',plan)
    for key in ('capture-plan','static','plan','native'):
        shutil.copy2(old/(key+'.json'),dest/(key+'.json'))
    lock=p.acceptance.freeze(dest,725)
    names=['acceptance-plan.json','capture-plan.json','acceptance-lock.json','plan.json','static.json']
    p.write(dest/'build-reuse.json',dict(originalEvidence=str(old),originalFiles={k:p.digest(old/k) for k in names},changedCaptureInputs=changed,planSHA256=lock['planSHA256']))
    p.acceptance.verify_build_binding(dest,725,plan,lock,p.read(dest/'plan.json'),p.read(dest/'static.json'))
    p.write(dest/'workflow.json',dict(passed=True,inputHashes=plan['inputs'],verifiedFiles=len(p.read(dest/'static.json')['hashes'])))
    target=dest/'shipping/720'
    target.mkdir(parents=True,exist_ok=True)
    for k in ('aisle.png','service.png','captures.json','phase-110.json','client-safety.json','crew-seed.json'):
        shutil.copy2(old/'shipping/720'/k,target/k)
if __name__=='__main__':
    p.observe_stop_request()
    if 'install' in sys.argv:p.install()
    else:
        prepare()
        p.capture(720)
        p.capture(1080)
