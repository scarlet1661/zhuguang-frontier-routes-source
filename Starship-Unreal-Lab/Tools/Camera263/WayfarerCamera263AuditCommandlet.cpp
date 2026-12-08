#include "WayfarerCamera263AuditCommandlet.h"
#include "WayfarerWorld.h"
#include "WayfarerMechanisms.h"
#include "WayfarerCharacter.h"
#include "WayfarerGameRuntime.h"
#include "WayfarerOrbit.h"
#include "WayfarerFlightSpace.h"
#include "WayfarerSurfaceNavigation.h"
#include "WayfarerCatalog.h"
#include "WayfarerData.h"
#include "Engine/GameInstance.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Components/BoxComponent.h"
#include "Camera/CameraComponent.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Misc/ScopeExit.h"
#include "Modules/ModuleManager.h"
using namespace WFData;
namespace {
List XYZ(FVector P){return Array({P.X,P.Y,P.Z});}
double Angle(FVector A,FVector B){return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(A.GetSafeNormal().Dot(B.GetSafeNormal()),-1.,1.)));}
}
UWayfarerCamera263AuditCommandlet::UWayfarerCamera263AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerCamera263AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_CAMERA263_FIXED"))!=TEXT("MAIN263")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi"))||!FPaths::FileExists(FPaths::ProjectDir()/TEXT("camera263-marker.json")))return 2;
    TGuardValue<bool> StandaloneClient(GIsClient,true);
    UWorld* PreviousWorld=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=PreviousWorld;};
    FString Error;if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error))return 3;
    auto W=Instance->GetWorld();AWayfarerWorld* Station=nullptr;AWayfarerMechanisms* Ship=nullptr;AWayfarerCharacter* Person=nullptr;AWayfarerGameRuntime* Runtime=nullptr;
    for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto P=Cast<AWayfarerWorld>(*I))Station=P;if(auto P=Cast<AWayfarerMechanisms>(*I))Ship=P;if(auto P=Cast<AWayfarerCharacter>(*I))Person=P;if(auto P=Cast<AWayfarerGameRuntime>(*I))Runtime=P;}
    bool Passed=true;List Checks,Routes;
    auto Check=[&](FString N,bool OK){Checks.Add(V(Make({{"name",N},{"passed",OK}})).Data);Passed&=OK;};
    Check(TEXT("standalone no network"),W->GetNetDriver()==nullptr&&W->GetNetMode()==NM_Standalone);
    if(!Station||!Ship||!Runtime||!Station->InitializeBindings()||!Ship->InitializeBindings())return 4;
    if(!Person)Person=W->SpawnActor<AWayfarerCharacter>();Person->SetActorTickEnabled(false);
    Check(TEXT("production camera admission defaults off"),!Person->FlightCameraCandidate);
    auto PC=W->SpawnActor<APlayerController>();PC->SetActorTickEnabled(false);PC->Possess(Person);
    FWayfarerCargo Cargo;
    const auto Initial=FWayfarerSession::Initial();const auto InitialJson=Json(Initial);
    Runtime->Game=MakeUnique<FWayfarerGameplay>(Initial,Cargo,[](const Map&){return true;});
    Runtime->Game->Paused=false;Runtime->Game->Started=true;Person->Runtime=Runtime;Runtime->Player=Person;
    auto& G=*Runtime->Game;
    Ship->SetDocked(false,true);Ship->SetLanding(false,true);
    const FVector Center(0,0,100);
    // Pure controller adversarial cases, then the actual actor/collision path below.
    WFOrbit::FSample S0;S0.Valid=true;S0.Frozen=false;S0.Docked=false;S0.Space=TEXT("fixture");
    WFOrbit::FCamera Pure;Pure.Reset(FVector(1,0,.3).GetSafeNormal());Pure.Advance(S0,.02);
    for(int I=0;I<300;++I){S0.Position.X+=1;Pure.Advance(S0,.02);}
    Check(TEXT("chase follows forward displacement"),Pure.Direction.X<-.8);
    const FVector Stopped=Pure.Direction;for(int I=0;I<100;++I)Pure.Advance(S0,.02);
    Check(TEXT("stationary heading remains stable"),Angle(Stopped,Pure.Direction)<.1);
    Pure.Drag(FVector(0,1,.1));const FVector Drag=Pure.Direction;
    for(int I=0;I<200;++I){S0.Position.X-=1;Pure.Advance(S0,.02);}
    Check(TEXT("manual orbit never times out"),Pure.Manual&&Pure.Direction.Equals(Drag,1.e-10));
    Pure.Reset(Drag);Pure.Advance(S0,.02);
    double MaxTurn=0;for(int I=0;I<300;++I){auto Before=Pure.Direction;S0.Position.X-=1;Pure.Advance(S0,.02);MaxTurn=FMath::Max(MaxTurn,Angle(Before,Pure.Direction));}
    Check(TEXT("explicit reset restores smooth reverse chase"),!Pure.Manual&&Pure.Direction.X>.8&&MaxTurn<=1.20001);
    const FVector Held=Pure.Direction;S0.Frozen=true;S0.Position+=FVector(1.e8,0,0);Pure.Advance(S0,.1);
    Check(TEXT("pause freezes camera"),Pure.Direction==Held);S0.Frozen=false;Pure.Advance(S0,.02);
    Check(TEXT("resume rebases without teleport-derived heading"),Pure.Direction==Held);
    S0.Space=TEXT("new-loaded-context");S0.Position=FVector(0,1.e12,0);Pure.Advance(S0,.02);
    Check(TEXT("context reset preserves visible direction"),Pure.Direction==Held);
    for(int I=0;I<100;++I){S0.Position+=FVector(0,0,1);Pure.Advance(S0,.02);}
    Check(TEXT("vertical motion finite"),!Pure.Direction.ContainsNaN()&&FMath::IsNearlyEqual(Pure.Direction.Size(),1.,1.e-8));
    const auto BadBefore=Pure.Direction;Pure.Advance(S0,-1);Pure.Advance(S0,1.);Check(TEXT("invalid elapsed time is ignored"),Pure.Direction==BadBefore);
    for(const FString Id:{TEXT("meadow"),TEXT("relay")}){
        Station->SetStellarContext(Id,true);const FVector Port=AWayfarerWorld::Port(Id);
        auto SetupFlight=[&](){G.Flight=FWayfarerFlight();G.Flight.State.Dock.Empty();G.Flight.State.SceneContext=Id;G.Flight.State.Position=FWayfarerFlight::Port(Id)+FVector3f(0,0,-300);G.Flight.OriginPort=TEXT("haven");G.Flight.Destination=Id;G.Flight.CanTravel=true;G.Flight.Persist=[](const FWayfarerFlightSnapshot&,bool){return true;};return G.Flight.StartJourney(true,false);};
        Check(Id+TEXT(" actual flight starts"),SetupFlight());
        Person->SetExternal(true);Person->EnableFlightCameraCandidate(true);
        List Frames;double MaximumTurn=0,MinimumBoom=3100,G2Facing=-2;int Penetrations=0;FVector PriorDirection=FVector::ZeroVector;
        for(int I=0;I<7500&&G.Flight.State.Dock.IsEmpty();++I){
            Station->SetFlightPose(G.NavigationPosition(),G.NavigationRotation());Station->Advance(.02f,TEXT(""),nullptr,false);
            Person->UpdateOrbit(.02f);
            const FVector Eye=Person->Camera->GetComponentLocation();const FVector SpaceDirection=G.NavigationRotation().RotateVector((Eye-Center).GetSafeNormal());
            if(I>0)MaximumTurn=FMath::Max(MaximumTurn,Angle(PriorDirection,SpaceDirection));PriorDirection=SpaceDirection;
            const double Boom=(Eye-Center).Size();MinimumBoom=FMath::Min(MinimumBoom,Boom);
            FCollisionQueryParams Query(SCENE_QUERY_STAT(Camera263Endpoint),false,Person);
            Penetrations+=Person->OrbitStartPenetrating||W->OverlapBlockingTestByChannel(Eye,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(22),Query);
            const FVector PortInShip=G.NavigationRotation().UnrotateVector(Port-G.NavigationPosition());
            const double Facing=Person->Camera->GetForwardVector().Dot((PortInShip-Eye).GetSafeNormal());
            if(G2Facing<-1&&G.Flight.Distance()<=95)G2Facing=Facing;
            if(I%5==0)Frames.Add(V(Make({{"t",I*.02},{"distance",G.Flight.Distance()},{"docking",G.Flight.Docking},{"speed",G.Flight.Speed},{"yaw",G.Flight.State.Yaw},{"eyeCm",XYZ(Eye)},{"cameraSiteUEcm",XYZ(G.NavigationRotation().RotateVector(Eye)+G.NavigationPosition()-Port)},{"boomCm",Boom},{"portFacingDot",Facing}})).Data);
            G.Flight.Tick(.02f,true);
        }
        Check(Id+TEXT(" camera leaves docking outcome unchanged"),G.Flight.State.Dock==Id&&!G.Flight.SaveFailed);
        Check(Id+TEXT(" native camera endpoints do not enter blockers"),Penetrations==0);
        Check(Id+TEXT(" camera heading bounded through reverse docking"),MaximumTurn<=1.201);
        Check(Id+TEXT(" station ahead in near approach"),G2Facing>.5);
        Routes.Add(V(Make({{"id",Id},{"maxTurnDegreesPer20ms",MaximumTurn},{"minBoomCm",MinimumBoom},{"penetrations",Penetrations},{"g2PortFacingDot",G2Facing},{"frames",Frames}})).Data);
    }
    // Exercise the actual drag/view/pause/reset API without desktop input.
    Person->ApplyLookDelta(10,3,true);Check(TEXT("real right-drag latches manual orbit"),Person->OrbitState().Manual);
    auto Manual=Person->OrbitState().Direction;Person->SetExternal(false);Person->SetExternal(true);Person->UpdateOrbit(.02);
    Check(TEXT("V view roundtrip keeps user orbit"),Person->OrbitState().Manual&&Person->OrbitState().Direction.Equals(Manual,1.e-9));
    Person->SetInterfaceBlocked(true);Person->ResetOrbit();Person->ApplyLookDelta(10,5,true);
    Check(TEXT("blocked input does not reset or drag"),Person->OrbitState().Manual&&Person->OrbitState().Direction.Equals(Manual,1.e-9));
    Person->SetInterfaceBlocked(false);Person->ResetOrbit();Check(TEXT("Home releases manual orbit"),!Person->OrbitState().Manual);
    // A local synthetic blocker verifies inward safety and outward recovery on the real actor.
    Station->SetFlightPose(FVector(1.e7,0,0),FQuat::Identity);
    Person->EnableFlightCameraCandidate(true);Person->ApplyLookDelta(1,0,true);Person->UpdateOrbit(.02);
    const auto Ray=Person->OrbitState().Direction;
    auto Wall=W->SpawnActor<AActor>();auto Box=NewObject<UBoxComponent>(Wall);Wall->SetRootComponent(Box);Box->SetBoxExtent(FVector(80));Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);Box->SetCollisionResponseToAllChannels(ECR_Ignore);Box->SetCollisionResponseToChannel(ECC_Camera,ECR_Block);Box->RegisterComponent();Wall->SetActorLocation(Center+Ray*1000);
    Person->UpdateOrbit(.02);const double Short=(Person->Camera->GetComponentLocation()-Center).Size();
    Check(TEXT("obstacle retracts immediately"),Short<1000&&Short>0);
    Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);Person->UpdateOrbit(.02);const double FirstRecovery=(Person->Camera->GetComponentLocation()-Center).Size();
    Check(TEXT("clearance recovery limited to 600cm per second"),FirstRecovery>Short&&FirstRecovery<=Short+12.001);
    G.Paused=true;Person->UpdateOrbit(.1);Check(TEXT("pause also freezes boom recovery"),FMath::Abs((Person->Camera->GetComponentLocation()-Center).Size()-FirstRecovery)<.001);G.Paused=false;
    for(int I=0;I<400;++I)Person->UpdateOrbit(.02);
    Check(TEXT("boom recovers fully"),FMath::Abs((Person->Camera->GetComponentLocation()-Center).Size()-3100)<.001);
    // Keep evidence of an invalid origin; never force a minimum boom through a wall.
    Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);Wall->SetActorLocation(Center);Person->UpdateOrbit(.02);
    Check(TEXT("start penetration surfaced without pushing camera beyond obstacle"),Person->OrbitStartPenetrating&&(Person->Camera->GetComponentLocation()-Center).Size()<.001);
    Wall->Destroy();
    Check(TEXT("camera actions did not modify synthetic session"),Json(G.Session.Data())==InitialJson);
    // Match the existing world-presentation projection over all route pairs,
    // including the departure/deep-space/destination frame boundaries.
    bool StellarBasis=true,AllValid=true;int StellarSamples=0;
    for(const auto& From:WFStellar::Locations())for(const auto& To:WFStellar::Locations())if(From.Id!=To.Id){
        const FVector3d Gate=From.Id==TEXT("agri_surface")?FVector3d(0,180,1300):From.Id==TEXT("mine_surface")?FVector3d(0,180,1500):FVector3d(0,0,-300);
        // Actual surface gate data are owned by navigation, not the camera.
        const auto Profile=From.Id==TEXT("mine_surface")?WFSurface::MiningProfile():WFSurface::AgriculturalProfile();
        const FVector3d Entry=WFCatalog::IsSurface(From.Id)?FVector3d(WFSurface::Gate(Profile,FVector3f::ZeroVector)):Gate;
        const auto P=WFTransit::Plan(From.Id,To.Id,Entry);
        AllValid&=P.Valid;if(!P.Valid)continue;
        for(const double T:{0.,P.EscapeSeconds*.5,P.EscapeSeconds+.001,P.EscapeSeconds+P.Route.Duration()-.001,P.EscapeSeconds+P.Route.Duration()+.001,P.Duration()-.001}){
            WFTransit::FState TS;TS.Elapsed=T;G.Flight.State.Dock.Empty();G.Flight.State.StellarTransfer=WFTransit::Record(P,TS);
            const auto CameraSample=WFOrbit::Read(G);const auto SpaceSample=WFFlightSpace::Read(G);
            AllValid&=CameraSample.Valid&&SpaceSample.Valid;StellarSamples++;
            for(const auto& B:SpaceSample.Bodies)for(const auto& Reference:WFStellar::Bodies())if(B.Id==Reference.Id){
                const auto Expected=CameraSample.ToShip(Reference.Center-CameraSample.Position)*100.;
                StellarBasis&=Expected.Equals(B.CenterFromShipCm,.001);
            }
        }
    }
    Check(TEXT("20 route pairs and 120 real stellar boundary samples valid"),AllValid&&StellarSamples==120);
    Check(TEXT("camera basis agrees with actual world projection in every stellar segment"),StellarBasis);
    G.Flight.State.StellarTransfer=nullptr;
    G.Paused=true;Check(TEXT("sample pauses in menu"),WFOrbit::Read(G).Frozen);G.Paused=false;
    G.ReportOpen=true;Check(TEXT("sample pauses during bug report"),WFOrbit::Read(G).Frozen);G.ReportOpen=false;
    G.Panel=TEXT("pump");Check(TEXT("sample pauses in terminal"),WFOrbit::Read(G).Frozen);G.Panel.Empty();
    G.Flight.SaveFailed=true;Check(TEXT("sample freezes failed navigation checkpoint"),WFOrbit::Read(G).Frozen);G.Flight.SaveFailed=false;
    G.ExitSaveFailed=true;Check(TEXT("sample freezes failed exit save"),WFOrbit::Read(G).Frozen);G.ExitSaveFailed=false;
    G.Session.ReadOnly=true;Check(TEXT("sample freezes protected save"),WFOrbit::Read(G).Frozen);G.Session.ReadOnly=false;
    List FrameRates;FVector ReferenceEnd=FVector::ZeroVector;bool RateStable=true;
    for(const int Hz:{30,60,120,144}){
        WFOrbit::FCamera C;C.Reset(FVector(1,0,.3).GetSafeNormal());WFOrbit::FSample S;
        S.Valid=true;S.Frozen=false;S.Docked=false;S.Space=TEXT("rate");C.Advance(S,1./Hz);
        for(int I=1;I<=Hz*6;++I){const double T=double(I)/Hz;S.Position=FVector(FMath::Sin(T*.3)*100,100*(1-FMath::Cos(T*.3)),T*2);C.Advance(S,1./Hz);}
        if(Hz==30)ReferenceEnd=C.Direction;const double Difference=Angle(ReferenceEnd,C.Direction);RateStable&=Difference<1.5;
        FrameRates.Add(V(Make({{"hz",Hz},{"endDirection",XYZ(C.Direction)},{"differenceTo30HzDegrees",Difference}})).Data);
    }
    Check(TEXT("30 60 120 144 Hz curved-motion camera converges within 1.5 degrees"),RateStable);
    Runtime->Game.Reset();Person->Runtime=nullptr;
    auto Result=Make({{"task","MAIN263"},{"passed",Passed},{"cpuOnly",true},{"checks",Checks},{"routes",Routes},{"stellarSamples",StellarSamples},{"frameRates",FrameRates},{"gpuVerified",false},{"installed",false},{"moduleFile",FModuleManager::Get().GetModuleFilename(TEXT("WayfarerRuntime"))},{"limits","Native camera/physics and navigation in the real map, no viewport rendering or actual keyboard input. Shipping image/hand feel and new P1 station collision remain pending."}});
    FFileHelper::SaveStringToFile(Json(Result),*(FPaths::ProjectDir()/TEXT("Automation/Evidence/camera263-native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    return Passed?0:5;
}
