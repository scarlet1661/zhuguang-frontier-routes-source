"""Preserve the wrong-seed failure and bind the unchanged cook to its corrected runner."""
import ast, sys
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,E,read,write,sha,ref
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,acceptance
O=E/'normal-r11';prior=E/'r11-capture-plan-before'
names={'acceptance-plan.json','capture-plan.json','acceptance-lock.json','plan.json','static.json'}
assert not prior.exists();prior.mkdir()
for n in names:(prior/n).write_bytes((O/n).read_bytes())
old=read(prior/'acceptance-plan.json')
new=plan.create(old['paths'],task=old['task'],publish=True,baseline=old['baseline']['path'],scope_review=old['scopeReview'],**old['options'])
assert {k:v for k,v in old.items() if k!='inputs'}=={k:v for k,v in new.items() if k!='inputs'}
changed=[k for k in old['inputs'] if old['inputs'][k]!=new['inputs'][k]]
assert changed==['Tools/Surface577/capture_r11.py'],changed
failed=E/'terminal-r11/shipping/720';archived=E/'terminal-r11/wrong-seed-720'
assert failed.resolve().is_relative_to(E.resolve()) and archived.resolve().is_relative_to(E.resolve())
assert not failed.is_symlink() and not archived.exists()
assert read(failed/'status.json')['pid'] is None and not read(failed/'status.json')['passed']
failed.rename(archived)
write(O/'acceptance-plan.json',new)
write(O/'acceptance-lock.json',dict(version=577,planSHA256=sha(O/'acceptance-plan.json'),capturePlanSHA256=sha(O/'capture-plan.json')))
write(O/'build-reuse.json',dict(originalEvidence=str(prior),originalFiles={n:sha(prior/n) for n in names},
    planSHA256=sha(O/'acceptance-plan.json'),changedCaptureInputs=changed,
    reason='Wrong copied stern-test seed was at haven/rendezvous; existing rock observer requires outer_hub. Only the runner input path corrected. No binary or cook change.',
    failedReceipt=ref(archived/'status.json')))
workflow=read(O/'workflow-tests.json');workflow['inputHashes']=new['inputs'];write(O/'workflow-tests.json',workflow)
acceptance.verify_build_binding(O,577,new,read(O/'acceptance-lock.json'),read(O/'plan.json'),read(O/'static.json'))
print('Original failed run and build plan preserved; unchanged ordinary build can use correct hub fixture.')
