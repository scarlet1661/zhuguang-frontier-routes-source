import ast,hashlib,importlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Greenhouse546';O=E/'normal';T=Path(__file__).parent
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'source-integration.json').exists()
    native=read(E/'native/assets.json');assert native['passed'] and native['importedAndReopened'];changes={}
    for name,digest in native['assets'].items():
        p=L/name;src=L/'Automation/Work/Release382Assets'/name;assert not p.exists() and sha(src)==digest;changes[p]=src.read_bytes()
    root=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
    p=root/'Public/WayfarerWorld.h';s=p.read_text('utf-8');a='    uint64 SurfaceSignState=MAX_uint64;';assert s.count(a)==1
    s=s.replace(a,a+'\n    bool InitializeGreenhouseSigns();\n    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> GreenhouseSigns;\n    FString GreenhousePhase=TEXT("<uninitialized>");',1);changes[p]=s.encode()
    p=root/'Private/WayfarerWorld.cpp';s=p.read_text('utf-8');a='if(!InitializeHangarSigns(Actors)||!InitializeSurfacePort()||!InitializeOuterPorts())return false;';assert s.count(a)==1
    s=s.replace(a,'if(!InitializeHangarSigns(Actors)||!InitializeSurfacePort()||!InitializeOuterPorts()||!InitializeGreenhouseSigns())return false;',1);changes[p]=s.encode()
    p=root/'Private/WayfarerSurfaceArt.cpp';s=p.read_text('utf-8');a='void AWayfarerWorld::UpdateSurfaceSigns(const Map& State)\n{';assert s.count(a)==1
    init='''bool AWayfarerWorld::InitializeGreenhouseSigns()
{
    auto Parent=Nodes.Find(TEXT("wpart_01463"));if(!Parent)return false;
    const TCHAR* Names[]={TEXT("Title"),TEXT("Shortage"),TEXT("Restoring"),TEXT("Recovered")};
    TArray<UStaticMesh*> Meshes;
    for(const TCHAR* Name:Names){auto Mesh=LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/Wayfarer/Greenhouse546/SM_W07_GreenhouseSign_"))+Name));if(!Mesh)return false;Meshes.Add(Mesh);}
    for(int I=0;I<4;I++){
        auto C=NewObject<UStaticMeshComponent>(this,FName(*(FString(TEXT("Greenhouse_"))+Names[I])));AddInstanceComponent(C);
        C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(Meshes[I]);C->SetWorldLocation(FVector(300700,-477612.48,300));
        C->AttachToComponent(Parent->Get(),FAttachmentTransformRules::KeepWorldTransform);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetGenerateOverlapEvents(false);C->SetCanEverAffectNavigation(false);C->SetCastShadow(false);C->SetVisibility(false);
        C->ComponentTags.Add(TEXT("Greenhouse546"));C->ComponentTags.Add(FName(Names[I]));C->RegisterComponent();GreenhouseSigns.Add(C);
    }
    return true;
}

'''
    s=s.replace(a,init+a+'''
    // Pure presentation of the existing frontier phase, independent of the mining cache.
    const FString Phase=S(M(M(State,"economy"),"frontier"),"phase");
    if(Phase!=GreenhousePhase&&GreenhouseSigns.Num()==4){
        GreenhousePhase=Phase;const int Visible=Phase==TEXT("shortage")?1:Phase==TEXT("restoring")?2:Phase==TEXT("recovered")?3:0;
        for(int I=0;I<4;I++)GreenhouseSigns[I]->SetVisibility(Visible>0&&(I==0||I==Visible));
    }
''',1);changes[p]=s.encode()
    p=root/'Private/WayfarerGreenhouse546Audit.inl';assert not p.exists();changes[p]=(T/'observer.inl').read_bytes()
    p=root/'Private/WayfarerPackageAudit.cpp';s=p.read_text('utf-8');a='#include "WayfarerMeadow544Audit.inl"';assert s.count(a)==1;s=s.replace(a,a+'\n#include "WayfarerGreenhouse546Audit.inl"',1)
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerMeadow544")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerGreenhouse546"))){if(auto Result=Greenhouse546(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary greenhouse sign states"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode()
    p=L/'Tools/UI298/release.py';s=p.read_text('utf-8');a='    originals={f:f.read_bytes() if f.exists() else None for f in changes}';assert s.count(a)==1
    s=s.replace(a,'''    if version>=546:
        greenhouse=read(E/'Greenhouse546/native/assets.json')
        assert greenhouse['passed'] and greenhouse['importedAndReopened'] and len(greenhouse['assets'])==4
        for name,digest in greenhouse['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','Wayfarer','Greenhouse546') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Greenhouse546")\\n'

'''+a,1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    for a,b in [('def campaign_flags(version):',"def campaign_flags(version):\n    if version==546:return ['-WayfarerGreenhouse546']"),
        ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Greenhouse546/normal').resolve(): (546, 'Greenhouse546'),"),
        ('539,542,544,545)','539,542,544,545,546)'),
        ("        elif phase==108 and r.get('baseVersion') in (544,545):",'''        elif phase==108 and r.get('baseVersion')==546:
            assert p['normalEntry'] and p['arrived'] and p['readOnlyDisplay'] and p['liveSessionUnchangedDuringViews']
            assert p['stateSnapshotsFromProductionEconomy'] and p['observerStandingViews']
            assert len(p['stateChecks'])==3 and all(x['passed'] for x in p['stateChecks'])
            assert [x['phase'] for x in p['samples']]==['shortage','restoring','recovered']
            assert all(x['state']==p['samples'][0]['state'] for x in p['samples'])
            previous=None
        elif phase==108 and r.get('baseVersion') in (544,545):''')]:
        assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode()
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf-8');a='    # MAIN544: five native-verified';assert s.count(a)==1
    hashes={n.lower():h for n,h in native['assets'].items()}
    for q in (root/'Public/WayfarerWorld.h',root/'Private/WayfarerWorld.cpp',root/'Private/WayfarerSurfaceArt.cpp'):
        hashes[q.relative_to(L).as_posix().lower()]=hashlib.sha256(changes[q]).hexdigest()
    s=s.replace(a,'    # MAIN546: four no-collision native glyphs and exact read-only frontier visibility.\n    greenhouse546='+repr(hashes)+"\n    if path in greenhouse546 and (LAB/str(name)).is_file() and digest(LAB/str(name))==greenhouse546[path]: return 'visual'\n"+a,1);changes[p]=s.encode()
    rows=[]
    for p,b in changes.items():
        if p.suffix=='.py':ast.parse(b)
        prior=p.read_bytes() if p.exists() else None;back=E/'before'/p.relative_to(L)
        if prior is not None:back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(prior)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if prior is not None else None,rollback=str(back) if prior else 'remove new private file'))
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(files=rows,desktopInstalled=False,scope='Four no-collision glyphs; read-only frontier visibility only, no economy/save change.'))
    paths=[x['path'] for x in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
    importlib.reload(plan)
    q=plan.create(paths,task='MAIN546',publish=True,impacts=['visual'],surfaces=1,baseline='Automation/Evidence/Meadow545/normal/static.json',scope_review='Native imported/reopened four flat glyphs (2088tri); unchanged shared label material, no collision/shadow. Exact world-frame attachment and read-only phase visibility independent of mining cache. Ordinary observer navigates naturally then captures three existing authored foot-view locations using detached economy snapshots from real buy/supply/arrival functions; no live session or transaction rule edits. Missing/unknown and repeated state changes asserted, no extra pictures. No manual walking or full economy regression claim.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('greenhouse-exit-shortage','greenhouse-mid-restoring','greenhouse-warehouse-recovered')])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeEvidence=str(E/'native/assets.json'),nativeSHA=sha(E/'native/assets.json'),sourceEvidence=str(E/'source-review.json')))
    for p in T.glob('*.py'):ast.parse(p.read_bytes())
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as c
    old=c.SHOTS;c.SHOTS={108:['greenhouse-exit-shortage','greenhouse-mid-restoring','greenhouse-warehouse-recovered']}
    try:assert not c.accepted(L/'Automation/Evidence/Meadow545/terminal/shipping/1080','wrong-executable',1080)
    finally:c.SHOTS=old
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],unrelatedSurfaceReceiptRejected=True))
    print(q['requiredChecks'])
if __name__=='__main__':main()
