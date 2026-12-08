"""Fixed camera corrections and six automatic LOD probes, isolated MAIN206 only."""
from pathlib import Path
import sys,os,json,hashlib,shutil,subprocess,ctypes
L=Path(__file__).resolve().parents[1];O=L/'Automation/Evidence/CockpitBatches-20261028';E=L/'Automation/Evidence'
def read(p):
    b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf-8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert not ctypes.windll.shell32.IsUserAnAdmin()
ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
assert all(sha(L/p)==v for p,v in read(O/'protected-before.json').items())
action=sys.argv[1:];assert action in (['native'],['prepare'])
native=Path(read(O/'native-run.json')['host'])
if action==['native']:
    shutil.copy2(L/'Tools/Cockpit206-probes.py',native/'probes206.py')
    env=os.environ.copy();env.update(WAYFARER_COCKPIT206_ASSEMBLY='MAIN206',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    args=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(native/'HostProject.uproject'),'-run=pythonscript','-script='+str(native/'probes206.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoCrashDialog','-notraceserver','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-abslog='+str(native/'probes206.log')]
    with (O/'probes.stdout.log').open('wb') as f:r=subprocess.run(args,cwd=native,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False,timeout=360)
    shutil.copy2(native/'probes206.log',O/'probes.log');assert r.returncode==0
    d=read(native/'probes206-result.json');assert d['passed'];write(O/'probes.json',d)
else:
    first=E/'ShippingAcceptance/20261028-102817-0fd17742';assert read(first/'status.json')['passed']
    assert read(L/'Automation/shipping-acceptance-authorization.json')['consumed']
    plan=read(O/'plan.json');assert plan['viewCount']==40 and 'candidateVariant' not in plan
    h=Path(plan['host']);assert h.parent==Path(os.environ['TEMP'])/'WayfarerPackaging'
    before=O/'player40';before.mkdir()
    for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(E/name,before/name)
    shutil.copy2(O/'plan.json',before/'plan.json');shutil.copy2(O/'authorization.json',before/'authorization.json')
    shutil.copy2(L/'Tools/Cockpit206-runtime-body.inc',before/'runtime-body.inc')
    assert read(O/'probes.json')['passed']
    for p in (native/'Content/Cockpit206').glob('Probe*.uasset'):
        rel=p.relative_to(native).as_posix();dst=h/rel;assert not dst.exists();shutil.copy2(p,dst);plan['cockpitAssets'][rel]=sha(p)
    assert len(plan['cockpitAssets'])==178
    body=(L/'Tools/Cockpit206-runtime-body.inc').read_text('utf-8')
    edits=[
      ('List CockpitImages206,CockpitInteraction206; FString CockpitCampaign206;', '''List CockpitImages206,CockpitInteraction206; FString CockpitCampaign206;
TArray<TPair<TWeakObjectPtr<UStaticMeshComponent>,bool>> CockpitHidden206;
TArray<TStrongObjectPtr<UStaticMesh>> CockpitProbes206;
const TCHAR* CockpitProbeParts206[]={TEXT("part_00080"),TEXT("part_00092"),TEXT("part_00133"),TEXT("part_00134"),TEXT("part_00142"),TEXT("part_00143")};'''),
      ('CockpitView206>=40','CockpitView206>=82'),
      ('        Check(TEXT("cockpit visual inspection preserves campaign"),','        for(auto& Item:CockpitHidden206)if(auto C=Item.Key.Get())C->SetVisibility(Item.Value);\n        Check(TEXT("cockpit visual inspection preserves campaign"),'),
      ('cockpit-18-17.png','cockpit-18-01.png'),
      ('''    const int Variant=CockpitView206<16?0:1;
    const int View=CockpitView206<32?CockpitView206%16:(CockpitView206-32)%4+2;
    const int Forced=CockpitView206<32?0:(CockpitView206-32)/4+2;''','''    const bool Isolated=CockpitView206>=4,Colour=Isolated&&CockpitView206<58;
    const int Variant=Isolated?1:CockpitView206%2,View=CockpitView206<2?6:7;
    const int ProbeIndex=Colour?(CockpitView206-4)/9:Isolated?(CockpitView206-58)/4:-1;
    const int ProbeStep=Colour?(CockpitView206-4)%9:Isolated?(CockpitView206-58)%4:-1;
    const int Forced=!Isolated||Colour?0:ProbeStep<2?ProbeStep+1:ProbeStep;
    const float Distances[]={250,370,450,770,950,770,450,370,250};
    const float Distance=Colour?Distances[ProbeStep]:Isolated?(ProbeStep<2?420:840):0;
    UStaticMeshComponent* ProbeComponent=nullptr;'''),
      ('CockpitView206==0||CockpitView206==16','CockpitView206==0||CockpitView206==1'),
      ('FVector(785,-122,131),FVector(625,0,185)','FVector(750,-160,136),FVector(695,65,187)'),
      ('const bool Moving=View>=10&&CockpitView206<32;','const bool Moving=false;'),
      ('const FVector Eye=Moving?','FVector Eye=Moving?'),('const FVector Target=Moving?','FVector Target=Moving?'),
      ('    P->SetBase(static_cast<UPrimitiveComponent*>(nullptr));P->GetCharacterMovement()->StopMovementImmediately();','''    if(Isolated){
        if(CockpitHidden206.IsEmpty()){
            for(TActorIterator<AActor> It(R.GetWorld());It;++It){TArray<UStaticMeshComponent*> Components;It->GetComponents(Components);for(auto C:Components){CockpitHidden206.Emplace(C,C->IsVisible());C->SetVisibility(false);}}
            for(const TCHAR* Part:CockpitProbeParts206){const FString Path=FString(TEXT("/Game/Cockpit206/Probe_"))+Part+TEXT(".Probe_")+Part;auto Probe=LoadObject<UStaticMesh>(nullptr,*Path);if(!Check(TEXT("fixed colour probe cooked ")+FString(Part),Probe&&Probe->GetNumLODs()==3))return Result();CockpitProbes206.Emplace(Probe);}
        }
        for(auto& D:CockpitParts206){auto C=D.Component.Get();C->SetVisibility(D.Part==CockpitProbeParts206[ProbeIndex]);if(D.Part==CockpitProbeParts206[ProbeIndex]){ProbeComponent=C;C->SetStaticMesh(Colour?CockpitProbes206[ProbeIndex].Get():D.Candidate.Get());C->EmptyOverrideMaterials();C->SetForcedLodModel(Forced);}}
        if(!Check(TEXT("probe static visual found"),ProbeComponent!=nullptr))return Result();
        Target=ProbeComponent->Bounds.Origin;Eye=Target+FVector(-1,-.25,.45).GetSafeNormal()*Distance;
    }
    P->SetBase(static_cast<UPrimitiveComponent*>(nullptr));P->GetCharacterMovement()->StopMovementImmediately();'''),
      ('CockpitFrames206>(Moving?4:90)','CockpitFrames206>(Colour?16:90)'),
      ('{"moving",Moving},{"eyeCm",','{"moving",Moving},{"isolatedVisibility",Isolated},{"colourDiagnostic",Colour},{"probePart",FString(Isolated?CockpitProbeParts206[ProbeIndex]:TEXT(""))},{"probeDistanceCm",Distance},{"eyeCm",')
    ]
    for a,b in edits:assert body.count(a)==1,a;body=body.replace(a,b)
    dst=L/'Tools/Cockpit206-runtime-supplement.inc';assert not dst.exists();dst.write_text(body,'utf-8')
    shutil.copy2(dst,h/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCockpit206.inl')
    plan.update(candidateVariant='cockpit-lod1',viewCount=82)
    write(O/'plan.json',plan);write(E/'runtime-package-plan.json',plan)
    old=h/'uat-started.json';new=h/'uat-started-player40.json';assert old.exists() and not new.exists();old.rename(new)
assert all(sha(L/p)==v for p,v in read(O/'protected-before.json').items())
print(action[0]+' completed')
