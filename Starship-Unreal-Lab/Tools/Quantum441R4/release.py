"""Release the verified navigation with the narrowly reviewed presentation correction."""
import ast,ctypes,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Quantum441';OUT=E/'normal-r4'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow import plan,acceptance
from Quantum441R4.capture import SHOTS
def prepare():
    previous=read(E/'normal-r3/cpu.json');native=read(LAB/'Automation/Evidence/Quantum439/native-current.json')
    visual=read(E/'visual-r4/delta.json');assert visual['passed']
    current=plan.source_hashes();old=previous['sourceHashes'];changes={k for k in set(current)|set(old) if current.get(k)!=old.get(k)}
    assert changes=={'WayfarerRuntime/'+k for k in visual['changes']}
    for k,v in visual['changes'].items():assert old['WayfarerRuntime/'+k]==v['before'] and current['WayfarerRuntime/'+k]==v['after']
    assert previous['passed'] and native['passed']
    for path,h in previous['receipts'].items():assert sha(Path(path))==h
    receipt=read(E/'normal-r3/rapid1080.json');assert receipt['passed'] and receipt['realHullSweeps']
    baseline='Automation/Evidence/Specialization437/normal-r1/static.json';prior=read(LAB/baseline)['sourceHashes']
    paths=[str(plan.SOURCE/k) for k,h in current.items() if prior.get(k)!=h]
    for folder in ('Quantum439','Quantum441','Quantum441R3','Quantum441R4'):
        paths.extend(p.relative_to(LAB).as_posix() for p in (LAB/'Tools'/folder).iterdir() if p.suffix=='.py')
    paths+=['Tools/Session370/capture.py','Tools/UI298/release.py']
    scope=previous['scope']+' R4 also suppresses the near analytical body disk during certified quantum (within existing 400km near-surface range), preserving far bodies and starfield; moves km/s outside number bounds. R3 actual FX stats confirmed atmosphere false and FX drawn, but its near disk still filled the frame. R3 images rejected; not installed. Collision/query/navigation unchanged. R2 corrected instrument modes but its surface view was rejected. Route, transactions and collision logic unchanged; native and 1080p ordinary freight evidence reused for these unchanged parts. All four affected views are recaptured with the final ordinary binary. R1 visuals were rejected and not installed.'
    p=plan.create(paths,task='MAIN441',publish=True,impacts=['core','navigation','visual'],surfaces=2,baseline=baseline,scope_review=scope)
    write(OUT/'acceptance-plan.json',p);write(OUT/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for ns in SHOTS.values() for n in ns])
    refs=dict(previous['receipts']);refs.update({str(E/'visual-r4/delta.json'):sha(E/'visual-r4/delta.json'),str(E/'normal-r3/rapid1080.json'):sha(E/'normal-r3/rapid1080.json')})
    write(OUT/'cpu.json',dict(previous,sourceHashes=current,receipts=refs,scope=scope,nativeReuseLimit='Unchanged gameplay and validated include-only delta. New presentation acceptance belongs to the final ordinary client, not old native receipts.',gpuVerified=False,installed=False))
    for path in paths:
        if path.endswith('.py'):ast.parse((LAB/path).read_text('utf-8-sig'))
    from Session370 import capture as runner
    runner.SHOTS=SHOTS;assert runner.campaign_flags(441)==['-WayfarerRapid441']
    assert not runner.accepted(E/'terminal-r4/shipping/720','not-built',720)
    write(OUT/'audit-negative.json',dict(passed=True,sourceHashes=current,missingRejected=True,priorCounterexamples=str(E/'normal-r1/audit-negative.json'),priorCounterexamplesSHA256=sha(E/'normal-r1/audit-negative.json')))
    write(OUT/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True,captureCount=8))
    acceptance.validate_plan(OUT,441);print('R2 plan frozen for preparation; failed visuals retained.')
def build():
    acceptance.validate_plan(OUT,441)
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    sys.path.insert(0,str(LAB/'Tools/UI298'));import release
    release.OUT=OUT;release.DEST=LAB/'Builds/Wayfarer-Playable-441-r4';release.build(441)
if __name__=='__main__':{'prepare':prepare,'build':build}[sys.argv[1]]()
