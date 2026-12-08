"""Reuse the guarded native harness; test only new MAIN495/496 integration risks."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;sys.path.insert(0,str(L/'Tools'))
from Review496.receive import read,write,sha,E
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
names={r['path'].split('Source/WayfarerRuntime/',1)[1] for f in ('source-integration.json','interior-integration.json') for r in read(E/f)['files']}
write(T/'baseline.json',{n:sha(S/n) for n in names})
t=(L/'Tools/Interstellar494/verify.py').read_text('utf8').replace("E = L/'Automation/Evidence/Interstellar494'","E = L/'Automation/Evidence/Review496'")
t=t.replace("for group in ('World428','Relay435'):","for group in ('World428','Relay435','Station434','Industrial495','Wayfarer/Runtime/Manufacturing','Wayfarer/Inspection471'):")
t=t.replace("OuterRegionArt=True\\n'","OuterRegionArt=True\\nStationInterior=True\\n'")
t=t.replace("task='MAIN494'","task='MAIN497'").replace('save_interstellar491_','save_industrial497_')
t=t.replace('Industrial world root, reused accepted station meshes, local collision ownership and system-relative sky/quantum rendering. One read-only refit gate. No transaction/schema change; reuse MAIN490 economic/store proof. Real-map NullRHI only; GPU and ordinary client remain pending.',
    'New private industrial shell/interior, readonly interstellar flags/labels and preview asset. Test active/inactive context, trade-only reach, route capsule and window rays. No navigation algorithm/transaction/schema changes; reuse MAIN487-494 unchanged results.')
(T/'verify.py').write_bytes(t.encode('utf8'))
old=(L/'Tools/Interstellar494/probes.cpp').read_text('utf8');prefix=old[:old.index('    const FString Proof=')]
prefix=prefix.replace('#include "Components/BoxComponent.h"','#include "Components/BoxComponent.h"\n#include "Components/StaticMeshComponent.h"\n#include "Engine/StaticMesh.h"\n#include "PhysicsEngine/BodySetup.h"')
prefix=prefix.replace('"MAIN494"},{"passed"','"MAIN497"},{"passed"')
body=r'''
    const FString Proof=FPlatformMisc::GetEnvironmentVariable(TEXT("WF494_PROOF"));
    FRun Crossing(Root/TEXT("cross"));
    if(!Check(TEXT("load independent saved transfer"),Crossing.Seed(Parse(Read(Proof/TEXT("return-paused.json"))))))return Finish();
    auto UI=WFUI225::Read(*Crossing.G);const auto Before=Json(Crossing.D());
    Check(TEXT("reopen exposes explicit C resume and forbids X without message parsing"),UI.Interstellar&&UI.InterstellarResumeRequired&&!UI.CanCancelInterstellar&&UI.Distance==TEXT("—")&&UI.Eta<0&&Json(Crossing.D())==Before);
    Crossing.Remote();if(!Check(TEXT("existing C command resumes"),Crossing.G->Travel()))return Finish();
    UI=WFUI225::Read(*Crossing.G);
    Check(TEXT("live preparation exposes cancel and clears resume flag"),UI.Interstellar&&UI.CanCancelInterstellar&&!UI.InterstellarResumeRequired&&UI.Eta>=0&&WFUI225::Semantic(UI,0).Contains(TEXT("剩余")));
    WFInterstellar::FPlan P;WFInterstellar::FState State;
    if(!Crossing.Until([&](){Crossing.G->InterstellarSample(P,State);return WFInterstellar::Phase(P,State)==WFInterstellar::EPhase::Crossing;}))return Finish();
    UI=WFUI225::Read(*Crossing.G);
    Check(TEXT("crossing forbids cancel and shows actual remaining time, no cross-frame distance"),UI.Interstellar&&!UI.CanCancelInterstellar&&!UI.InterstellarResumeRequired&&UI.Eta==FMath::CeilToDouble(P.Duration()-State.Elapsed)&&UI.Distance==TEXT("—"));
    Crossing.G->Pause();UI=WFUI225::Read(*Crossing.G);
    Check(TEXT("pause hides clock and actions, not a new resume-required state"),UI.Interstellar&&UI.Eta<0&&!UI.CanCancelInterstellar&&!UI.InterstellarResumeRequired);
    Save(TEXT("snapshot-fields.json"),Make({{"Interstellar",UI.Interstellar},{"CanCancelInterstellar",UI.CanCancelInterstellar},{"InterstellarResumeRequired",UI.InterstellarResumeRequired},{"Distance",UI.Distance},{"Eta",UI.Eta}}));
    auto Core=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Wayfarer/Runtime/Manufacturing/SM_JumpCore"));
    Check(TEXT("core preview asset loads with existing three installed materials"),Core&&Core->GetStaticMaterials().Num()==3&&Core->GetNumLODs()==1&&Core->GetBoundingBox().GetSize().Equals(FVector(158.5,98,94),.01));
    TGuardValue<bool> Client(GIsClient,true);
    UWorld* Previous=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W0=Instance->GetWorld()){W0->BeginTearingDown();W0->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W0->DestroyWorld(false);GEngine->DestroyWorldContext(W0);}Instance->RemoveFromRoot();GWorld=Previous;};
    FString Error;
    if(!Check(TEXT("actual game map loads"),GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error)))return Finish();
    auto W=Instance->GetWorld();AWayfarerWorld* World=nullptr;AWayfarerMechanisms* Ship=nullptr;
    for(TActorIterator<AActor> It(W);It;++It){It->SetActorTickEnabled(false);if(auto X=Cast<AWayfarerWorld>(*It))World=X;if(auto X=Cast<AWayfarerMechanisms>(*It))Ship=X;}
    if(!Check(TEXT("native bindings initialize"),World&&Ship&&Ship->InitializeBindings()&&World->InitializeBindings()))return Finish();
    Ship->SetDocked(false,true);Ship->SetLanding(true,true);
    if(!Check(TEXT("both independent port interiors configure"),World->ConfigureSurfaceHull()&&World->ConfigureStellarContexts()&&World->ConfigureOuterRegionArt()&&World->ConfigureStationInterior()))return Finish();
    World->DockedPort=TEXT("industrial_exchange");World->SetStellarContext(TEXT("industrial_exchange"),true);
    auto Art=World->AuditOuterArt(),Inside=World->AuditStationInterior(TEXT("industrial_exchange")),Home=World->AuditStationInterior();
    Save(TEXT("world-art.json"),Art);Save(TEXT("interior.json"),Inside);
    int Private=0,Wrong=0,Windows=0;bool HomeShell=false;
    for(auto V0:A(Art,"pieces")){auto R0=V0->AsObject();const auto Id=S(R0,"id"),Asset=S(R0,"asset");
        if(Id.StartsWith(TEXT("industrial_exchange/"))&&Asset.StartsWith(TEXT("/Game/Industrial495/")))++Private;
        if(Id==TEXT("industrial_exchange/006")&&Asset.Contains(TEXT("TerminalWindow")))++Windows;
        if(Id==TEXT("outer_hub/006"))HomeShell=Asset.StartsWith(TEXT("/Game/Station434/"));
        if(Id.StartsWith(TEXT("outer_hub/"))&&Asset.StartsWith(TEXT("/Game/Industrial495/")))++Wrong;
    }
    Check(TEXT("eight foreign-only replacements; home window untouched"),Private==8&&Windows==1&&Wrong==0&&HomeShell);
    Check(TEXT("industrial interior visible, home interior and collision inactive"),B(Inside,"ready")&&I(Inside,"visible")==32&&I(Inside,"contacts")>30&&I(Home,"visible")==0&&I(Home,"contacts")==0);
    FVector Point,Normal,Unused;
    if(!Check(TEXT("trade exists, supply is explicitly absent"),World->StationServicePoint(TEXT("station_trade"),Point,Normal)&&!World->StationServicePoint(TEXT("station_supply"),Unused,Unused)))return Finish();
    Check(TEXT("trade reach obeys front side and 220 cm range"),World->StationServiceReach(TEXT("station_trade"),Point+Normal*150)&&!World->StationServiceReach(TEXT("station_trade"),Point-Normal*150)&&!World->StationServiceReach(TEXT("station_trade"),Point+Normal*221));
    auto Parent=World->Resolve(TEXT("world/industrial_exchange"));
    FTransform Frame=Parent->GetComponentTransform();Frame.AddToTranslation(Frame.TransformVector(FVector(0,0,N(Inside,"floorShiftCm"))));
    bool Route=true;List Hits;
    const TArray<FVector> Stops={FVector(0,6100,-69),FVector(0,8400,-69),FVector(0,8750,-69),FVector(0,9450,-69),FVector(0,10000,-69),FVector(-316,10730,-69)};
    for(int J=1;J<Stops.Num();++J){FHitResult Hit;FCollisionQueryParams Q(SCENE_QUERY_STAT(Industrial497Walk),false);
        const bool Block=W->SweepSingleByChannel(Hit,Frame.TransformPosition(Stops[J-1]),Frame.TransformPosition(Stops[J]),Frame.GetRotation(),ECC_Pawn,FCollisionShape::MakeCapsule(32,92),Q);
        Route&=!Block;if(Block)Hits.Add(V(Make({{"segment",J},{"component",Hit.GetComponent()?Hit.GetComponent()->GetName():TEXT("unknown")},{"fraction",Hit.Time}})).Data);
    }
    Save(TEXT("route-hits.json"),Make({{"hits",Hits}}));Check(TEXT("player capsule clears doors and route to trade counter"),Route);
    World->DockedPort=TEXT("outer_hub");World->SetStellarContext(TEXT("outer_hub"),true);
    Inside=World->AuditStationInterior(TEXT("industrial_exchange"));Home=World->AuditStationInterior();
    Check(TEXT("switching port disables industrial contacts and preserves north supplies"),I(Inside,"visible")==0&&I(Inside,"contacts")==0&&I(Home,"visible")==28&&World->StationServicePoint(TEXT("station_supply"),Point,Normal));
    return Finish();
}
'''
(T/'probes.cpp').write_bytes((prefix+body).encode('utf8'))
print('Native harness prepared for explicit flags, private meshes, isolated station services and capsule route.')
