#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerFlightGuidance.h"
#include "WayfarerInterface225.h"
#include "WayfarerWorld.h"
#include "WayfarerVesselInterior.h"
#include "Components/PointLightComponent.h"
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

    TGuardValue<bool> Client(GIsClient,true);
    UWorld* Previous=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W0=Instance->GetWorld()){W0->BeginTearingDown();W0->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W0->DestroyWorld(false);GEngine->DestroyWorldContext(W0);}Instance->RemoveFromRoot();GWorld=Previous;};
    FString Error;
    if(!Check(TEXT("actual game map loads"),GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error)))return Finish();
    auto W=Instance->GetWorld();AWayfarerWorld* World=nullptr;AWayfarerMechanisms* Ship=nullptr;
    for(TActorIterator<AActor> It(W);It;++It){It->SetActorTickEnabled(false);if(auto X=Cast<AWayfarerWorld>(*It))World=X;if(auto X=Cast<AWayfarerMechanisms>(*It))Ship=X;}
    if(!Check(TEXT("native bindings initialize"),World&&Ship&&Ship->InitializeBindings()&&World->InitializeBindings()))return Finish();

    const auto Binding=Parse(Read(FPaths::ProjectContentDir()/TEXT("Vessels/C03/bindings.json")));
    const auto Scene=M(Binding,"scene");List Values;TSet<FString> Ids;
    for(auto V0:A(Scene,"lights")){
        auto Row=V0->AsObject();auto D=A(Row,"direction");FVector Direction(D[0]->AsNumber(),D[1]->AsNumber(),D[2]->AsNumber());
        Values.Add(V(Make({{"id",S(Row,"id")},{"duplicate",Ids.Contains(S(Row,"id"))},{"type",S(Row,"type")},
            {"direction",Direction.ToString()},{"norm2",Direction.SizeSquared()},{"unit",FMath::IsNearlyEqual(Direction.SizeSquared(),1.,.001)},
            {"intensity",N(Row,"sourceIntensity")},{"range",N(Row,"rangeCm")},{"cone",N(Row,"coneDegrees")}})).Data);
        Ids.Add(S(Row,"id"));
    }
    Save(TEXT("light-values.json"),Make({{"lights",Values}}));
    WFVesselInterior::FScene Actual;const bool Loaded=Actual.Build(*W,Scene,Error);
    Save(TEXT("scene-load.json"),Make({{"loaded",Loaded},{"error",Error}}));
    Check(TEXT("actual C03 scene load with authored loading lights"),Loaded);
    return Finish();
}
