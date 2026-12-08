#include "WayfarerDocking264AuditCommandlet.h"
#include "WayfarerWorld.h"
#include "WayfarerMechanisms.h"
#include "WayfarerFlight.h"
#include "WayfarerSession.h"
#include "WayfarerSaveStore.h"
#include "WayfarerData.h"
#include "Engine/GameInstance.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Components/BoxComponent.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Misc/ScopeExit.h"
#include "Modules/ModuleManager.h"
using namespace WFData;
UWayfarerDocking264AuditCommandlet::UWayfarerDocking264AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerDocking264AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_DOCKING264_FIXED"))!=TEXT("MAIN264")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi"))||!FPaths::FileExists(FPaths::ProjectDir()/TEXT("docking264-marker.json")))return 2;
    bool Passed=true;List Checks,Routes;
    auto Check=[&](FString N,bool OK){Checks.Add(V(Make({{"name",N},{"passed",OK}})).Data);Passed&=OK;UE_LOG(LogTemp,Display,TEXT("DOCKING264 %s %s"),*N,OK?TEXT("PASS"):TEXT("FAIL"));};
    auto Same=[](const FWayfarerFlightSnapshot& A,const FWayfarerFlightSnapshot& B){return Json(FWayfarerSession::FlightData(A))==Json(FWayfarerSession::FlightData(B));};
    FWayfarerFlight F;int Queries=0,Writes=0;bool Clear=true,PointClear=true,CanSave=true;
    FWayfarerFlightSnapshot Observed;
    auto Setup=[&](float Distance=10.f){
        F=FWayfarerFlight();Queries=Writes=0;Clear=PointClear=CanSave=true;
        F.ConfigureSurfacePorts({WFSurface::AgriculturalProfile(),WFSurface::MiningProfile()},[&](FVector3f,FVector3f){return PointClear;},[&](const auto&,const auto& To){Queries++;Observed=To;return Clear;});
        F.State.Dock.Empty();F.State.SceneContext=TEXT("relay");F.State.Position=FWayfarerFlight::Port(TEXT("relay"))+FVector3f(0,0,-Distance);
        F.Destination=TEXT("relay");F.OriginPort=TEXT("haven");F.CanTravel=true;F.Docking=true;
        F.Persist=[&](const auto&,bool){Writes++;return CanSave;};
    };
    Setup();Clear=false;auto Before=F.State;F.Tick(.02f,true);
    Check(TEXT("blocked final alignment stops atomically without dock or save"),Same(F.State,Before)&&!F.Cruise&&!F.Docking&&F.Speed==0&&Writes==0&&Queries==1&&F.StopReason==TEXT("collision_local"));
    F.Tick(.02f,true);Check(TEXT("blocked alignment cannot silently complete next tick"),Same(F.State,Before)&&F.State.Dock.IsEmpty()&&Writes==0);
    Clear=true;Check(TEXT("obstacle removal resumes with existing one-click navigation"),F.StartJourney(true,false));
    for(int I=0;I<1000&&F.State.Dock.IsEmpty();++I)F.Tick(.02f,true);
    Check(TEXT("resumed alignment reaches exact berth and persists"),F.State.Dock==TEXT("relay")&&F.Distance()==0&&!F.SaveFailed&&Writes>=2);
    Setup();PointClear=false;Before=F.State;F.Tick(.02f,true);
    Check(TEXT("point clearance rejection stops before hull test"),Same(F.State,Before)&&!F.Docking&&Queries==0&&Writes==0);
    Setup();Before=F.State;F.Tick(.02f,false);
    Check(TEXT("unstowed boarding mechanisms hold alignment"),Same(F.State,Before)&&F.Docking&&F.Speed==0&&Queries==0&&Writes==0);
    F.Tick(.02f,true);Check(TEXT("boarding stow resumes alignment without a new command"),F.State.Position!=Before.Position&&F.Docking&&Queries==1);
    Setup(.55f);Clear=false;Before=F.State;F.Tick(.02f,true);
    Check(TEXT("last 7cm snap is inside rejected sweep"),Queries==1&&Observed.Position==FWayfarerFlight::Port(TEXT("relay"))&&Same(F.State,Before)&&Writes==0);
    Setup(0);F.State.Yaw=.3;F.State.Pitch=.2;Clear=false;Before=F.State;F.Tick(.02f,true);
    Check(TEXT("rotation-only final reset included before commit"),Queries==1&&Observed.Yaw==0&&Observed.Pitch==0&&Same(F.State,Before)&&Writes==0&&F.State.Dock.IsEmpty());
    Setup(.1f);CanSave=false;F.Tick(.02f,true);
    Check(TEXT("arrival write failure never reports a dock"),F.SaveFailed&&F.State.Dock.IsEmpty()&&!F.Docking&&!F.Cruise&&F.Speed==0&&Writes==1&&!F.Notice.Contains(TEXT("已停靠")));
    Setup();F.SaveFailed=true;Before=F.State;F.Tick(.02f,true);
    Check(TEXT("failed-save gate leaves pose and checks frozen"),Same(F.State,Before)&&Queries==0&&Writes==0);
    Setup();F.ReadOnly=true;Before=F.State;F.Tick(.02f,true);
    Check(TEXT("read-only gate leaves pose and checks frozen"),Same(F.State,Before)&&Queries==0&&Writes==0);
    Setup();F.State.Position=FWayfarerFlight::Port(TEXT("relay"))+FVector3f(25,0,0);Before=F.State;F.Tick(.02f,true);
    Check(TEXT("legacy berth bounds cannot be bypassed during alignment"),Same(F.State,Before)&&!F.Docking&&Queries==0&&Writes==0);
    Setup();F.Docking=false;F.Cruise=true;F.Leg=TEXT("arrive");F.Destination=TEXT("agri_surface");F.State.SceneContext=F.Destination;
    F.State.Position=FWayfarerFlight::Port(F.Destination)+FVector3f(0,.01f,0);F.State.Yaw=.3;F.State.Pitch=.2;Clear=false;Before=F.State;F.Tick(.02f,true);
    Check(TEXT("surface final landing also checks exact zero attitude"),Queries==1&&Observed.Yaw==0&&Observed.Pitch==0&&Same(F.State,Before)&&Writes==0&&F.StopReason==TEXT("surface_blocked"));
    for(const float Side:{-1.f,1.f}){
        Setup();F.State.Position=FWayfarerFlight::Port(F.Destination)+FVector3f(3.f,-.53f,Side*56.f);F.State.Yaw=.2f;F.State.Pitch=-.03f;
        bool Safe=true,SpeedAccurate=true;float LargestDistance=0;
        for(int I=0;I<1500&&F.State.Dock.IsEmpty();++I){const auto P=F.State.Position;F.Tick(.02f,true);Safe&=F.LocalSafe(F.State.Position);if(F.State.Dock.IsEmpty())SpeedAccurate&=FMath::Abs(F.Speed-FVector3f::Distance(P,F.State.Position)/.02f)<.01f;LargestDistance=FMath::Max(LargestDistance,F.Distance());if(!F.Docking)break;}
        Check(FString::Printf(TEXT("off-axis legacy arrival %.0f aligns outside before entering without bypass"),Side),Safe&&SpeedAccurate&&F.State.Dock==TEXT("relay")&&LargestDistance>56);
    }

    TGuardValue<bool> StandaloneClient(GIsClient,true);
    UWorld* PreviousWorld=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=PreviousWorld;};
    FString Error;if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error))return 3;
    auto W=Instance->GetWorld();AWayfarerWorld* Station=nullptr;AWayfarerMechanisms* Ship=nullptr;
    for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto P=Cast<AWayfarerWorld>(*I))Station=P;if(auto P=Cast<AWayfarerMechanisms>(*I))Ship=P;}
    Check(TEXT("native map is standalone without net driver"),W->GetNetDriver()==nullptr&&W->GetNetMode()==NM_Standalone);
    if(!Station||!Ship||!Station->InitializeBindings()||!Ship->InitializeBindings())return 4;
    Ship->SetDocked(false,true);Ship->SetLanding(true,true);
    if(!Station->ConfigureSurfaceHull()||!Station->ConfigureStellarContexts())return 5;
    USceneComponent* Frame=nullptr;TArray<USceneComponent*> Components;Station->GetComponents(Components);
    for(auto C:Components)if(C->GetName()==TEXT("WorldFrame"))Frame=C;if(!Frame)return 6;
    // Newly loaded collision owned by the station is queried even though ship
    // and existing legacy actors are excluded. No production contact is edited.
    auto Wall=NewObject<UBoxComponent>(Station);Station->AddInstanceComponent(Wall);Wall->SetupAttachment(Frame);Wall->SetMobility(EComponentMobility::Movable);
    Wall->SetBoxExtent(FVector(2,2000,2000));Wall->SetCollisionObjectType(ECC_WorldStatic);Wall->SetCollisionResponseToAllChannels(ECR_Block);Wall->SetCollisionEnabled(ECollisionEnabled::NoCollision);Wall->RegisterComponent();
    int HullChecks=0;
    auto RealSetup=[&](const FString& Id){
        F=FWayfarerFlight();HullChecks=0;Writes=0;
        F.ConfigureSurfacePorts({WFSurface::AgriculturalProfile(),WFSurface::MiningProfile()},[](FVector3f A,FVector3f B){return !A.ContainsNaN()&&!B.ContainsNaN();},[&](const auto& A,const auto& B){HullChecks++;return Station->SurfaceClearance(A,B);});
        F.State.Dock.Empty();F.State.SceneContext=Id;F.State.Position=FWayfarerFlight::Port(Id)+FVector3f(0,0,-300);F.Destination=Id;F.OriginPort=TEXT("haven");F.CanTravel=true;F.Persist=[&](const auto&,bool){Writes++;return true;};
        Station->SetStellarContext(Id,true);Station->SetFlightPose(F.PresentationPosition(),F.PresentationRotation());return F.StartJourney(true,false);
    };
    auto Step=[&](){Station->SetFlightPose(F.PresentationPosition(),F.PresentationRotation());Station->Advance(.02f,TEXT(""),nullptr,false);F.Tick(.02f,true);};
    for(const FString Id:{TEXT("meadow"),TEXT("relay")}){
        Wall->SetCollisionEnabled(ECollisionEnabled::NoCollision);Check(Id+TEXT(" arrival starts"),RealSetup(Id));int DockSteps=0;
        for(int I=0;I<9000&&F.State.Dock.IsEmpty();++I){DockSteps+=F.Docking;Step();if(!F.Cruise&&!F.Docking&&F.State.Dock.IsEmpty())break;}
        Check(Id+TEXT(" complete real-map arrival through exact berth"),F.State.Dock==Id&&!F.SaveFailed&&F.Distance()==0&&DockSteps>0);
        Routes.Add(V(Make({{"port",Id},{"clearArrival",F.State.Dock==Id},{"dockSteps",DockSteps},{"hullQueries",HullChecks}})).Data);
        Check(Id+TEXT(" blocked route starts"),RealSetup(Id));
        Wall->SetRelativeLocation(AWayfarerWorld::Port(Id)+FVector(7000,0,100));Wall->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        bool StoppedInDocking=false;FWayfarerFlightSnapshot Last;
        for(int I=0;I<9000&&F.State.Dock.IsEmpty();++I){Last=F.State;bool Aligning=F.Docking;Step();if(!F.Cruise&&!F.Docking&&F.State.Dock.IsEmpty()){StoppedInDocking=Aligning;break;}}
        Check(Id+TEXT(" thin real blocker stops docking without penetrating"),StoppedInDocking&&Same(F.State,Last)&&F.StopReason==TEXT("collision_local")&&F.Distance()>0);
        Wall->SetCollisionEnabled(ECollisionEnabled::NoCollision);Check(Id+TEXT(" clear native blocker and resume C"),F.StartJourney(true,false));
        for(int I=0;I<9000&&F.State.Dock.IsEmpty();++I){Step();if(!F.Cruise&&!F.Docking&&F.State.Dock.IsEmpty())break;}
        Check(Id+TEXT(" native blocker recovery completes exactly once"),F.State.Dock==Id&&!F.SaveFailed&&F.Distance()==0);
    }
    Wall->DestroyComponent();
    // A durable synthetic session verifies a rejected dock cannot advance the
    // market or survive restart as a false success; player directories untouched.
    const FString Fixture=FPaths::ProjectDir()/TEXT("Automation/Verification/save_docking264_")+FGuid::NewGuid().ToString(EGuidFormats::Digits);
    auto Store=FWayfarerSaveStore::Fixture(Fixture);if(!Store)return 8;
    auto Data=Store->Load();FWayfarerSession Session(Data,[&](const Map& D){return Store->Persist(D);});
    Check(TEXT("synthetic destination selected"),Session.ChooseDestination(TEXT("relay")).Ok);
    Setup(.55f);F.State.SceneContext.Empty();
    // Legacy saves derive approach side from origin/destination, without the
    // modern SceneContext admission. Start on that actual legacy entry side.
    F.State.Position=FWayfarerFlight::Port(F.Destination)+FVector3f(0,0,FWayfarerFlight::Port(F.OriginPort).Z>=FWayfarerFlight::Port(F.Destination).Z?.55f:-.55f);
    Check(TEXT("synthetic free departure persisted"),Session.DepartFree(FWayfarerSession::FlightData(F.State),TEXT("relay")));
    FString DiskBefore;FFileHelper::LoadFileToString(DiskBefore,*Store->Path());const FString StateBefore=Json(Session.Data());
    F.Persist=[&](const auto& S,bool){Writes++;return Session.SaveFlight(FWayfarerSession::FlightData(S));};Clear=false;F.Tick(.02f,true);
    FString DiskAfter;FFileHelper::LoadFileToString(DiskAfter,*Store->Path());auto Reload=FWayfarerSaveStore::Fixture(Fixture);if(!Reload)return 9;auto Loaded=Reload->Load();
    Check(TEXT("blocked docking preserves balance cargo upgrades and on-disk bytes"),Writes==0&&StateBefore==Json(Session.Data())&&DiskBefore==DiskAfter&&Json(Loaded)==StateBefore&&FWayfarerSession::FlightFrom(Loaded).Dock.IsEmpty());
    F.State=FWayfarerSession::FlightFrom(Loaded);Clear=true;Check(TEXT("reopened undocked state can resume"),F.StartJourney(true,false));for(int I=0;I<1000&&F.State.Dock.IsEmpty();++I)F.Tick(.02f,true);
    Check(TEXT("successful retry persists a valid arrival"),F.State.Dock==TEXT("relay")&&FWayfarerSession::Valid(Store->Load())&&FWayfarerSession::FlightFrom(Store->Load()).Dock==TEXT("relay"));
    auto Result=Make({{"task","MAIN264"},{"passed",Passed},{"cpuOnly",true},{"checks",Checks},{"routes",Routes},{"fixture",Fixture},{"gpuVerified",false},{"installed",false},{"moduleFile",FModuleManager::Get().GetModuleFilename(TEXT("WayfarerRuntime"))},{"limits","Real map existing hull query plus station-owned synthetic blockers; old actor exclusions unchanged. New WORLD02 P1 actors/contacts and arbitrary attitudes require separate acceptance. No GPU or actual input."}});
    FFileHelper::SaveStringToFile(Json(Result),*(FPaths::ProjectDir()/TEXT("Automation/Evidence/docking264-native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    return Passed?0:7;
}
