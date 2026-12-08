#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerVesselInterior.h"
#include "WayfarerCharacter.h"
#include "WayfarerGameRuntime.h"
#include "WayfarerCabinPresentation.h"
#include "WayfarerCargoPresentation.h"
#include "WayfarerPackageAudit.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/WorldSettings.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Misc/ScopeExit.h"
#include "Misc/FileHelper.h"
using namespace WFData;
namespace {
Map Read461(const FString& P){FString S;FFileHelper::LoadFileToString(S,*P);return Parse(S);}
FVector Vec(const List& L){return FVector(L[0]->AsNumber(),L[1]->AsNumber(),L[2]->AsNumber());}
List Pt(FVector P){return Array({P.X,P.Y,P.Z});}
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params){
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PROCESSING268_FIXED"))!=TEXT("MAIN268")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
 const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF461_OUT"));bool Passed=true;List Checks,Trace,States;int Writes=0;FString Error;
 auto Check=[&](const FString& Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",Name},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("PLAYER461 %s %s"),*Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
 auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN461"},{"passed",Passed},{"checks",Checks},{"trace",Trace},{"states",States},{"writes",Writes},{"error",Error},{"gpuVerified",false},{"scope","Actual CharacterMovement and Runtime Interact in assembled C03, native NullRHI; no OS input, full-client startup or widget pixels."}})),*(Out/TEXT("native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
 const auto IV=UWorld::InitializationValues().AllowAudioPlayback(false).RequiresHitProxies(false).CreatePhysicsScene(true).CreateNavigation(false).CreateAISystem(false).ShouldSimulatePhysics(true);
 auto W=UWorld::CreateWorld(EWorldType::Game,false,FName(TEXT("Vessel461Player")),nullptr,true,ERHIFeatureLevel::Num,&IV);if(!W)return 2;
 auto& Context=GEngine->CreateNewWorldContext(EWorldType::Game);Context.SetCurrentWorld(W);
 ON_SCOPE_EXIT{W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);W->DestroyWorld(false);GEngine->DestroyWorldContext(W);};
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF461_LEGACY_ONLY"))==TEXT("1")){
    // A K01 seat probe must not be placed inside the relocated C03 collision hull.
    W->InitializeActorsForPlay(FURL());W->BeginPlay();W->GetWorldSettings()->NotifyBeginPlay();
    FActorSpawnParameters Spawn;Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto P=W->SpawnActor<AWayfarerCharacter>(AWayfarerCharacter::StaticClass(),FVector(590,0,92),FRotator::ZeroRotator,Spawn);
    auto PC=W->SpawnActor<APlayerController>();PC->SetActorTickEnabled(false);PC->Possess(P);P->SetActorTickEnabled(false);P->SetExternal(false);
    P->ToggleSeat();Check(TEXT("K01 authored seat eye remains 725 0 187"),P->Seated&&P->Camera->GetComponentLocation().Equals(FVector(725,0,187),.01));
    P->ToggleSeat();States.Add(V(Make({{"id","K01-return"},{"actor",Pt(P->GetActorLocation())},{"seated",P->Seated}})).Data);
    Check(TEXT("K01 returns to previous foot location"),!P->Seated&&P->GetActorLocation().Equals(FVector(590,0,92),.01));
    PC->UnPossess();P->Destroy();return Finish();
 }
 WFVesselInterior::FScene Scene;if(!Check(TEXT("accepted C03 scene builds"),Scene.Build(*W,Read461(FPlatformMisc::GetEnvironmentVariable(TEXT("WF461_SCENE"))),Error)))return Finish();
 const FVector Offset(0,0,98.5);Scene.Actor()->SetActorLocation(Offset);
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF461_ORBIT_ONLY"))==TEXT("1")){
    W->InitializeActorsForPlay(FURL());W->BeginPlay();W->GetWorldSettings()->NotifyBeginPlay();
    FActorSpawnParameters Spawn;Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto P=W->SpawnActor<AWayfarerCharacter>(AWayfarerCharacter::StaticClass(),FVector(830,-72,191)+Offset,FRotator::ZeroRotator,Spawn);
    auto PC=W->SpawnActor<APlayerController>();PC->SetActorTickEnabled(false);PC->Possess(P);P->SetActorTickEnabled(false);P->ConfigureVesselSeat(Scene.Actor()->GetRootComponent());
    P->SetExternal(false);P->ToggleSeat();const FVector Eye=P->Camera->GetComponentLocation(),Center=FVector(0,0,100)+Offset;
    for(bool Candidate:{false,true}){
        P->EnableFlightCameraCandidate(Candidate);P->SetExternal(true);
        const auto Full=P->Camera->GetComponentLocation();const double Distance=FVector::Distance(Full,Center);
        Check(FString::Printf(TEXT("C03 orbit ignores its own hull (smooth=%d)"),int(Candidate)),FMath::Abs(Distance-3100)<.01);
        States.Add(V(Make({{"id",Candidate?"smooth-exterior":"exterior"},{"camera",Pt(Full)},{"distance",Distance}})).Data);
        auto O=W->SpawnActor<AActor>();auto B=NewObject<UBoxComponent>(O);O->AddInstanceComponent(B);O->SetRootComponent(B);B->SetBoxExtent(FVector(100,100,100));B->SetWorldLocation((Center+Full)*.5);B->SetCollisionProfileName(TEXT("BlockAll"));B->RegisterComponent();P->UpdateOrbit();
        Check(FString::Printf(TEXT("external station obstacle still shortens orbit (smooth=%d)"),int(Candidate)),FVector::Distance(P->Camera->GetComponentLocation(),Center)<1700);
        O->Destroy();P->SetExternal(false);Check(FString::Printf(TEXT("return retains seated eye (smooth=%d)"),int(Candidate)),P->Seated&&P->Camera->GetComponentLocation().Equals(Eye,.01));
    }
    PC->UnPossess();P->Destroy();Scene.Clear();return Finish();
 }
 auto Ground=W->SpawnActor<AActor>();auto Floor=NewObject<UBoxComponent>(Ground,TEXT("IsolatedGround"));Ground->AddInstanceComponent(Floor);Ground->SetRootComponent(Floor);Floor->SetBoxExtent(FVector(4000,4000,10));Floor->SetWorldLocation(FVector(0,0,-270)+Offset);Floor->SetCollisionProfileName(TEXT("BlockAll"));Floor->RegisterComponent();
 Scene.SetMechanism(TEXT("airlock_stair"),1);Scene.SetMechanism(TEXT("airlock_inner_door"),1);
 auto R=W->SpawnActor<AWayfarerGameRuntime>();auto Cargo=W->SpawnActor<AWayfarerCargoPresentation>();R->Cargo=Cargo;
 const auto Seed=Read461(FPlatformMisc::GetEnvironmentVariable(TEXT("WF461_SEED")));
 R->Game=MakeUnique<FWayfarerGameplay>(Seed,Cargo->Model,[&](const Map&){++Writes;return false;});R->Game->Started=true;R->Game->Paused=false;
 if(!Check(TEXT("uses accepted C03 independent session"),R->Game->Session.IsValid()))return Finish();
 const FString Initial=Json(R->Game->Session.Data());
 R->Cabin=W->SpawnActor<AWayfarerCabinPresentation>();R->Cabin->AttachToComponent(Scene.Actor()->GetRootComponent(),FAttachmentTransformRules::KeepRelativeTransform);
 if(!Check(TEXT("actual cockpit instruments bind"),R->Cabin->InitializeVesselInstruments(Read461(FPlatformMisc::GetEnvironmentVariable(TEXT("WF461_MOUNTS"))))))return Finish();
 W->InitializeActorsForPlay(FURL());W->BeginPlay();W->GetWorldSettings()->NotifyBeginPlay();R->SetActorTickEnabled(false);
 FActorSpawnParameters Spawn;Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
 auto P=W->SpawnActor<AWayfarerCharacter>(AWayfarerCharacter::StaticClass(),FVector(160,800,-169)+Offset,FRotator::ZeroRotator,Spawn);
 APlayerController* PC=nullptr;P->SetActorTickEnabled(false);
 R->BindVesselPlayerRoot(Scene.Actor()->GetRootComponent());R->AttachPlayer(P);P->SetExternal(false);
 auto Move=P->GetCharacterMovement();Move->bRunPhysicsWithNoController=true;Move->MaxWalkSpeed=200;Move->SetMovementMode(MOVE_Falling);
 int Frames=0;auto Tick=[&](){++GFrameCounter;W->Tick(LEVELTICK_All,1.f/60.f);++Frames;if(Frames%15==0)Trace.Add(V(Make({{"frame",Frames},{"feet",Pt(P->GetActorLocation()-FVector(0,0,89)-Offset)}})).Data);};
 for(int I=0;I<20;++I)Tick();
 auto Capture=[&](const FString& Id){States.Add(V(Make({{"id",Id},{"actor",Pt(P->GetActorLocation())},{"camera",Pt(P->Camera->GetComponentLocation())},{"seated",P->Seated},{"external",P->External},{"target",R->InteractionTarget()}})).Data);};
 auto Aim=[&](FVector Target){if(!PC){PC=W->SpawnActor<APlayerController>();PC->SetActorTickEnabled(false);PC->Possess(P);}const auto Rot=(Target-P->Camera->GetComponentLocation()).Rotation();PC->SetControlRotation(Rot);P->Camera->SetWorldRotation(Rot);};
 auto Walk=[&](const FVector& Local){const auto Target=Local+Offset;for(int I=0;I<1500;++I){auto Feet=P->GetActorLocation()-FVector(0,0,89);if(FVector::Dist2D(Feet,Target)<8&&FMath::Abs(Feet.Z-Target.Z)<32){Move->StopMovementImmediately();return true;}Move->AddInputVector((Target-Feet).GetSafeNormal2D());Tick();if(Feet.Z<-400)return false;}return false;};
 bool Route=true;for(const auto Point:{FVector(160,740,-250),FVector(160,600,-140),FVector(160,445,-25),FVector(160,345,-30),FVector(160,200,-30),FVector(350,0,-30),FVector(440,0,-30),FVector(665,0,100),FVector(740,-72,100),FVector(830,-72,100)})if(!Walk(Point)){Route=false;break;}
 Capture(TEXT("approach"));if(!Check(TEXT("actual player walks from ground through ramp and seven steps to seat"),Route))return Finish();
 const auto Standing=P->GetActorLocation();const auto SeatPoint=P->VesselSeatAim();
 Aim(P->Camera->GetComponentLocation()+FVector(-1000,0,0));Check(TEXT("looking away does not offer seat"),R->InteractionTarget()!=TEXT("seat"));
 FVector Ghost,Normal;Check(TEXT("C03 does not expose K01 wall terminals at old coordinates"),!R->InteractionPoint(TEXT("contracts"),Ghost,Normal)&&!R->InteractionPoint(TEXT("power"),Ghost,Normal));
 Aim(SeatPoint);Capture(TEXT("aim"));if(!Check(TEXT("reachable visible C03 seat is actual E target"),R->InteractionTarget()==TEXT("seat")))return Finish();
 R->Interact();Capture(TEXT("seated"));if(!Check(TEXT("E seats at authored eye 842 0 220 plus berth offset"),P->Seated&&P->Camera->GetComponentLocation().Equals(FVector(842,0,220)+Offset,.01)))return Finish();
 Check(TEXT("sitting disables movement and capsule collision"),Move->MovementMode==MOVE_None&&P->GetCapsuleComponent()->GetCollisionEnabled()==ECollisionEnabled::NoCollision);
 R->Execute(TEXT("external"));Capture(TEXT("exterior"));Check(TEXT("V preserves seated state in external view"),P->External&&P->Seated);
 R->Execute(TEXT("external"));Check(TEXT("V restores cockpit eye"),!P->External&&P->Seated&&P->Camera->GetComponentLocation().Equals(FVector(842,0,220)+Offset,.01));
 R->Game->Paused=true;R->RefreshInput();R->Interact();Check(TEXT("paused interaction cannot leave seat"),P->Seated);R->Game->Paused=false;R->RefreshInput();
 auto Ob=W->SpawnActor<AActor>();auto Box=NewObject<UBoxComponent>(Ob,TEXT("SeatExitObstruction"));Ob->AddInstanceComponent(Box);Ob->SetRootComponent(Box);Box->SetBoxExtent(FVector(20,20,70));Box->SetWorldLocation(Standing);Box->SetCollisionProfileName(TEXT("BlockAll"));Box->RegisterComponent();
 R->Interact();Capture(TEXT("blocked_exit"));Check(TEXT("occupied return point keeps seated and explains obstruction"),P->Seated&&R->Game->Message==TEXT("座椅旁的通道被挡住了。"));
 Ob->Destroy();R->Interact();Capture(TEXT("standing"));Check(TEXT("clear exit restores prior standing position and movement"),!P->Seated&&P->GetActorLocation().Equals(Standing,.01)&&Move->MovementMode==MOVE_Walking&&P->GetCapsuleComponent()->GetCollisionEnabled()==ECollisionEnabled::QueryAndPhysics);
 // Closed-door and route collision were already covered in MAIN453. Only the
 // new seat frame is exercised at a changed ship yaw and origin here.
 const auto Old=Scene.Actor()->GetActorTransform();const auto Local=Old.InverseTransformPosition(Standing);const FTransform Relocated(FRotator(0,37,0),FVector(800,-500,98.5));Scene.Actor()->SetActorTransform(Relocated);P->SetActorLocation(Relocated.TransformPosition(Local));
 Aim(P->VesselSeatAim());R->Interact();Check(TEXT("seat uses relocated ship coordinates once"),P->Seated&&P->Camera->GetComponentLocation().Equals(Relocated.TransformPosition(FVector(842,0,220)),.01));
 R->Interact();Check(TEXT("return point stays ship local"),!P->Seated&&P->GetActorLocation().Equals(Relocated.TransformPosition(Local),.01));
 Check(TEXT("boarding and view changes do not write or alter campaign"),Writes==0&&Initial==Json(R->Game->Session.Data()));
 // Small K01 compatibility probe; do not rerun its already accepted whole route.
 P->ConfigureVesselSeat(nullptr);P->SetActorLocation(FVector(590,0,92));PC->SetControlRotation(FRotator::ZeroRotator);P->ToggleSeat();
 Check(TEXT("K01 authored seat eye remains 725 0 187"),P->Seated&&P->Camera->GetComponentLocation().Equals(FVector(725,0,187),.01));P->ToggleSeat();Check(TEXT("K01 returns to previous foot location"),!P->Seated&&P->GetActorLocation().Equals(FVector(590,0,92),.01));
 PC->UnPossess();P->Destroy();R->Game.Reset();R->Destroy();Scene.Clear();return Finish();
}
