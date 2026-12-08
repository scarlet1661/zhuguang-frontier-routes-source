#include "WayfarerWorld269AuditCommandlet.h"
#include "WayfarerWorld.h"
#include "WayfarerMechanisms.h"
#include "WayfarerFlight.h"
#include "WayfarerData.h"
#include "WayfarerCargoPresentation.h"
#include "Engine/GameInstance.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "Engine/OverlapResult.h"
#include "EngineUtils.h"
#include "Components/StaticMeshComponent.h"
#include "PhysicsEngine/BodySetup.h"
#include "PhysicsEngine/BodyInstance.h"
#include "Misc/FileHelper.h"
#include "Misc/ScopeExit.h"
#include "Modules/ModuleManager.h"
using namespace WFData;
namespace {
FVector Vec(const List& A){return FVector(A[0]->AsNumber(),A[1]->AsNumber(),A[2]->AsNumber());}
FVector Site(FVector P){return FVector(P.Y,P.X,P.Z)*100;}
List XYZ(FVector P){return Array({P.X,P.Y,P.Z});}
Map Box(const FBox& B){return Make({{"min",XYZ(B.Min)},{"max",XYZ(B.Max)}});}
}
UWayfarerWorld269AuditCommandlet::UWayfarerWorld269AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerWorld269AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_WORLD269_FIXED"))!=TEXT("MAIN269")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi"))||!FPaths::FileExists(FPaths::ProjectDir()/TEXT("world269-marker.json")))return 2;
    FString Text;FFileHelper::LoadFileToString(Text,*(FPaths::ProjectDir()/TEXT("SourceData/world269-plan.json")));auto Plan=Parse(Text);if(!Plan)return 3;
    TGuardValue<bool> StandaloneClient(GIsClient,true);UWorld* Previous=GWorld;
    auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
    FString Error;if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error))return 4;
    auto W=Instance->GetWorld();AWayfarerWorld* Station=nullptr;AWayfarerMechanisms* Ship=nullptr;
    TArray<AActor*> Existing;for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);Existing.Add(*I);if(auto P=Cast<AWayfarerWorld>(*I))Station=P;if(auto P=Cast<AWayfarerMechanisms>(*I))Ship=P;}
    bool Passed=true;List Checks,Routes,Contacts,Mechanisms,VisualRows,CargoRows;
    auto Check=[&](FString N,bool OK){Checks.Add(V(Make({{"name",N},{"passed",OK}})).Data);Passed&=OK;if(!OK)UE_LOG(LogTemp,Warning,TEXT("WORLD269 FAIL %s"),*N);};
    if(!Station||!Ship||!Station->InitializeBindings()||!Ship->InitializeBindings())return 5;
    // Match the real runtime setup: derive the clearance hull after stowing
    // the boarding gear and configuring the fixed landing reference.
    Ship->SetDocked(false,true);Ship->SetLanding(true,true);
    if(!Station->ConfigureSurfaceHull()||!Station->ConfigureStellarContexts())return 5;
    Check(TEXT("standalone map without network"),W->GetNetDriver()==nullptr&&W->GetNetMode()==NM_Standalone);
    USceneComponent* Frame=nullptr;TArray<USceneComponent*> Components;Station->GetComponents(Components);for(auto C:Components)if(C->GetName()==TEXT("WorldFrame"))Frame=C;if(!Frame)return 6;
    auto ShipBox=[&](){FBox B(ForceInit);for(auto Actor:Existing)if(Actor->ActorHasTag(TEXT("WayfarerLab")))for(auto C:Actor->GetComponents())if(auto M=Cast<UStaticMeshComponent>(C))if(M->GetStaticMesh()&&M->IsVisible()&&!M->bHiddenInGame&&!Actor->IsHidden())B+=M->Bounds.GetBox();return B;};
    Ship->SetDocked(false,true);Ship->SetLanding(false,true);const auto Hull=ShipBox();Check(TEXT("whole visible ship envelope"),Hull.IsValid&&Hull.GetSize().GetMax()<6000);
    TMap<FString,TArray<UStaticMeshComponent*>> Bodies,Visuals;TMap<UStaticMeshComponent*,FVector> Centers;TMap<UStaticMeshComponent*,FString> IDs;
    // Independent contact actors are attached to the same floating world frame.
    // Render +90 yaw is local only; site collision vertices already use UE axes.
    for(const auto& StationId:{FString(TEXT("meadow")),FString(TEXT("relay"))}){
        for(auto Val:A(Plan,"units")){
            auto U=Val->AsObject();if(S(U,"station")!=StationId)continue;const auto Id=S(U,"unit"),Path=TEXT("/Game/World269/Meshes/")+Id+TEXT(".")+Id;
            auto Mesh=LoadObject<UStaticMesh>(nullptr,*Path);Check(Id+TEXT(" load three LOD"),Mesh&&Mesh->GetNumLODs()==3);if(!Mesh)continue;
            auto C=NewObject<UStaticMeshComponent>(Station);Station->AddInstanceComponent(C);C->SetupAttachment(Frame);C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(Mesh);C->SetRelativeLocation(AWayfarerWorld::Port(StationId)+Vec(A(U,"pivotUeCm")));C->SetRelativeRotation(FRotator(0,90,0));C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetGenerateOverlapEvents(false);C->RegisterComponent();Visuals.FindOrAdd(StationId).Add(C);
            VisualRows.Add(V(Make({{"unit",Id},{"pivotUeCm",XYZ(Vec(A(U,"pivotUeCm")))},{"localYaw",90},{"noCollision",C->GetCollisionEnabled()==ECollisionEnabled::NoCollision}})).Data);
        }
        auto Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));if(!Cube)return 7;
        for(auto Val:A(M(Plan,"collisions"),TCHAR_TO_UTF8(*StationId))){
            auto R=Val->AsObject();const FString Id=S(R,"id");auto Mesh=DuplicateObject<UStaticMesh>(Cube,GetTransientPackage(),*Id);auto B=Mesh->GetBodySetup();B->AggGeom.EmptyElements();B->CollisionTraceFlag=CTF_UseSimpleAsComplex;B->bGenerateMirroredCollision=false;FVector Center;
            if(S(R,"shape")==TEXT("box")){
                FKBoxElem E;Center=Site(Vec(A(R,"centre")));E.Center=FVector::ZeroVector;const auto H=Vec(A(R,"half"))*200;E.X=H.X;E.Y=H.Y;E.Z=H.Z;auto X=Vec(A(R,"axisX")),Z=Vec(A(R,"axisZ"));E.Rotation=FRotationMatrix::MakeFromXZ(FVector(X.Y,X.X,X.Z),FVector(Z.Y,Z.X,Z.Z)).Rotator();B->AggGeom.BoxElems.Add(E);
            }else{
                FKConvexElem E;Center=FVector::ZeroVector;for(auto Q:A(R,"pointsSiteM")){auto P=Site(Vec(Q->AsArray()));Center+=P;E.VertexData.Add(P);}Center/=E.VertexData.Num();for(auto& P:E.VertexData)P-=Center;E.UpdateElemBox();B->AggGeom.ConvexElems.Add(E);
            }
            B->InvalidatePhysicsData();B->CreatePhysicsMeshes();Check(Id+TEXT(" Chaos cooked"),B->AggGeom.GetElementCount()==1&&(B->AggGeom.ConvexElems.IsEmpty()||bool(B->AggGeom.ConvexElems[0].GetChaosConvexMesh())));
            auto C=NewObject<UStaticMeshComponent>(Station);Station->AddInstanceComponent(C);C->SetupAttachment(Frame);C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(Mesh);C->SetRelativeLocation(AWayfarerWorld::Port(StationId)+Center);C->SetVisibility(false);C->SetHiddenInGame(true);C->SetCollisionObjectType(ECC_WorldStatic);C->SetCollisionResponseToAllChannels(ECR_Block);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetGenerateOverlapEvents(false);C->RegisterComponent();Bodies.FindOrAdd(StationId).Add(C);Centers.Add(C,Center);IDs.Add(C,Id);
        }
    }
    Check(TEXT("38 independent visual units and 232 proposed native bodies"),Visuals[TEXT("meadow")].Num()+Visuals[TEXT("relay")].Num()==38&&Bodies[TEXT("meadow")].Num()==104&&Bodies[TEXT("relay")].Num()==128);
    auto Context=[&](const FString& Id){for(auto& P:Bodies)for(auto C:P.Value)C->SetCollisionEnabled(P.Key==Id?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);for(auto& P:Visuals)for(auto C:P.Value)C->SetVisibility(P.Key==Id);Station->SetStellarContext(Id,true);};
    auto NewOverlap=[&](const FBox& Box){TArray<FOverlapResult> Hits;W->OverlapMultiByChannel(Hits,Box.GetCenter(),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeBox(Box.GetExtent()));for(auto H:Hits)if(IDs.Contains(Cast<UStaticMeshComponent>(H.GetComponent())))return true;return false;};
    FString CargoBinding,OracleText;FFileHelper::LoadFileToString(CargoBinding,*(FPaths::ProjectDir()/TEXT("SourceData/runtime-cargo-bindings.json")));FFileHelper::LoadFileToString(OracleText,*(FPaths::ProjectDir()/TEXT("SourceData/cargo-unity-oracle.json")));auto Oracle=Parse(OracleText);if(!Oracle)return 9;
    for(const auto& Id:{FString(TEXT("meadow")),FString(TEXT("relay"))}){
        Context(Id);Station->SetFlightPose(AWayfarerWorld::Port(Id),FQuat::Identity);Station->Advance(2,Id,nullptr,false);
        int Positive=0,CameraPositive=0;for(auto C:Bodies[Id]){
            const auto At=C->GetComponentLocation();FHitResult Hit;const auto Ex=C->GetStaticMesh()->GetBodySetup()->AggGeom.CalcAABB(FTransform::Identity).GetExtent();const FVector Ray(Ex.Size()+1000,0,0);
            const bool Direct=C->LineTraceComponent(Hit,At+Ray,At-Ray,FCollisionQueryParams(SCENE_QUERY_STAT(W269),false));Positive+=Direct;
            const bool Cam=W->OverlapBlockingTestByChannel(At,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(.2f));CameraPositive+=Cam;
            Check(IDs[C]+TEXT(" actual body ray"),Direct);
        }
        Check(Id+TEXT(" native collision positive and camera blocking"),Positive==Bodies[Id].Num()&&CameraPositive==Bodies[Id].Num());
        Contacts.Add(V(Make({{"id",Id},{"bodies",Bodies[Id].Num()},{"bodyHits",Positive},{"cameraPositive",CameraPositive}})).Data);
        // Use the same real flight + conservative angular hull sweep as the game.
        FWayfarerFlight F;int Queries=0;F.ConfigureSurfacePorts({WFSurface::AgriculturalProfile(),WFSurface::MiningProfile()},[](FVector3f A,FVector3f B){return !A.ContainsNaN()&&!B.ContainsNaN();},[&](const auto& A,const auto& B){++Queries;return Station->SurfaceClearance(A,B);});
        F.State.Dock.Empty();F.State.SceneContext=Id;F.State.Position=FWayfarerFlight::Port(Id)+FVector3f(0,0,-300);F.Destination=Id;F.OriginPort=TEXT("haven");F.CanTravel=true;F.Persist=[](const auto&,bool){return true;};Check(Id+TEXT(" arrival starts"),F.StartJourney(true,false));int Steps=0;
        for(;Steps<9000&&F.State.Dock.IsEmpty();++Steps){Station->SetFlightPose(F.PresentationPosition(),F.PresentationRotation());Station->Advance(.02f,TEXT(""),nullptr,false);F.Tick(.02f,true);if(!F.Cruise&&!F.Docking&&F.State.Dock.IsEmpty())break;}
        Check(Id+TEXT(" P1 actual whole-ship arrival and exact berth"),F.State.Dock==Id&&!F.SaveFailed&&F.Distance()==0);
        Routes.Add(V(Make({{"id",Id},{"steps",Steps},{"hullQueries",Queries},{"docked",F.State.Dock==Id},{"stopReason",F.StopReason},{"distance",F.Distance()}})).Data);
        Station->SetFlightPose(AWayfarerWorld::Port(Id),FQuat::Identity);Station->Advance(2,Id,nullptr,false);
        int Bad=0;Ship->SetDocked(true,true);Ship->SetLanding(true,true);Ship->SetDoor(0,true);Ship->SetDoor(1,true);
        for(int I=0;I<=160;++I){const float T=float(I)/160;Ship->SetLift(-1.635f+1.635f*T,T);Ship->SetEntryGate(T);Ship->Advance(.05f);Bad+=NewOverlap(ShipBox());}
        Check(Id+TEXT(" 161 real door stair lift mechanism envelopes clear of P1"),Bad==0);
        Ship->SetDocked(false,true);Ship->SetLanding(false,true);Ship->SetDoor(0,false);Ship->SetDoor(1,false);for(int I=0;I<161;++I){Ship->Advance(.05f);Bad+=NewOverlap(ShipBox());}
        Check(Id+TEXT(" closing mechanism envelopes clear of P1"),Bad==0);Mechanisms.Add(V(Make({{"id",Id},{"samples",322},{"blocked",Bad}})).Data);
        // Exercise the original cargo timeline and its real rendered/collision
        // adapters at each candidate station, including player-yield frames.
        Ship->SetDocked(true,true);Ship->SetLanding(true,true);
        for(auto TV:A(Oracle,"transfers")){
            auto Transfer=TV->AsObject();auto Cargo=W->SpawnActor<AWayfarerCargoPresentation>();Cargo->BindingData=CargoBinding;
            Check(Id+TEXT(" cargo bindings"),Cargo->InitializeBindings(Ship));Cargo->Sync(M(Transfer,"before"));Cargo->Enqueue(M(Transfer,"before"),M(Transfer,"after"));int Frames=0,Blocked=0,YieldFrames=0;bool Timeline=true;
            for(auto FV:A(Transfer,"frames")){
                auto FrameData=FV->AsObject();FVector3f Crew;const bool HasCrew=Has(FrameData,"crew");if(HasCrew)Crew=FVector3f(Vec(A(FrameData,"crew")));
                const float Delta=N(FrameData,"delta");Cargo->Advance(Delta,B(FrameData,"ready"),HasCrew?&Crew:nullptr);Ship->Advance(Delta);Station->Advance(Delta,Id,nullptr,Cargo->Model.Busy());
                const auto Expected=M(FrameData,"snapshot");Timeline&=Cargo->Model.Busy()==B(Expected,"busy")&&Cargo->Model.Waiting==B(Expected,"waiting")&&Cargo->Model.Received.Num()==N(Expected,"received");YieldFrames+=Cargo->Model.Waiting;Blocked+=NewOverlap(ShipBox());
                TArray<UStaticMeshComponent*> Render;Cargo->GetComponents(Render);for(auto C:Render)if(C->IsVisible()&&!C->bHiddenInGame&&C->GetStaticMesh())Blocked+=NewOverlap(C->Bounds.GetBox());++Frames;
            }
            const bool OK=Timeline&&!Cargo->Model.Busy()&&Blocked==0;Check(Id+TEXT(" cargo ")+S(Transfer,"name")+TEXT(" completion, yielding and P1 clearance"),OK);
            CargoRows.Add(V(Make({{"station",Id},{"fixture",S(Transfer,"name")},{"frames",Frames},{"yieldFrames",YieldFrames},{"timelineMatches",Timeline},{"blocked",Blocked},{"finished",!Cargo->Model.Busy()}})).Data);Cargo->Destroy();
        }
        int Off=0;for(auto C:Bodies[Id]){C->SetCollisionEnabled(ECollisionEnabled::NoCollision);FHitResult H;auto At=C->GetComponentLocation();Off+=!C->LineTraceComponent(H,At+FVector(100000,0,0),At-FVector(100000,0,0),FCollisionQueryParams());}Check(Id+TEXT(" context off disables actual body queries"),Off==Bodies[Id].Num());
    }
    auto R=Make({{"task","MAIN269"},{"passed",Passed},{"cpuOnly",true},{"checks",Checks},{"contacts",Contacts},{"routes",Routes},{"mechanisms",Mechanisms},{"cargo",CargoRows},{"visuals",VisualRows},{"shipHull",Box(Hull)},{"gpuVerified",false},{"installed",false},{"moduleFile",FModuleManager::Get().GetModuleFilename(TEXT("WayfarerRuntime"))},{"limits","NullRHI actual Chaos/query, full-map mechanisms and synthetic existing cargo transfer fixtures; not GPU, arbitrary flight attitude, economic settlement or manual play acceptance. No personal save read."}});
    FFileHelper::SaveStringToFile(Json(R),*(FPaths::ProjectDir()/TEXT("Automation/Evidence/world269-native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:8;
}
