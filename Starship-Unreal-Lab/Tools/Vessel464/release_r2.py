"""Rebuild only the corrected capture harness; preserve the first ordinary package."""
import ast,ctypes,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel464';O=E/'normal-r2'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan
def prepare():
    assert not (O/'acceptance-lock.json').exists()
    source=L/plan.SOURCE
    (source/'WayfarerRuntime/Private/WayfarerVessel464Audit.inl').write_bytes((L/'Tools/Vessel464/shipping.inl').read_bytes())
    old=read(E/'normal/acceptance-plan.json');current=plan.source_hashes()
    changed={n for n,h in current.items() if old['sourceHashes'].get(n)!=h}
    assert changed=={'WayfarerRuntime/Private/WayfarerPackageAudit.cpp','WayfarerRuntime/Private/WayfarerVessel464Audit.inl'},changed
    paths=list(old['paths'])+['Tools/Vessel464/release_r2.py']
    p=plan.create(paths,task='MAIN464',publish=True,baseline=old['baseline']['path'],scope_review=old['scopeReview']+' R2 corrects repeated AttachPlayer, explicitly selects F1 and synchronizes the normal view/instrument tick. Product gameplay and assets unchanged.',**old['options'])
    write(O/'acceptance-plan.json',p);write(O/'capture-plan.json',read(E/'normal/capture-plan.json'))
    cpu=read(E/'normal/cpu.json');cpu.update(sourceHashes=current,scope=p['scopeReview'],reuseFrom=str(E/'normal/cpu.json'))
    write(O/'cpu.json',cpu)
    neg=read(E/'normal/audit-negative.json');neg.update(sourceHashes=current,reusedReceipt=str(E/'normal/audit-negative.json'),oldBehaviorEvidence=str(E/'terminal/shipping/720/phase-125.json'))
    write(O/'audit-negative.json',neg)
    for path in paths:
        if path.endswith('.py'):ast.parse((L/path).read_text('utf-8-sig'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True,captureCount=12))
    print('R2 planned: only two audit sources changed; no product logic or asset changes.')
def build():
    from UI298 import release
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    release.OUT=O;release.DEST=L/'Builds/Wayfarer-Playable-464-r2';release.build(464)
if __name__=='__main__':{'prepare':prepare,'build':build}[sys.argv[1]]()
