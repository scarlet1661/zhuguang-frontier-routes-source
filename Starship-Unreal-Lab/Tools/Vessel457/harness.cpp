#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerVesselInterior.h"
#include "WayfarerVesselBerth.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "StaticMeshResources.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "PhysicsEngine/BodySetup.h"
#include "Misc/ScopeExit.h"
#include "Misc/FileHelper.h"
using namespace WFData;
namespace {
Map Read457(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return Parse(T);}
FVector Vec(const List& A){return FVector(A[0]->AsNumber(),A[1]->AsNumber(),A[2]->AsNumber());}
List Pt(const FVector& P){return Array({P.X,P.Y,P.Z});}
FBox MeshBounds(UStaticMeshComponent* C,int LOD=0){FBox B(ForceInit);const auto& V=C->GetStaticMesh()->GetRenderData()->LODResources[LOD].VertexBuffers.PositionVertexBuffer;for(uint32 I=0;I<V.GetNumVertices();++I)B+=C->GetComponentTransform().TransformPosition(FVector(V.VertexPosition(I)));return B;}
FBox VesselBounds(AActor* A){FBox B(ForceInit);TArray<UStaticMeshComponent*> Parts;A->GetComponents(Parts);for(auto C:Parts)B+=MeshBounds(C);return B;}
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PROCESSING268_FIXED"))!=TEXT("MAIN268")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const auto Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF457_OUT"));bool Passed=true;List Checks,Ports;FString Error;
    auto Check=[&](const FString& N,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",N},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("BERTH457 %s %s"),*N,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN457"},{"passed",Passed},{"checks",Checks},{"ports",Ports},{"error",Error},
        {"saveWrites",0},{"installed",false},{"gpuVerified",false},{"scope","Native transient collision admission with installed station meshes and accepted C03. Pad floors span existing allowed interval; no campaign flight or visual acceptance."}})),*(Out/TEXT("native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
    auto IV=UWorld::InitializationValues().AllowAudioPlayback(false).RequiresHitProxies(false).CreatePhysicsScene(true).CreateNavigation(false).CreateAISystem(false).ShouldSimulatePhysics(true);
    auto W=UWorld::CreateWorld(EWorldType::Game,false,FName(TEXT("Vessel457Berth")),nullptr,true,ERHIFeatureLevel::Num,&IV);if(!W)return 2;
    GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(W);
    ON_SCOPE_EXIT {W->BeginTearingDown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);};
    WFVesselInterior::FScene Scene;
    if(!Check(TEXT("accepted C03 binds"),Scene.Build(*W,Read457(FPlatformMisc::GetEnvironmentVariable(TEXT("WF457_SCENE"))),Error)))return Finish();
    const FBox Closed=VesselBounds(Scene.Actor());
    Check(TEXT("deployed landing datum remains minus 260 cm"),FMath::Abs(Closed.Min.Z+260.)<.02);
    auto Inputs=Read457(FPlatformMisc::GetEnvironmentVariable(TEXT("WF457_PORTS")));
    const bool PlacementOnly=FPlatformMisc::GetEnvironmentVariable(TEXT("WF457_PLACEMENT_ONLY"))==TEXT("1");
    for(auto P0:A(Inputs,"ports")){
        const auto P=P0->AsObject();const auto Id=S(P,"id");const bool Hangar=S(P,"kind")==TEXT("hangar");
        if(PlacementOnly&&(Hangar||A(P,"contacts").IsEmpty()))continue;
        auto Station=W->SpawnActor<AActor>();auto Root=NewObject<USceneComponent>(Station);Station->AddInstanceComponent(Root);Station->SetRootComponent(Root);Root->RegisterComponent();
        TArray<TPair<UStaticMeshComponent*,FVector>> Doors;double BoundsError=0;List ContactBounds;
        auto Collision=[](UPrimitiveComponent* C){C->SetCollisionObjectType(ECC_WorldStatic);C->SetCollisionResponseToAllChannels(ECR_Block);C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);C->SetGenerateOverlapEvents(false);};
        for(auto R0:A(P,"contacts")){
            auto R=R0->AsObject();if(B(R,"trigger"))continue;
            auto Mesh=LoadObject<UStaticMesh>(nullptr,*S(R,"asset"));if(!Mesh||!Mesh->GetBodySetup()){Error=S(R,"asset");Check(Id+TEXT(" native mesh missing"),false);Station->Destroy();return Finish();}
            auto C=NewObject<UStaticMeshComponent>(Station);Station->AddInstanceComponent(C);C->SetMobility(EComponentMobility::Movable);C->SetupAttachment(Root);C->SetStaticMesh(Mesh);
            FTransform Pose(Vec(A(R,"position")));
            if(!Hangar)Pose=FTransform(FRotationMatrix::MakeFromXZ(Vec(A(R,"xAxis")),Vec(A(R,"zAxis"))).ToQuat()*FQuat(FVector::UpVector,UE_DOUBLE_HALF_PI),Vec(A(R,"position")),FVector(N(R,"scale")));
            C->SetRelativeTransform(Pose);Collision(C);C->RegisterComponent();
            const auto Bound=MeshBounds(C);
            const auto DisplayBound=MeshBounds(C,Hangar?0:I(R,"forcedLod")-1);
            BoundsError=FMath::Max(BoundsError,FMath::Max((DisplayBound.Min-Vec(A(R,"boundsMin"))).GetAbsMax(),(DisplayBound.Max-Vec(A(R,"boundsMax"))).GetAbsMax()));
            ContactBounds.Add(V(Make({{"id",S(R,"id")},{"min",Pt(Bound.Min)},{"max",Pt(Bound.Max)}})).Data);
            if(Hangar){auto Delta=Vec(A(R,"openDelta"));if(!Delta.IsZero())Doors.Emplace(C,Delta);}
        }
        Check(Id+TEXT(" imported contacts agree with source placement"),BoundsError<.2);
        if(PlacementOnly){Ports.Add(V(Make({{"id",Id},{"contactPlacementErrorCm",BoundsError},{"contacts",ContactBounds},{"displayLodMatched",true}})).Data);Station->Destroy();continue;}
        UBoxComponent* Pad=nullptr;
        auto Box=[&](const TCHAR* Name,FVector Center,FVector Half){auto C=NewObject<UBoxComponent>(Station,Name);Station->AddInstanceComponent(C);C->SetupAttachment(Root);C->SetMobility(EComponentMobility::Movable);C->SetBoxExtent(Half);C->SetRelativeLocation(Center);Collision(C);C->RegisterComponent();return C;};
        if(!Hangar){
            Pad=Box(TEXT("SurfacePad"),FVector(0,0,-190),FVector(7000,6000,25));
            if(B(P,"surface")){
                Box(TEXT("North"),FVector(7000,0,-65),FVector(25,6000,100));Box(TEXT("South"),FVector(-7000,0,-65),FVector(25,6000,100));
                Box(TEXT("East"),FVector(0,6000,-65),FVector(7000,25,100));Box(TEXT("West"),FVector(0,-6000,-65),FVector(7000,25,100));
                Box(TEXT("Service"),FVector(520,1200,-70),FVector(35,40,95));
            }
        }
        // Native downward ray measures the actual imported hangar floor.
        FCollisionQueryParams Q(SCENE_QUERY_STAT(BerthFloor),false);Q.AddIgnoredActor(Scene.Actor());FHitResult FloorHit;
        const bool HitFloor=W->LineTraceSingleByObjectType(FloorHit,FVector(0,0,0),FVector(0,0,-400),FCollisionObjectQueryParams(ECC_WorldStatic),Q);
        if(!Check(Id+TEXT(" floor probe hits installed contact"),HitFloor)){Station->Destroy();return Finish();}
        const TArray<double> Floors=Hangar?TArray<double>{FloorHit.ImpactPoint.Z}:TArray<double>{-185.,-165.};List Cases;
        for(double Floor:Floors){
            if(Pad)Pad->SetRelativeLocation(FVector(0,0,Floor-25));
            FTransform Berth;FBox Navigation;const bool Fit=WFVesselBerth::Fit(Closed,-260.,Floor,Berth,Navigation);
            Check(Id+TEXT(" ship adjusts to existing floor with 2 cm margin"),Fit&&FMath::Abs(Navigation.Min.Z-Floor-2.)<.02);
            if(!Fit)continue;
            auto Clear=[&](FTransform A,FTransform B){FHitResult H;return WFVesselBerth::Clear(*W,Closed,A,B,Scene.Actor(),H);};
            Check(Id+TEXT(" uncorrected C03 height is blocked"),!Clear(FTransform::Identity,FTransform::Identity));
            bool Travel=true,ClosedBlocked=true;List Paths;
            if(Hangar){
                Check(Id+TEXT(" four door leaves and all child contacts found"),I(P,"doorLeaves")==4&&Doors.Num()==I(P,"doorContacts"));
                for(int Sign:{-1,1}){auto Start=Berth;Start.AddToTranslation(FVector(Sign*12000,0,0));ClosedBlocked&=!Clear(Start,Berth);}
                Check(Id+TEXT(" closed doors block both approaches"),ClosedBlocked);
                for(auto& Door:Doors)Door.Key->AddRelativeLocation(Door.Value);
                for(int Sign:{-1,1}){auto Start=Berth;Start.AddToTranslation(FVector(Sign*12000,0,0));const bool OK=Clear(Start,Berth)&&Clear(Berth,Start);Travel&=OK;Paths.Add(V(Make({{"from",Pt(Start.GetLocation())},{"to",Pt(Berth.GetLocation())},{"passed",OK}})).Data);}
                Check(Id+TEXT(" open doors admit whole C03 both directions"),Travel);
            }else{
                auto Above=Berth;Above.AddToTranslation(FVector(0,0,2500));Travel=Clear(Above,Berth)&&Clear(Berth,Above);
                // Rotate at altitude, where the existing navigation performs its turn.
                auto Previous=Above;for(int Degree=1;Degree<=90;++Degree){auto Rotated=Above;Rotated.SetRotation(FRotator(0,Degree,0).Quaternion());Travel&=Clear(Previous,Rotated);Previous=Rotated;}
                Paths.Add(V(Make({{"from",Pt(Above.GetLocation())},{"to",Pt(Berth.GetLocation())},{"passed",Travel}})).Data);
                Check(Id+TEXT(" whole C03 descent ascent and high turn clear"),Travel);
            }
            Check(Id+TEXT(" fitted berth clear"),Clear(Berth,Berth));
            Scene.Actor()->SetActorTransform(Berth);
            bool DeployClear=true,PosesOK=true;FBox Expanded(ForceInit);List Blockers;
            // Port envelope only: internal mechanism/body interference is tracked in E456.
            for(int Step=0;Step<=50;++Step){const double T=Step/50.;
                PosesOK&=Scene.SetMechanism(TEXT("airlock_stair"),T)&&Scene.SetMechanism(TEXT("cargo_door_fore"),T)&&Scene.SetCargoPose(1,T,0,T==1?1:0);
                const FBox Now=VesselBounds(Scene.Actor());Expanded+=Now;
                FHitResult H;const bool OK=WFVesselBerth::Clear(*W,Now,FTransform::Identity,FTransform::Identity,Scene.Actor(),H);DeployClear&=OK;
                if(!OK&&Blockers.Num()<8)Blockers.Add(V(Make({{"t",T},{"part",H.GetComponent()?H.GetComponent()->GetName():TEXT("unknown")},{"point",Pt(H.ImpactPoint)}})).Data);
            }
            Check(Id+TEXT(" boarding and freight deployment fit port"),PosesOK&&DeployClear);
            Cases.Add(V(Make({{"floorCm",Floor},{"berthOffset",Pt(Berth.GetLocation())},{"navigationMin",Pt(Navigation.Min)},{"navigationMax",Pt(Navigation.Max)},
                {"expandedMin",Pt(Expanded.Min)},{"expandedMax",Pt(Expanded.Max)},{"travelPassed",Travel},{"mechanismsPassed",DeployClear&&PosesOK},{"blockers",Blockers},{"paths",Paths}})).Data);
            Scene.SetCargoPose(0,0,0,0);Scene.SetMechanism(TEXT("airlock_stair"),0);Scene.SetMechanism(TEXT("cargo_door_fore"),0);Scene.Actor()->SetActorTransform(FTransform::Identity);
            if(Hangar)for(auto& Door:Doors)Door.Key->AddRelativeLocation(-Door.Value);
        }
        Ports.Add(V(Make({{"id",Id},{"kind",S(P,"kind")},{"contactPlacementErrorCm",BoundsError},{"contacts",ContactBounds},{"cases",Cases}})).Data);
        Station->Destroy();
    }
    Scene.Clear();return Finish();
}
