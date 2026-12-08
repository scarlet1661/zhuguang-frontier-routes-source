#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerVesselInterior.h"
#include "WayfarerData.h"
#include "GameFramework/WorldSettings.h"
#include "Components/StaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Engine/OverlapResult.h"
#include "Misc/ScopeExit.h"
#include "Misc/FileHelper.h"
using namespace WFData;
namespace {Map Read454(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return Parse(T);}FVector Vec454(const List& L){return FVector(L[0]->AsNumber(),L[1]->AsNumber(),L[2]->AsNumber());}List Pt(const FVector& P){return Array({P.X,P.Y,P.Z});}}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PROCESSING268_FIXED"))!=TEXT("MAIN268")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const auto Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF454_OUT"));bool Passed=true;List Checks,Routes;
    auto Check=[&](const FString& N,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",N},{"passed",OK}})).Data);return OK;};
    auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN454-rover"},{"passed",Passed},{"checks",Checks},{"routes",Routes},{"mode","Actual installed rover contact meshes, kinematic four-wheel surface-follow prototype; not vehicle dynamics or production cargo queue."}})),*(Out/TEXT("native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
    auto IV=UWorld::InitializationValues().AllowAudioPlayback(false).RequiresHitProxies(false).CreatePhysicsScene(true).CreateNavigation(false).CreateAISystem(false).ShouldSimulatePhysics(true);
    auto W=UWorld::CreateWorld(EWorldType::Game,false,FName(TEXT("Vessel454Rover")),nullptr,true,ERHIFeatureLevel::Num,&IV);if(!W)return 2;
    auto& Context=GEngine->CreateNewWorldContext(EWorldType::Game);Context.SetCurrentWorld(W);
    ON_SCOPE_EXIT {W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);W->DestroyWorld(false);GEngine->DestroyWorldContext(W);};
    WFVesselInterior::FScene Scene;FString Error;
    if(!Check(TEXT("inspection scene binds"),Scene.Build(*W,Read454(FPlatformMisc::GetEnvironmentVariable(TEXT("WF454_SCENE"))),Error)))return Finish();
    auto Ground=W->SpawnActor<AActor>();auto Floor=NewObject<UBoxComponent>(Ground);Ground->AddInstanceComponent(Floor);Ground->SetRootComponent(Floor);Floor->SetBoxExtent(FVector(4000,4000,10));Floor->SetWorldLocation(FVector(0,0,-270));Floor->SetCollisionProfileName(TEXT("BlockAll"));Floor->RegisterComponent();
    auto Rover=W->SpawnActor<AActor>();auto Root=NewObject<USceneComponent>(Rover);Rover->AddInstanceComponent(Root);Rover->SetRootComponent(Root);Root->RegisterComponent();
    TArray<UStaticMeshComponent*> Contacts;const auto Bind=Read454(FPlatformMisc::GetEnvironmentVariable(TEXT("WF454_BINDINGS")));
    for(auto R0:A(Bind,"models")){auto R=R0->AsObject();if(!S(R,"sourcePath").StartsWith(TEXT("CargoRover/"))||S(R,"kind")!=TEXT("collision"))continue;
        auto Mesh=LoadObject<UStaticMesh>(nullptr,*S(R,"asset"));if(!Check(TEXT("existing rover mesh: ")+S(R,"id"),Mesh!=nullptr))return Finish();
        auto C=NewObject<UStaticMeshComponent>(Rover,*S(R,"id"));Rover->AddInstanceComponent(C);C->SetupAttachment(Root);C->SetStaticMesh(Mesh);C->SetRelativeLocation(Vec454(A(R,"origin")));C->SetCollisionProfileName(TEXT("BlockAll"));C->RegisterComponent();Contacts.Add(C);
    }
    Check(TEXT("existing rover physical pieces loaded"),Contacts.Num()>0);
    W->InitializeActorsForPlay(FURL());W->BeginPlay();W->GetWorldSettings()->NotifyBeginPlay();
    auto Tick=[&](){++GFrameCounter;W->Tick(LEVELTICK_All,1.f/60.f);};Tick();Scene.SetMechanism(TEXT("cargo_door_aft"),1);
    FCollisionQueryParams Query(SCENE_QUERY_STAT(Vessel454Wheel),false,Rover);const auto Sphere=FCollisionShape::MakeSphere(8.5);
    for(int Route=0;Route<3;++Route){
        const bool GroundPath=Route==2;
        if(GroundPath){Scene.SetMechanism(TEXT("lift_ramp_fore"),0);Scene.SetMechanism(TEXT("lift_ramp_aft"),0);Scene.SetMechanism(TEXT("cargo_lift"),1);Scene.SetMechanism(TEXT("lift_ramp_ground"),1);}
        else {Scene.SetMechanism(TEXT("lift_ramp_fore"),1);Scene.SetMechanism(TEXT("lift_ramp_aft"),1);}
        Tick();List Samples,Hits;TSet<FString> Seen;double MaxWheelGap=0,MaxTilt=0;bool Surface=true;
        for(int Direction=0;Direction<2;++Direction)for(int Step=0;Step<=240;++Step){
            const double U=Direction?1.-Step/240.:Step/240.;
            FVector At=GroundPath?FVector(-760,FMath::Lerp(-900.,-600.,U),-260):FVector(FMath::Lerp(Route==0?-520.:-1000.,-760.,U),-340,-30);
            FQuat Q=FQuat::Identity;double Heights[4]={};FVector Local[4]={FVector(-45,-66,8.5),FVector(45,-66,8.5),FVector(-45,66,8.5),FVector(45,66,8.5)};
            for(int Iter=0;Iter<4;++Iter){
                for(int J=0;J<4;++J){const auto Off=Q.RotateVector(Local[J]);FHitResult H;const auto P=At+Off;
                    if(!W->SweepSingleByChannel(H,FVector(P.X,P.Y,At.Z+80),FVector(P.X,P.Y,At.Z-90),FQuat::Identity,ECC_Pawn,Sphere,Query)){Surface=false;break;}Heights[J]=H.Location.Z;
                }
                const double SX=((Heights[1]+Heights[3])-(Heights[0]+Heights[2]))/(4*45.);
                const double SY=((Heights[2]+Heights[3])-(Heights[0]+Heights[1]))/(4*66.);
                Q=FQuat::FindBetweenNormals(FVector::UpVector,FVector(-SX,-SY,1).GetSafeNormal());
                At.Z=-1e9;for(int J=0;J<4;++J)At.Z=FMath::Max(At.Z,Heights[J]-Q.RotateVector(Local[J]).Z);
            }
            double Gap=0;for(int J=0;J<4;++J)Gap=FMath::Max(Gap,At.Z+Q.RotateVector(Local[J]).Z-Heights[J]);MaxWheelGap=FMath::Max(MaxWheelGap,Gap);
            MaxTilt=FMath::Max(MaxTilt,FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Q.GetUpVector().Z,-1.,1.))));
            Rover->SetActorTransform(FTransform(Q,At));Tick();
            for(auto C:Contacts){TArray<FOverlapResult> Overlaps;FComponentQueryParams CQ(SCENE_QUERY_STAT(Vessel454RoverContact));CQ.AddIgnoredActor(Rover);CQ.bTraceComplex=false;
                C->ComponentOverlapMulti(Overlaps,W,C->GetComponentLocation(),C->GetComponentQuat(),ECC_WorldStatic,CQ);
                for(auto& Hit:Overlaps){auto Other=Hit.GetComponent();if(!Other)continue;const auto Key=C->GetName()+TEXT(" -> ")+Other->GetName();if(Seen.Contains(Key))continue;Seen.Add(Key);Hits.Add(V(Make({{"u",U},{"part",C->GetName()},{"against",Other->GetName()},{"origin",Pt(At)}})).Data);}
            }
            if(Step%8==0)Samples.Add(V(Make({{"direction",Direction},{"u",U},{"origin",Pt(At)},{"up",Pt(Q.GetUpVector())},{"wheelGapCm",Gap}})).Data);
        }
        const FString Name=GroundPath?TEXT("ground"):Route==0?TEXT("fore"):TEXT("aft");
        const bool OK=Surface&&Hits.IsEmpty()&&MaxWheelGap<1.;Check(TEXT("actual rover up/down ")+Name,OK);
        Routes.Add(V(Make({{"route",Name},{"passed",OK},{"surfaceFound",Surface},{"maxWheelGapCm",MaxWheelGap},{"maxTiltDegrees",MaxTilt},{"contacts",Hits},{"trace",Samples}})).Data);
    }
    Scene.Clear();return Finish();
}
