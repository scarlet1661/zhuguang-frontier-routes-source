#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerVesselInterior.h"
#include "WayfarerEngineerPawn.h"
#include "WayfarerRobotVisual.h"
#include "WayfarerGameRuntime.h"
#include "WayfarerCharacter.h"
#include "WayfarerPackageAudit.h"
#include "Components/BoxComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "GameFramework/WorldSettings.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Misc/ScopeExit.h"
#include "Misc/FileHelper.h"
using namespace WFData;
namespace {Map Read456(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return Parse(T);}List Pt(const FVector& P){return Array({P.X,P.Y,P.Z});}}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PROCESSING268_FIXED"))!=TEXT("MAIN268")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const auto Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF456_OUT"));bool Passed=true;List Checks,Trace,Routes;int Frames=0,Writes=0;double MaxGap=0,Travel=0;FString Error;
    bool MotionOK=true,NoFoldedTravel=true,SupportOK=true,NoAttendance=true;
    auto Check=[&](const FString& N,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",N},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("ROBOT456 %s %s"),*N,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN456"},{"passed",Passed},{"checks",Checks},{"trace",Trace},{"routes",Routes},{"frames",Frames},{"maxWheelGapCm",MaxGap},{"travelCm",Travel},{"writes",Writes},{"error",Error},{"gpuVerified",false},{"mode","Actual installed robot, C03 mesh and native swept mover. Transient navigation only, no claimed repair attendance or contact animation."}})),*(Out/TEXT("native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
    auto IV=UWorld::InitializationValues().AllowAudioPlayback(false).RequiresHitProxies(false).CreatePhysicsScene(true).CreateNavigation(false).CreateAISystem(false).ShouldSimulatePhysics(true);
    auto W=UWorld::CreateWorld(EWorldType::Game,false,FName(TEXT("Vessel456Robot")),nullptr,true,ERHIFeatureLevel::Num,&IV);if(!W)return 2;
    auto& Context=GEngine->CreateNewWorldContext(EWorldType::Game);Context.SetCurrentWorld(W);
    ON_SCOPE_EXIT {W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);W->DestroyWorld(false);GEngine->DestroyWorldContext(W);};
    WFVesselInterior::FScene Scene;
    if(!Check(TEXT("accepted C03 repaired scene binds"),Scene.Build(*W,Read456(FPlatformMisc::GetEnvironmentVariable(TEXT("WF456_SCENE"))),Error)))return Finish();
    auto R=W->SpawnActor<AWayfarerGameRuntime>();R->SetActorTickEnabled(false);
    FWayfarerCargo Cargo;R->Game=MakeUnique<FWayfarerGameplay>(WFPackageAudit::SyntheticSeed(),Cargo,[&](const Map&){++Writes;return false;},[](int Lo,int){return Lo;});R->Game->Paused=false;
    R->Player=W->SpawnActor<AWayfarerCharacter>();R->Player->External=true;R->Player->SetActorTickEnabled(false);R->Player->SetActorLocation(FVector(3000,0,100));
    auto C=W->SpawnActor<AWayfarerEngineerPawn>();
    FTransform H;Scene.Marker(TEXT("robot_home"),H);const FVector Home=H.GetLocation();
    Check(TEXT("C03 ship-local main-deck configuration accepted"),C->ConfigureCabin(Home,FBox(FVector(-1450,-430,-40),FVector(420,290,25)),FBox(FVector(-1500,-470,-35),FVector(450,320,-20))));
    if(!Check(TEXT("actual 21-bone robot spawns on real C03 deck"),C->Initialize(R)&&C->HasEngineerRobot())){Error=C->RobotBlockReason;return Finish();}
    W->InitializeActorsForPlay(FURL());W->BeginPlay();W->GetWorldSettings()->NotifyBeginPlay();
    // BeginPlay registers default ticks; this isolated world has no campaign ship.
    R->SetActorTickEnabled(false);R->Player->SetActorTickEnabled(false);R->Player->GetCharacterMovement()->SetComponentTickEnabled(false);
    WFRobotGround::FSurface Ground;Check(TEXT("independent wheel support reads actual C03 mesh triangles"),Ground.Build(*W,&Error,FBox(FVector(-1500,-470,-35),FVector(450,320,-20))));
    auto Step=[&](const FVector& Goal,int Count){for(int I=0;I<Count;++I){
        const auto Before=C->Feet();const auto Yaw=C->GetActorRotation().Yaw;
        C->AdvanceTransit(.1f,Goal);++GFrameCounter;W->Tick(LEVELTICK_All,.1f);++Frames;
        const auto& P=C->RobotPose();const double D=FVector::Dist2D(Before,C->Feet());Travel+=D;
        MotionOK&=!P.InvalidMotion&&D<=47.89*.1+.02;
        NoFoldedTravel&=P.Fold<1e-6||(D<.001&&FMath::Abs(FMath::FindDeltaAngleDegrees(Yaw,C->GetActorRotation().Yaw))<.001);
        NoAttendance&=!C->Attendance.AtStation;
        if(Frames%5==0){WFRobotGround::FSolution S;const bool Good=Ground.Solve(C->Feet(),C->GetActorRotation().Yaw,S,P.SteerDegrees);SupportOK&=Good;MaxGap=FMath::Max(MaxGap,S.GapCm);}
        if(Frames%10==0)Trace.Add(V(Make({{"frame",Frames},{"feet",Pt(C->Feet())},{"yaw",C->GetActorRotation().Yaw},{"fold",P.Fold},{"wheel0",P.WheelRadians[0]},{"blocked",C->Blocked},{"yielding",C->Yielding},{"goal",Pt(Goal)}})).Data);
    }};
    Error.Empty();
    const bool ReturnOnly=FPlatformMisc::GetEnvironmentVariable(TEXT("WF456_RETURN_ONLY"))==TEXT("1");
    const auto Berth=C->StandbyFeet();Step(Berth,35);
    if(!Check(TEXT("park and full fold at safe measured C03 berth"),C->RobotPose().Fold>.999&&FVector::Dist2D(C->Feet(),Berth)<5)){Error=C->RobotBlockReason;return Finish();}
    if(!ReturnOnly){
    auto Obstacle=W->SpawnActor<AActor>();auto Box=NewObject<UBoxComponent>(Obstacle);Obstacle->AddInstanceComponent(Box);Obstacle->SetRootComponent(Box);Box->SetBoxExtent(FVector(8,8,2));Box->SetCollisionProfileName(TEXT("BlockAll"));Box->RegisterComponent();Box->SetWorldLocation(C->Feet()+FVector(0,0,145));
    FTransform First;Scene.Marker(TEXT("repair_cooling_a"),First);const auto Start=C->Feet();
    Step(First.GetLocation(),10);
    Check(TEXT("new overhead obstruction prevents deployment and translation"),C->Feet()==Start&&C->RobotPose().Fold>.999);
    Obstacle->Destroy();
    for(int I=0;I<25&&C->RobotPose().Fold>.999;++I)Step(First.GetLocation(),1);
    Step(First.GetLocation(),7);
    const auto Partial=C->RobotPose();const auto PartialFeet=C->Feet();
    Check(TEXT("clearance permits partial unfold before moving"),Partial.Fold>0&&Partial.Fold<1&&C->Feet()==Start);
    R->Game->Paused=true;Step(First.GetLocation(),10);
    Check(TEXT("pause freezes fold and wheel pose"),C->RobotPose().Fold==Partial.Fold&&C->Feet()==PartialFeet&&C->RobotPose().WheelRadians[0]==Partial.WheelRadians[0]);R->Game->Paused=false;
    }
    auto Go=[&](const FString& Id,const FVector& Destination){const int Begin=Frames;for(int I=0;I<1400;++I){Step(Destination,1);if(C->AtGoal()&&!C->Blocked&&!C->Yielding&&FVector::Dist2D(C->Feet(),Destination)<5)break;}
        const bool OK=C->AtGoal()&&!C->Blocked&&FVector::Dist2D(C->Feet(),Destination)<5;
        Routes.Add(V(Make({{"id",Id},{"passed",OK},{"startFrame",Begin},{"endFrame",Frames},{"end",Pt(C->Feet())},{"target",Pt(Destination)},{"reason",C->RobotBlockReason}})).Data);Check(Id,OK);return OK;};
    for(const TCHAR* Id:{TEXT("repair_cooling_a"),TEXT("repair_cooling_b"),TEXT("repair_drive_right"),TEXT("repair_drive_left")}){
        if(ReturnOnly&&FString(Id)!=TEXT("repair_drive_left"))continue;
        FTransform T;if(!Scene.Marker(Id,T)||!Go(Id,T.GetLocation())){Error=C->RobotBlockReason;return Finish();}
    }
    // Existing player yield runs on the new ship, then replans the same target.
    R->Player->External=false;R->Player->Seated=false;R->Player->SetActorLocation(C->GetActorLocation()+FVector(50,0,0));Step(Berth,8);
    Check(TEXT("nearby player interrupts transit without granting attendance"),C->Yielding&&!C->Attendance.AtStation);
    R->Player->External=true;R->Player->SetActorLocation(FVector(3000,0,100));
    if(!Go(TEXT("return after player yield"),Berth)){Error=C->RobotBlockReason;return Finish();}Step(Berth,45);
    Check(TEXT("return stows again at same berth"),C->RobotPose().Fold>.999&&!C->Yielding);
    FVector Invalid;Check(TEXT("outside navigation bounds rejected"),!C->Supported(FVector(800,-290,-30),Invalid));
    Check(TEXT("wheel support and bounded motion preserved"),SupportOK&&MotionOK&&NoFoldedTravel&&Travel>2000);
    Check(TEXT("navigation does not report repairs or write any save"),NoAttendance&&Writes==0);
    C->Destroy();Scene.Clear();return Finish();
}
