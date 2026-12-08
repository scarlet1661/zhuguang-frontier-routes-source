#include "WayfarerWorld.h"
#include "WayfarerWorldReference.h"
#include "WayfarerMechanisms.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Engine/GameInstance.h"
#include "EngineUtils.h"
#include "Misc/ScopeExit.h"
#include "Components/BoxComponent.h"
#include "WayfarerProcessing268AuditCommandlet.h"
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
        G.Reset();Store=FWayfarerSaveStore::Fixture(Root);auto Initial=Store->Load();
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
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF491_FIXED"))!=TEXT("MAIN491")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF491_OUT")),Root=FPlatformMisc::GetEnvironmentVariable(TEXT("WF491_FIXTURE")),Mode=FPlatformMisc::GetEnvironmentVariable(TEXT("WF491_PHASE"));
    bool Passed=true;List Checks;
    auto Save=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    auto Check=[&](const TCHAR* Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",FString(Name)},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("SCENE491 %s %s"),Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    auto Finish=[&](){Save(*(Mode+TEXT("-result.json")),Make({{"task","MAIN491"},{"passed",Passed},{"checks",Checks},{"scope","Native map world, physical context and read-only sky/quantum snapshot checks. Not GPU or ordinary Shipping acceptance."},{"personalSaveAccessed",false},{"gpuVerified",false},{"installed",false}}));return Passed?0:7;};
    const FString Proof=FPlatformMisc::GetEnvironmentVariable(TEXT("WF491_PROOF"));
    FRun F(Root/TEXT("save_scene"));
    if(!Check(TEXT("reuse exact durable industrial berth snapshot"),F.Seed(Parse(Read(Proof/TEXT("foreign-before-trade.json"))))))return Finish();
    F.Remote();const auto Unchanged=Json(F.D());
    auto Space=WFFlightSpace::Read(*F.G);auto Sky=WFWorldReference::Read(*F.G,FVector3d::ZeroVector);
    bool NoHomeBodies=Sky.Bodies.Num()==3;for(const auto& D:Sky.Bodies)NoHomeBodies&=!D.Visible;
    Check(TEXT("foreign sky has no home planets or atmosphere and its own sun"),Space.Valid&&Space.Bodies.IsEmpty()&&NoHomeBodies&&Sky.Valid&&Sky.Star.Visible&&Sky.Star.Direction.IsUnit()&&
        !WFWorldReference::StarCenter(TEXT("neighbor_industrial")).Equals(WFWorldReference::StarCenter()));
    Check(TEXT("industrial services expose trade but no impossible upgrades or contracts"),B(F.G->Session.Quote(TEXT("parts"),8,true),"ok")&&
        !B(F.G->Session.UpgradeQuote(TEXT("hold")),"ok")&&!B(F.G->Session.OrderOffer(TEXT("relief")),"acceptable")&&Json(F.D())==Unchanged);
    {FRun Crossing(Root/TEXT("save_crossing"));
     if(!Check(TEXT("restore real return crossing for presentation"),Crossing.Seed(Parse(Read(Proof/TEXT("return-paused.json"))))))return Finish();
     auto P=WFFlightSpace::Read(*Crossing.G);
     Check(TEXT("paused interstellar picture retains source system and quantum layer"),P.Valid&&P.FrameId==TEXT("industrial_exchange")&&P.Bodies.IsEmpty()&&P.Transit.ShowQuantum&&!P.Transit.Animate);
     Crossing.Remote();if(!Check(TEXT("C resumes crossing without making a stellar-route assumption"),Crossing.G->Travel()))return Finish();
     for(int J=0;J<350;++J)Crossing.G->TickNavigation(.02f,true);
     P=WFFlightSpace::Read(*Crossing.G);WFInterstellar::FPlan IP;WFInterstellar::FState IS;Crossing.G->InterstellarSample(IP,IS);
     Check(TEXT("crossing quantum phase remains visible in walking cockpit and exterior"),P.Valid&&P.Transit.ShowQuantum&&P.Transit.Animate&&WFInterstellar::Phase(IP,IS)==WFInterstellar::EPhase::Crossing);
     bool AllViews=true;for(int V0=0;V0<3;++V0){Crossing.G->SetPresentationView(V0==0,V0==1);const auto Q=WFFlightSpace::Read(*Crossing.G);AllViews&=Q.Valid&&Q.Transit.ShowQuantum&&Q.FrameId==TEXT("industrial_exchange");}
     Check(TEXT("view changes cannot switch systems or erase active quantum effects"),AllViews);
    }
    TGuardValue<bool> Client(GIsClient,true);
    UWorld* Previous=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W0=Instance->GetWorld()){W0->BeginTearingDown();W0->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W0->DestroyWorld(false);GEngine->DestroyWorldContext(W0);}Instance->RemoveFromRoot();GWorld=Previous;};
    FString Error;
    if(!Check(TEXT("actual existing game map loads without GPU"),GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error)))return Finish();
    auto W=Instance->GetWorld();AWayfarerWorld* World=nullptr;AWayfarerMechanisms* Ship=nullptr;
    for(TActorIterator<AActor> It(W);It;++It){It->SetActorTickEnabled(false);if(auto X=Cast<AWayfarerWorld>(*It))World=X;if(auto X=Cast<AWayfarerMechanisms>(*It))Ship=X;}
    if(!Check(TEXT("native port root and reused modules initialize"),World&&Ship&&Ship->InitializeBindings()&&World->InitializeBindings()))return Finish();
    Ship->SetDocked(false,true);Ship->SetLanding(true,true);
    if(!Check(TEXT("existing measured hull and isolated contexts admit industrial scene"),World->ConfigureSurfaceHull()&&World->ConfigureStellarContexts()&&World->ConfigureOuterRegionArt()))return Finish();
    auto RootPort=World->Resolve(TEXT("world/industrial_exchange"));
    if(!Check(TEXT("separate industrial root uses real accepted hull assets"),RootPort&&World->SetStellarContext(TEXT("industrial_exchange"),true)))return Finish();
    World->SetFlightPose(F.G->NavigationPosition(),F.G->NavigationRotation());
    auto Context=World->AuditStellarContext(),Art=World->AuditOuterArt();Save(TEXT("world-context.json"),Context);Save(TEXT("world-art.json"),Art);
    int Foreign=0,Wrong=0;for(auto V0:A(Art,"pieces")){auto R0=V0->AsObject();if(B(R0,"visible")){++Foreign;if(!S(R0,"id").StartsWith(TEXT("industrial_exchange/")))++Wrong;}}
    Check(TEXT("only industrial modules and contacts are active at foreign berth"),B(Context,"passed")&&I(Context,"contacts")>0&&I(Context,"inactiveContacts")==0&&Foreign>15&&Wrong==0);
    auto A0=F.G->Flight.State,B0=A0;A0.Position.Z-=1000;A0.Dock.Empty();B0.Dock.Empty();A0.Yaw=B0.Yaw=A0.Pitch=B0.Pitch=0;
    Check(TEXT("actual measured hull clears the straight industrial approach and berth"),World->SurfaceClearance(A0,B0));
    TArray<USceneComponent*> Children;RootPort->GetChildrenComponents(true,Children);
    int Pads=0;for(auto C:Children)if(auto Pad=Cast<UBoxComponent>(C)){++Pads;Check(TEXT("industrial pad retains existing grounded boarding datum"),FMath::IsNearlyEqual(Pad->GetRelativeLocation().Z+25,FMath::Min(-165.,World->NavigationHull().Min.Z-2.),.01)&&Pad->GetCollisionResponseToChannel(ECC_Pawn)==ECR_Block);}
    Check(TEXT("industrial port owns one platform collider"),Pads==1);
    World->SetStellarContext(TEXT("haven"),false);
    Context=World->AuditStellarContext();bool Hidden=true;for(auto C:Children){Hidden&=!C->IsVisible();if(auto P=Cast<UPrimitiveComponent>(C))Hidden&=P->GetCollisionEnabled()==ECollisionEnabled::NoCollision;}
    Check(TEXT("legacy home visibility never enables coincident foreign pad or meshes"),B(Context,"passed")&&Hidden);
    {FRun Home(Root/TEXT("save_home"));Home.Seed(Parse(Read(Proof/TEXT("roundtrip-final.json"))));const auto P=WFFlightSpace::Read(*Home.G);const auto H0=WFWorldReference::Read(*Home.G,FVector3d::ZeroVector);
     Check(TEXT("return restores home celestial identities without changing the campaign"),P.Valid&&P.Bodies.Num()==2&&H0.Valid&&H0.Bodies.Num()==3&&H0.Bodies[0].Visible);}
    Save(TEXT("scene-values.json"),Make({{"foreignMeshes",Foreign},{"foreignContacts",I(Art,"contacts")},{"bodyCount",Space.Bodies.Num()},{"sourceSnapshotUnchanged",Json(F.D())==Unchanged}}));
    return Finish();
}
