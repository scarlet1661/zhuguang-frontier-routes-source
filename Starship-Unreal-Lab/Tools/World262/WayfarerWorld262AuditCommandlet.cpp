#include "WayfarerWorld262AuditCommandlet.h"
#include "WayfarerWorld.h"
#include "WayfarerMechanisms.h"
#include "WayfarerCharacter.h"
#include "WayfarerFlight.h"
#include "WayfarerData.h"
#include "Engine/GameInstance.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Components/StaticMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Misc/ScopeExit.h"
#include "HAL/PlatformProcess.h"
#include "Modules/ModuleManager.h"
using namespace WFData;
namespace {
List XYZ(FVector P){return Array({P.X,P.Y,P.Z});}
Map Bounds(const FBox& B){return Make({{"min",XYZ(B.Min)},{"max",XYZ(B.Max)}});}
FString Source(AActor* A){for(auto T:A->Tags){auto S=T.ToString();if(S.StartsWith(TEXT("part_"))||S.StartsWith(TEXT("wpart_"))||S.StartsWith(TEXT("wcontact_")))return S;}return A->GetName();}
}
UWayfarerWorld262AuditCommandlet::UWayfarerWorld262AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerWorld262AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_WORLD262_FIXED"))!=TEXT("MAIN262")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi"))||!FPaths::FileExists(FPaths::ProjectDir()/TEXT("world262-marker.json")))return 2;
    TGuardValue<bool> StandaloneClient(GIsClient,true);
    UWorld* PreviousWorld=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=PreviousWorld;};
    FString Error;if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error))return 3;
    auto W=Instance->GetWorld();AWayfarerWorld* Station=nullptr;AWayfarerMechanisms* Ship=nullptr;AWayfarerCharacter* Person=nullptr;
    for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto P=Cast<AWayfarerWorld>(*I))Station=P;if(auto P=Cast<AWayfarerMechanisms>(*I))Ship=P;if(auto P=Cast<AWayfarerCharacter>(*I))Person=P;}
    bool Passed=true;List Checks,Stations,MechanismSamples;
    auto Check=[&](FString N,bool OK){Checks.Add(V(Make({{"name",N},{"passed",OK}})).Data);Passed&=OK;};
    Check(TEXT("standalone no network"),W->GetNetDriver()==nullptr&&W->GetNetMode()==NM_Standalone);
    Check(TEXT("installed world and ship bindings"),Station&&Ship&&Station->InitializeBindings()&&Ship->InitializeBindings());
    if(!Station||!Ship)return 4;
    if(!Person)Person=W->SpawnActor<AWayfarerCharacter>();Person->SetActorTickEnabled(false);Person->External=true;
    auto ShipBox=[&](){FBox Box(ForceInit);int Count=0;for(TActorIterator<AActor> I(W);I;++I)if(I->ActorHasTag(TEXT("WayfarerLab")))for(auto C:I->GetComponents()){auto M=Cast<UStaticMeshComponent>(C);if(M&&M->GetStaticMesh()&&M->IsVisible()&&!M->bHiddenInGame&&!I->IsHidden()&&Source(*I).StartsWith(TEXT("part_"))){Box+=M->Bounds.GetBox();++Count;}}Check(TEXT("visible ship render assembly present"),Count>100&&Box.IsValid);return Box;};
    Ship->SetDocked(false,true);Ship->SetLanding(false,true);const FBox Stowed=ShipBox();
    Ship->SetDocked(true,true);Ship->SetLanding(true,true);Ship->SetDoor(0,true);Ship->SetDoor(1,true);
    FBox MechanismEnvelope=Stowed;
    // Actual installed mechanism code; independent visual-bounds probe, no save/session.
    for(int I=0;I<=160;++I){Ship->SetLift(-1.635f+1.635f*I/160.f,float(I)/160.f);Ship->SetEntryGate(float(I)/160.f);Ship->Advance(.05f);auto B=ShipBox();MechanismEnvelope+=B;MechanismSamples.Add(V(Make({{"step",I},{"boundsUEcm",Bounds(B)}})).Data);}
    Ship->SetDocked(false,true);Ship->SetLanding(false,true);Ship->SetDoor(0,false);Ship->SetDoor(1,false);for(int I=0;I<80;++I)Ship->Advance(.05f);
    for(const FString Id:{TEXT("meadow"),TEXT("relay")}){
        Station->SetStellarContext(Id,true);const auto Port=AWayfarerWorld::Port(Id);Station->SetFlightPose(Port,FQuat::Identity);Station->Advance(2,Id,nullptr,false);
        List Components;
        for(TActorIterator<AActor> I(W);I;++I)if(I->ActorHasTag(TEXT("WorldRuntime")))for(auto C:I->GetComponents())if(auto P=Cast<UPrimitiveComponent>(C))if(P->IsVisible()&&!P->bHiddenInGame&&!I->IsHidden()||P->GetCollisionEnabled()!=ECollisionEnabled::NoCollision){
            const auto B=P->Bounds.GetBox();if((B.GetCenter()).Size()>200000)continue;
            auto Row=Make({{"id",Source(*I)},{"component",P->GetName()},{"boundsUEcm",Bounds(B)},{"visible",P->IsVisible()&&!P->bHiddenInGame&&!I->IsHidden()},{"collision",int(P->GetCollisionEnabled())},{"camera",int(P->GetCollisionResponseToChannel(ECC_Camera))},{"pawn",int(P->GetCollisionResponseToChannel(ECC_Pawn))}});
            if(auto M=Cast<UStaticMeshComponent>(P))if(M->GetStaticMesh())Set(Row,"mesh",M->GetStaticMesh()->GetPathName());Components.Add(V(Row).Data);
        }
        FWayfarerFlight Flight;Flight.State.Dock.Empty();Flight.State.SceneContext=Id;Flight.State.Position=FWayfarerFlight::Port(Id)+FVector3f(0,0,-300);Flight.State.Yaw=0;Flight.State.Pitch=0;
        Flight.OriginPort=TEXT("haven");Flight.Destination=Id;Flight.CanTravel=true;Flight.Persist=[](const FWayfarerFlightSnapshot&,bool){return true;};
        Check(Id+TEXT(" native local arrival starts from current session exit"),Flight.StartJourney(true,false));
        List Frames;FBox RouteBox(ForceInit);int ClampFrames=0;double MinBoom=3100;bool G2=false;
        for(int I=0;I<7500&&Flight.State.Dock.IsEmpty();++I){
            Station->SetFlightPose(Flight.PresentationPosition(),Flight.PresentationRotation());Station->Advance(.02f,TEXT(""),nullptr,false);Person->UpdateOrbit();
            const auto Rot=Flight.PresentationRotation();const FVector At=Flight.PresentationPosition()-Port;FBox Hull=Stowed.TransformBy(FTransform(Rot,At));RouteBox+=Hull;
            const double Boom=FVector::Distance(Person->Camera->GetComponentLocation(),FVector(0,0,100));MinBoom=FMath::Min(MinBoom,Boom);if(Boom<3099)++ClampFrames;
            auto Row=Make({{"time",I*.02},{"positionUEcm",XYZ(At)},{"yawRadians",Flight.State.Yaw},{"pitchRadians",Flight.State.Pitch},{"speedMps",Flight.Speed},{"docking",Flight.Docking},{"hullBoundsUEcm",Bounds(Hull)},{"cameraSiteUEcm",XYZ(Rot.RotateVector(Person->Camera->GetComponentLocation())+At)},{"boomCm",Boom}});
            if(!G2&&Flight.Distance()<=95){Set(Row,"firstAtOrBelow95m",true);G2=true;}
            Frames.Add(V(Row).Data);Flight.Tick(.02f,true);
        }
        Check(Id+TEXT(" native local arrival docks"),Flight.State.Dock==Id&&!Flight.SaveFailed);Check(Id+TEXT(" sampled G2"),G2);
        // Compare the author's hypothetical inbound pose with the actual swept camera.
        Station->SetFlightPose(Port+FVector(9500,0,0),FRotator(0,180,0).Quaternion());Station->Advance(2,TEXT(""),nullptr,false);Person->UpdateOrbit();
        auto Hyp=Make({{"positionUEcm",XYZ(FRotator(0,180,0).RotateVector(Person->Camera->GetComponentLocation())+FVector(9500,0,0))},{"boomCm",FVector::Distance(Person->Camera->GetComponentLocation(),FVector(0,0,100))}});
        Stations.Add(V(Make({{"id",Id},{"componentsAtBerth",Components},{"arrivalFrames",Frames},{"arrivalHullUnionUEcm",Bounds(RouteBox)},{"cameraClampFrames",ClampFrames},{"minimumBoomCm",MinBoom},{"authorG2WithNativeCamera",Hyp}})).Data);
    }
    auto Result=Make({{"task","MAIN262"},{"passed",Passed},{"cpuOnly",true},{"savedOrInstalled",false},{"checks",Checks},{"shipStowedBoundsUEcm",Bounds(Stowed)},{"mechanismEnvelopeUEcm",Bounds(MechanismEnvelope)},{"mechanismSamples",MechanismSamples},{"stations",Stations},{"limits","Installed native map/flight/boom sampled at runtime's 50Hz fixed flight step. Mechanisms sampled at 20Hz. Full visual hull AABBs are conservative; no candidate meshes installed. No GPU, candidate physical route sweep or player save validation is implied."},{"moduleFile",FModuleManager::Get().GetModuleFilename(TEXT("WayfarerRuntime"))}});
    FFileHelper::SaveStringToFile(Json(Result),*(FPaths::ProjectDir()/TEXT("Automation/Evidence/world262-native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    return Passed?0:5;
}
