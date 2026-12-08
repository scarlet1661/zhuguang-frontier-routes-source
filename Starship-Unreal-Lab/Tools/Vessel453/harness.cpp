#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerVesselInterior.h"
#include "WayfarerData.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/WorldSettings.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Misc/ScopeExit.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
using namespace WFData;
namespace {
FString Read453(const FString& Path){FString S0;FFileHelper::LoadFileToString(S0,*Path);return S0;}
FVector Vec453(const List& A0){return FVector(A0[0]->AsNumber(),A0[1]->AsNumber(),A0[2]->AsNumber());}
List Position453(const FVector& P){return Array({P.X,P.Y,P.Z});}
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PROCESSING268_FIXED"))!=TEXT("MAIN268")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF453_OUT"));
    bool Passed=true;List Checks,Walks;
    auto Check=[&](const FString& Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",Name},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("VESSEL453 %s %s"),*Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN453"},{"passed",Passed},{"checks",Checks},{"walks",Walks},{"gpuVerified",false},{"installed",false},{"personalSaveAccessed",false}})),*(Out/TEXT("native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
    auto IV=UWorld::InitializationValues().AllowAudioPlayback(false).RequiresHitProxies(false).CreatePhysicsScene(true).CreateNavigation(false).CreateAISystem(false).ShouldSimulatePhysics(true);
    auto World=UWorld::CreateWorld(EWorldType::Game,false,FName(TEXT("Vessel453Physics")),nullptr,true,ERHIFeatureLevel::Num,&IV);
    if(!Check(TEXT("isolated physics world created"),World!=nullptr))return Finish();
    auto& Context=GEngine->CreateNewWorldContext(EWorldType::Game);Context.SetCurrentWorld(World);
    ON_SCOPE_EXIT {World->BeginTearingDown();World->EndPlay(EEndPlayReason::Quit);World->DestroyWorld(false);GEngine->DestroyWorldContext(World);};
    WFVesselInterior::FScene Scene;FString Error;
    if(!Check(TEXT("scene binds native meshes and authored contact geometry"),Scene.Build(*World,Parse(Read453(FPlatformMisc::GetEnvironmentVariable(TEXT("WF453_SCENE")))),Error))){UE_LOG(LogTemp,Error,TEXT("%s"),*Error);return Finish();}
    auto Ground=World->SpawnActor<AActor>();auto Floor=NewObject<UBoxComponent>(Ground,TEXT("TestGround"));Ground->AddInstanceComponent(Floor);Ground->SetRootComponent(Floor);Floor->SetBoxExtent(FVector(4000,4000,10));Floor->SetWorldLocation(FVector(0,0,-270));Floor->SetCollisionProfileName(TEXT("BlockAll"));Floor->RegisterComponent();
    Check(TEXT("unknown mechanism and nonfinite position rejected"),!Scene.SetMechanism(TEXT("unknown"),0)&&!Scene.SetMechanism(TEXT("cargo_lift"),-1));
    Check(TEXT("boarding ramp opens with closed inner door"),Scene.SetMechanism(TEXT("airlock_stair"),1)&&Scene.SetMechanism(TEXT("airlock_inner_door"),0));
    World->InitializeActorsForPlay(FURL());World->BeginPlay();World->GetWorldSettings()->NotifyBeginPlay();
    // A commandlet has no GameMode/engine frame loop to begin actors or advance the tick frame.
    auto Tick=[&](){++GFrameCounter;World->Tick(LEVELTICK_All,1.f/60.f);};for(int I=0;I<3;++I)Tick();
    FHitResult H;const auto Capsule=FCollisionShape::MakeCapsule(32,89);FCollisionQueryParams Q(SCENE_QUERY_STAT(Vessel453Door),false);
    Check(TEXT("closed inner door blocks capsule in actual physics"),World->SweepSingleByChannel(H,FVector(160,345,61),FVector(160,200,61),FQuat::Identity,ECC_Pawn,Capsule,Q));
    Scene.SetMechanism(TEXT("airlock_inner_door"),1);Tick();
    Check(TEXT("opened inner door clears same capsule path"),!World->SweepSingleByChannel(H,FVector(160,345,61),FVector(160,200,61),FQuat::Identity,ECC_Pawn,Capsule,Q));
    auto Routes=Parse(Read453(FPlatformMisc::GetEnvironmentVariable(TEXT("WF453_ROUTES"))));
    for(auto R0:A(Routes,"routes")){
        const auto R=R0->AsObject();const auto Points=A(R,"points");const auto Start=Vec453(Points[0]->AsArray());
        FActorSpawnParameters Spawn;Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto Person=World->SpawnActor<ACharacter>(ACharacter::StaticClass(),Start+FVector(0,0,91),FRotator::ZeroRotator,Spawn);
        Person->GetCapsuleComponent()->SetCapsuleSize(32,89);auto Move=Person->GetCharacterMovement();Move->bRunPhysicsWithNoController=true;
        Move->MaxWalkSpeed=200;Move->MaxAcceleration=2200;Move->BrakingDecelerationWalking=2200;Move->MaxStepHeight=30;Move->SetWalkableFloorAngle(48);Move->GravityScale=1400.f/980;Move->SetMovementMode(MOVE_Falling);
        for(int I=0;I<20;++I)Tick();bool OK=true;int Completed=0,Frames=0;List Samples;
        auto Feet=[&](){return Person->GetActorLocation()-FVector(0,0,89);};
        for(int J=1;J<Points.Num();++J){
            const auto Target=Vec453(Points[J]->AsArray());bool Arrived=false;
            for(int I=0;I<1500;++I){
                const auto P=Feet();if(FVector::Dist2D(P,Target)<8&&FMath::Abs(P.Z-Target.Z)<32){Arrived=true;break;}
                Move->AddInputVector((Target-P).GetSafeNormal2D());Tick();++Frames;
                if(Frames%15==0)Samples.Add(V(Make({{"frame",Frames},{"feet",Position453(Feet())},{"mode",int(Move->MovementMode)}})).Data);
                if(Feet().Z< -500)break;
            }
            if(!Arrived){OK=false;break;}++Completed;
        }
        FString Block;FCollisionQueryParams PQ(SCENE_QUERY_STAT(Vessel453Walk),false,Person);
        if(!OK&&Completed+1<Points.Num()){
            const auto Target=Vec453(Points[Completed+1]->AsArray());const auto Dir=(Target-Feet()).GetSafeNormal2D();
            if(World->SweepSingleByChannel(H,Person->GetActorLocation(),Person->GetActorLocation()+Dir*40,FQuat::Identity,ECC_Pawn,Capsule,PQ))Block=GetNameSafe(H.GetComponent());
        }
        auto Row=Make({{"route",S(R,"id")},{"passed",OK},{"completedSegments",Completed},{"frames",Frames},{"finalFeet",Position453(Feet())},{"blockingComponent",Block},{"trace",Samples}});Walks.Add(V(Row).Data);
        Check(TEXT("CharacterMovement walk: ")+S(R,"id"),OK);Person->Destroy();Tick();
    }
    FTransform Marker;Check(TEXT("pilot marker remains ship-local and follows actor transform"),Scene.Marker(TEXT("pilot_camera"),Marker)&&Marker.GetLocation().Equals(FVector(842,0,220),.001));
    const FTransform Placement(FRotator(0,37,0),FVector(15000,-8000,2000));Scene.Actor()->SetActorTransform(Placement);Tick();
    Check(TEXT("placement applies marker translation and rotation exactly once"),Scene.Marker(TEXT("pilot_camera"),Marker)&&Marker.GetLocation().Equals(Placement.TransformPosition(FVector(842,0,220)),.001));
    Scene.Clear();Tick();Check(TEXT("scene teardown releases owned geometry"),Scene.Actor()==nullptr);
    return Finish();
}
