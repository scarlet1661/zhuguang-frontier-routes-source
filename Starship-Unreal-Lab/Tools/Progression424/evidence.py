"""Release plan and hash-bound reuse of full proof plus the legacy-only increment."""
import ast,hashlib,sys,tempfile
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Progression424';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow import plan
from Progression424.capture import SHOTS
def prepare():
    base='Automation/Evidence/Exterior421/normal/static.json';old=read(LAB/base)['sourceHashes'];now=plan.source_hashes()
    paths=[str(plan.SOURCE/n) for n in sorted(set(old)|set(now)) if old.get(n)!=now.get(n)]
    paths+=['Tools/Session370/capture.py']+[p.relative_to(LAB).as_posix() for p in (LAB/'Tools/Progression424').iterdir() if p.suffix in ('.py','.inl')]
    p=plan.create(paths,task='MAIN424',publish=True,impacts=['transaction'],surfaces=1,baseline=base,
        scope_review='One append-only 28U contract unlocked by three distinct committed deliveries including imported legacy IDs. Existing upgrade/cargo/security/travel/settlement, no new save fields or art. Full native core comparison once, legacy-only increment, one expanded freight path across two client processes per resolution. Three images each: capacity, loaded, refused delivery. Audit flag isolated from ordinary play.')
    write(OUT/'acceptance-plan.json',p)
    write(OUT/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for names in SHOTS.values() for n in names])
    print(p['requiredChecks'])
def verify():
    p=read(OUT/'acceptance-plan.json');full=read(E/'native-current.json');inc=read(E/'compat-current.json');current=sources()
    assert full['hostRestored'] and inc['hostRestored'] and current==inc['sources']
    delta={k for k in set(full['sources'])|set(current) if full['sources'].get(k)!=current.get(k)}
    assert delta=={'Private/WayfarerContractProgression.cpp','Private/WayfarerPackageAudit.cpp','Private/WayfarerProgression424Audit.inl'},delta
    path=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerContractProgression.cpp'
    block='    // Imported pre-ledger campaigns retain already paid IDs here.\n    for(const auto& Value:A(Economy,"legacy_paid"))\n        if(Value.IsValid()&&Value->Type==EJson::String&&!Value->AsString().IsEmpty())Deliveries.Add(Value->AsString());\n'
    t=path.read_text('utf-8');assert t.count(block)==1
    assert hashlib.sha256(t.replace(block,'').encode()).hexdigest()==full['sources']['Private/WayfarerContractProgression.cpp']
    before=E/'source-before/WayfarerPackageAudit.cpp';assert sha(before)==full['sources']['Private/WayfarerPackageAudit.cpp']
    old=before.read_text('utf-8-sig').replace('#include "WayfarerDefense405Audit.inl"','#include "WayfarerDefense405Audit.inl"\n#include "WayfarerProgression424Audit.inl"').replace('if(auto Result=Defense405(R,*Person))','if(auto Result=FParse::Param(FCommandLine::Get(),TEXT("WayfarerProgression424"))?Progression424(R,*Person):Defense405(R,*Person))')
    assert old==(path.parent/'WayfarerPackageAudit.cpp').read_text('utf-8-sig')
    root=Path(full['folder']);more=Path(inc['folder'])
    for folder,phases in ((root,('journey','reopen','save-core')),(more,('compatibility',))):
        for phase in phases:
            assert read(folder/(phase+'.json'))['passed']
            safety=read(folder/(phase+'-safety.json'));assert safety['exitCode']==0 and safety['windows']==safety['endpoints']==0
    baseline=read(Path(read(LAB/'Automation/Evidence/Defense405/native-current.json')['folder'])/'core.json');new=read(root/'core.json')
    def failures(v):return [x['name'] for x in v['checks'] if not x.get('pass',x.get('passed',False))]
    assert all(v['passed'] or failures(v)==failures(baseline[k]) for k,v in new.items())
    write(E/'cpu.json',dict(passed=True,sourceHashes=p['sourceHashes'],native=str(root),compatibility=str(more),
        fullNativeReused=True,legacyIncrementOnly=True,existingCoreFailureSetUnchanged=True,
        receipts={str(f):sha(f) for f in [root/'journey.json',root/'reopen.json',root/'save-core.json',root/'core.json',more/'compatibility.json']},personalSaveAccessed=False))
    for name in p['paths']:
        if name.endswith('.py'):ast.parse((LAB/name).read_text('utf-8-sig'))
    assert sum(map(len,SHOTS.values()))==3 and sha(path.parent/'WayfarerProgression424Audit.inl')==sha(LAB/'Tools/Progression424/packaged.inl')
    from Session370 import capture as runner
    runner.SHOTS=SHOTS
    with tempfile.TemporaryDirectory(prefix='receipt-check-',dir=E) as temporary:
        check=Path(temporary)
        assert not runner.accepted(check,'current-client',720)
        receipt=dict(passed=True,sha256='old-client',height=720,phases=[125,126],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
        write(check/'status.json',receipt);assert not runner.accepted(check,'current-client',720)
        receipt.update(sha256='current-client',pid=123)
        write(check/'status.json',receipt);assert not runner.accepted(check,'current-client',720)
    write(E/'audit-negative.json',dict(passed=True,sourceHashes=p['sourceHashes'],missingReceiptRejected=True,staleClientRejected=True,runningClientRejected=True))
    write(E/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True,captureBudget=True,
        auditRequiresExplicitFlag=True,existingSafetyRunnerRetained=True))
    print('Full proof and legacy-only increment verified; no repeated full journey.')
if __name__=='__main__':{'prepare':prepare,'verify':verify}[sys.argv[1]]()
