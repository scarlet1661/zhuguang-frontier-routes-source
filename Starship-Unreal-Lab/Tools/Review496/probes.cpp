#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerFlightGuidance.h"
#include "WayfarerInterface225.h"
#include "WayfarerWorld.h"
#include "WayfarerWorldReference.h"
#include "WayfarerMechanisms.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Engine/GameInstance.h"
#include "EngineUtils.h"
#include "Misc/ScopeExit.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/BodySetup.h"
#include "WayfarerGameplay.h"
#include "WayfarerSaveStore.h"
#include "WayfarerEconomy.h"
#include "WayfarerManufacturing.h"
#include "WayfarerManufacturingPanel.h"
#include "WayfarerTradePanel.h"
#include "WayfarerShipProfile.h"
#include "WayfarerFleet.h"
#include "WayfarerBusiness.h"
#include "WayfarerReliabilityAudit.h"
#include "WayfarerTransportAudit.h"
#include "WayfarerFarmTradeAudit.h"
#include "WayfarerMineTradeAudit.h"
#include "WayfarerRepairAudit.h"
#include "WayfarerEngineerAudit.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
using namespace WFData;
namespace {
FString Read(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return T;}
struct FRun {
    FString Root;TUniquePtr<FWayfarerSaveStore> Store;TUniquePtr<FWayfarerGameplay> G;FWayfarerCargo Cargo;
    bool WriteOk=true,RejectDock=false;int Writes=0;
    FRun(const FString& P):Root(P){Open();}
    void Open(){
        G.Reset();Store=FWayfarerSaveStore::Fixture(Root);checkf(Store,TEXT("Audit fixture must use a save_ leaf under Automation/Verification"));auto Initial=Store->Load();
        G=MakeUnique<FWayfarerGameplay>(Initial,Cargo,[this](const Map& D){if(!WriteOk||(RejectDock&&S(M(D,"flight"),"dock")==TEXT("industrial_exchange")))return false;++Writes;return Store->Persist(D);},[](int,int){return 99;});
        G->Session.ReadOnly=Store->ReadOnly;G->StellarEnabled=true;
        G->Session.RapidQuantumCandidate=G->Session.InterstellarCandidate=true;
        G->Flight.ConfigureSurfacePorts({WFSurface::AgriculturalProfile(),WFSurface::MiningProfile()},
            [](FVector3f A,FVector3f B){return !A.ContainsNaN()&&!B.ContainsNaN();},
            [](const FWayfarerFlightSnapshot& A,const FWayfarerFlightSnapshot& B){return !A.Position.ContainsNaN()&&!B.Position.ContainsNaN();});
        Cargo.Sync(Initial);
    }
    Map D()const{return G->Session.Data();}Map E()const{return M(D(),"economy");}
    bool Seed(const Map& X){if(!Store->Persist(X))return false;Open();return G->Session.IsValid();}
    void Remote(){G->External=true;G->Resume();}
    bool Until(TFunction<bool()> End,int Max=24000){for(int I=0;I<Max&&!End();++I){G->TickNavigation(.02f,true);if(G->Flight.SaveFailed)break;}return End();}
    bool Fly(const FString& Port){return G->ChooseDestination(Port)&&G->Travel()&&Until([&](){return G->Session.Dock()==Port;});}
    bool Drain(){for(int I=0;I<20000&&Cargo.Busy();++I)Cargo.Tick(.05f,true);return !Cargo.Busy();}
};
int Count(const Map& E,const FString& Kind){int N=0;for(auto V:A(E,"ledger"))if(S(V->AsObject(),"kind")==Kind)++N;return N;}
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF494_FIXED"))!=TEXT("MAIN494")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF494_OUT")),Root=FPlatformMisc::GetEnvironmentVariable(TEXT("WF494_FIXTURE")),Mode=FPlatformMisc::GetEnvironmentVariable(TEXT("WF494_PHASE"));
    bool Passed=true;List Checks;
    auto Save=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    auto Check=[&](const TCHAR* Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",FString(Name)},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("DISPLAY494 %s %s"),Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    auto Finish=[&](){Save(*(Mode+TEXT("-result.json")),Make({{"task","MAIN497"},{"passed",Passed},{"checks",Checks},{"scope","Native map world, physical context and read-only sky/quantum snapshot checks. Not GPU or ordinary Shipping acceptance."},{"personalSaveAccessed",false},{"gpuVerified",false},{"installed",false}}));return Passed?0:7;};

    const FString Proof=FPlatformMisc::GetEnvironmentVariable(TEXT("WF494_PROOF"));
    FRun Crossing(Root/TEXT("save_cross"));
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
