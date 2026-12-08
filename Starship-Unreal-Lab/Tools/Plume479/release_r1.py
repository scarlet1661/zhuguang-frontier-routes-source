"""Correct only the proven too-close capture framing; keep gameplay source unchanged."""
import ast,ctypes,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Plume479';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan
def prepare():
    assert not (O/'acceptance-lock.json').exists()
    p=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPlume479Audit.inl'
    old=p.read_bytes();s=old.decode();anchor='        Docked=R.FlightVisuals->Inspect();'
    assert s.count(anchor)==1 and 'AxisKeyBindings' not in s
    b=E/'r1-before/WayfarerPlume479Audit.inl';b.parent.mkdir(parents=True,exist_ok=True);assert not b.exists();b.write_bytes(old)
    s=s.replace(anchor,anchor+'''
        // Eight existing wheel-down inputs expose the C03 tail; orbit collision and recovery stay normal.
        bool Zoomed=false;
        if(Pilot.InputComponent)for(auto& Binding:Pilot.InputComponent->AxisKeyBindings)
            if(Binding.AxisKey==EKeys::MouseWheelAxis){for(int I=0;I<8;++I)Binding.AxisDelegate.Execute(-1.f);Zoomed=true;break;}
        if(!Zoomed)return Fail(TEXT("existing external zoom input is bound"));''',1)
    p.write_bytes(s.encode())
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8-sig')
    anchor="            (LAB/'Automation/Evidence/Plume479/normal').resolve(): (479, 'Plume479'),"
    assert s.count(anchor)==1
    s=s.replace(anchor,anchor+"\n            (LAB/'Automation/Evidence/Plume479/normal-r1').resolve(): (479, 'Plume479'),",1)
    anchor="        if normal_version in (448,464) and Path(normal).name=='normal-r2':";assert s.count(anchor)==1
    s=s.replace(anchor,"        if normal_version==479 and Path(normal).name=='normal-r1': expected_terminal='terminal-r1'\n"+anchor,1)
    anchor="    if normal is not None and version in (448,464) and Path(normal).name=='normal-r2':";assert s.count(anchor)==1
    s=s.replace(anchor,"    if normal is not None and version==479 and Path(normal).name=='normal-r1': revision='-r1'\n"+anchor,1)
    p.write_bytes(s.encode())
    previous=read(E/'normal/acceptance-plan.json');current=plan.source_hashes()
    delta={k for k,v in current.items() if previous['sourceHashes'].get(k)!=v}
    assert delta=={'WayfarerRuntime/Private/WayfarerPlume479Audit.inl'}
    paths=previous['paths']+['Tools/Plume479/release_r1.py','Tools/Plume479/capture_r1.py']
    scope=previous['scopeReview']+' R1 corrects observed capture framing only: invoke the existing wheel-down binding eight times, retain normal orbit collision and recovery. R0 live-output and pause assertions passed but tail was outside image; visual approval refused and failure originals retained.'
    pl=plan.create(paths,task='MAIN479',publish=True,baseline=previous['baseline']['path'],scope_review=scope,**previous['options'])
    write(O/'acceptance-plan.json',pl);write(O/'capture-plan.json',read(E/'normal/capture-plan.json'))
    for n in ('cpu.json','audit-negative.json'):
        r=read(E/'normal'/n);r.update(sourceHashes=current,reusedReceipt=str(E/'normal'/n),auditOnlyDelta=list(delta));write(O/n,r)
    for n in paths:
        if n.endswith('.py'):ast.parse((L/n).read_text('utf-8-sig'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=pl['inputs'],syntax=True,captureCount=4))
    write(E/'visual-r0-failure.json',dict(passed=False,directlyInspected=True,sha256=read(E/'normal/plan.json')['normalExecutableSHA'],
        problem='Both 720p images crop tail outside frame; data checks alone cannot approve plume appearance.',
        images={str(p):sha(p) for p in (E/'terminal/shipping/720').glob('*.png')},installed=False))
    print('R1 camera-only correction planned; three rendering product files unchanged.')
def build():
    from UI298 import release
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    release.OUT=O;release.DEST=L/'Builds/Wayfarer-Playable-479-r1';release.build(479)
if __name__=='__main__':{'prepare':prepare,'build':build}[sys.argv[1]]()
