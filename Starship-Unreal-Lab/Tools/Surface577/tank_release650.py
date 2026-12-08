"""Release the existing three tank LODs at Beichen with no geometry or assembly edits."""
from pathlib import Path
import sys
import tank_release649 as previous

lab=previous.lab
previous.out=lab/'Automation/Evidence/Tank650'
previous.normal=previous.out/'normal'
out=previous.out
normal=previous.normal
evidence=out.parent
read,write=previous.read,previous.write


def prepare():
    normal.mkdir(parents=True,exist_ok=True)
    previous.check_assembly(read(previous.assembly))
    native=previous.private
    scope=previous.plan.create([Path(__file__),native/'WayfarerOuterArt.cpp',native/'WayfarerTank649Audit.inl',
        lab/'Tools/Session370/capture.py',lab/'Tools/Workflow/plan.py',Path(previous.__file__),
        evidence/'Passage650/tank-lod-contacts.json'],task='MAIN650',publish=True,impacts=['visual','audit'],
        baseline=evidence/'Tank649/normal/static.json',
        scope_review='Only the north hub tank render component enables native distance LOD selection. '
        'Compare the ordinary exterior orbit with MAIN649. Preserve the industrial forced LOD, '
        'the nine contact seats, all scene placements and existing collision.')
    write(normal/'acceptance-plan.json',scope)
    write(normal/'capture-plan.json',[dict(height=h,state='orbit-feet') for h in (720,1080)])
    print(scope['requiredChecks'])


def capture(h):
    previous.capture(h)
    metrics=read(out/f'terminal/shipping/{h}/phase-108.json')['presentationMetrics']
    assert metrics['hubAutoIndustrialFixed']


def approve():
    rows=read(evidence/'Passage650/tank-lod-contacts.json')['rows']
    assert {r['triangles'] for r in rows}=={880,2040,3880}
    assert all(len(r['bearings'])==9 and all(c['sampleGapCount']==0 for c in r['bearings']) for r in rows)
    for h in (720,1080):
        assert read(out/f'terminal/shipping/{h}/phase-108.json')['presentationMetrics']['hubAutoIndustrialFixed']
    previous.approve(650)


if __name__=='__main__':
    action=sys.argv[1]
    if action in ('720','1080'):capture(int(action))
    else:{'plan':prepare,'approve':approve}[action]()
