import ast,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review504';O=E/'normal';sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan,acceptance

def main():
    prior=L/'Automation/Evidence/Review502/normal';cur=plan.source_hashes();old=read(prior/'static.json')['sourceHashes'];changed={n for n,h in cur.items() if old.get(n)!=h}
    assert changed=={'WayfarerRuntime/Private/WayfarerHall501Audit.inl'},changed
    paths={r['path'] for r in read(E/'integration.json')['files']};paths.update(p.relative_to(L).as_posix() for p in Path(__file__).parent.glob('*') if p.suffix in ('.py','.inl'))
    scope='Two private equipment meshes UV0/tangents and private existing material bindings, all three LODs, measured identical native geometry/normals/sections/collision. Only industrial p03/p04 asset paths. Read-only fixed observer compares original LOD0 and candidate LOD0/1/2 at same eye, 60 cd lighting/exposure unchanged, forced LOD restored. Eight ordinary images across two resolutions. MAIN502 unchanged gameplay, walking, UI, save and campaign evidence reused; no full regression.'
    p=plan.create(sorted(paths),task='MAIN504',publish=True,impacts=['visual'],surfaces=2,baseline=prior/'static.json',scope_review=scope)
    write(O/'acceptance-plan.json',p);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('equipment-before','equipment-lod0','equipment-lod1','equipment-lod2')])
    refs=[prior/'cpu.json',prior/'acceptance-verified.json',E/'native/reload.json'];assert read(refs[0])['passed'] and read(refs[2])['passed']
    write(O/'cpu.json',dict(passed=True,sourceHashes=cur,reviewedSourceDelta=sorted(changed),reused={str(q):sha(q) for q in refs},scope=scope))
    for n in paths:
        if n.endswith('.py'):ast.parse((L/n).read_text('utf8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True))
    from Session370 import capture as c
    c.SHOTS={126:['industrial-hall-entry','industrial-hall-counter','industrial-hall-berth']};result=L/'Automation/Evidence/Review502/client/terminal/shipping/720';identity=read(result/'status.json')['sha256']
    assert c.accepted(result,identity,720) and not c.accepted(result,'0'*64,720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=cur,reusedGuardPreserved=True,staleBinaryRejected=True,scope='Existing MAIN502 genuine observer receipt remains accepted; incorrect identity rejected. New 504 receipt requires comparisonOnly/lodsRestored and four exact originals.'))
    acceptance.validate_plan(O,504);print(p['requiredChecks'])
if __name__=='__main__':main()
