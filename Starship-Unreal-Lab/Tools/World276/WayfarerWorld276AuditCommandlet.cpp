#include "WayfarerWorld276AuditCommandlet.h"
#include "WayfarerWorldReference.h"
#include "WayfarerGameRuntime.h"
#include "WayfarerCharacter.h"
#include "WayfarerSmoothFlight.h"
#include "WayfarerCatalog.h"
#include "WayfarerSurfaceNavigation.h"
#include "WayfarerCargoPresentation.h"
#include "WayfarerWorld.h"
#include "WayfarerFlightVisuals.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/GameInstance.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Misc/ScopeExit.h"
using namespace WFData;
UWayfarerWorld276AuditCommandlet::UWayfarerWorld276AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerWorld276AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_WORLD276_FIXED"))!=TEXT("MAIN276")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi"))||!FPaths::FileExists(FPaths::ProjectDir()/TEXT("world276-marker.json")))return 2;
    TGuardValue<bool> Client(GIsClient,true);auto Prev=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Prev;};
    FString Error;if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error))return 3;
    auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;
    for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto P=Cast<AWayfarerGameRuntime>(*I))R=P;}
    if(!R)return 4;
    bool Passed=true;List Checks;auto Check=[&](FString N,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",N},{"pass",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("WORLD276 %s %s"),*N,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    R->FixtureDirectory=FPaths::ProjectDir()/TEXT("Automation/Verification/save_world276_")+FGuid::NewGuid().ToString(EGuidFormats::Digits);
    if(!Check(TEXT("real runtime isolated save"),R->Initialize([](int Lo,int){return Lo==0?99:18;})))return 5;
    auto Player=W->SpawnActor<AWayfarerCharacter>();Player->SetActorTickEnabled(false);auto PC=W->SpawnActor<APlayerController>();PC->Possess(Player);PC->SetActorTickEnabled(false);R->AttachPlayer(Player);
    auto Reference=W->SpawnActor<AWayfarerWorldReference>();Check(TEXT("actual material component loaded"),Reference->Initialize());
    const auto Campaign=Json(R->Game->Session.Data());int Plans=0;bool Numeric=true,ParamsOK=true;List Samples,ProjectionInputs;
    auto Test=[&](){
        const auto Eye=FVector3d(350,0,160);auto P=WFWorldReference::Read(*R->Game,Eye);++Plans;
        Numeric&=P.Valid&&P.Bodies.Num()==3;
        if(!P.Valid){UE_LOG(LogTemp,Error,TEXT("WORLD276 invalid sample %d: %s"),Plans,*P.Reason);return;}
        List Disks;
        for(int I=0;I<4;++I){const auto& D=I<3?P.Bodies[I]:P.Star;
            Disks.Add(V(Make({{"direction",Array({D.Direction.X,D.Direction.Y,D.Direction.Z})},{"distance",D.DistanceMetres},{"gap",D.Gap},{"radius",FMath::Sin(D.AngularRadius)}})).Data);
        }
        ProjectionInputs.Add(V(Make({{"disks",Disks}})).Data);
        Reference->Apply(P,Eye,FQuat::Identity,76,16.f/9);
        auto Info=Reference->Inspect();ParamsOK&=B(Info,"visible")&&B(Info,"noCollision")&&B(Info,"noShadow")&&B(Info,"noNavigation");
        for(int I=0;I<3;++I){const auto& D=P.Bodies[I];
            const bool ValidDisk=D.Direction.IsNormalized()&&D.Gap>0&&D.Gap<1&&FMath::IsFinite(D.AngularRadius);
            Numeric&=ValidDisk;if(!ValidDisk)UE_LOG(LogTemp,Error,TEXT("WORLD276 invalid disk sample %d body %d"),Plans,I);
            const auto V=Reference->Material()->K2_GetVectorParameterValue(*FString::Printf(TEXT("Direction%d"),I));
            ParamsOK&=FVector(V.R,V.G,V.B).Equals(D.Direction,1e-6);
            const auto Hit=WFWorldReference::Hit(P,D.Direction);Numeric&=Hit>=0;if(Hit<0)UE_LOG(LogTemp,Error,TEXT("WORLD276 missed centre sample %d body %d"),Plans,I);
        }
        // Free look moves only the screen: all celestial direction uniforms stay fixed.
        auto Before=Reference->Material()->K2_GetVectorParameterValue(TEXT("Direction0"));
        Reference->Apply(P,Eye,FRotator(-30,170,20).Quaternion(),52,16.f/9);
        ParamsOK&=Before==Reference->Material()->K2_GetVectorParameterValue(TEXT("Direction0"));
        if(Plans%100==0)Samples.Add(V(Make({{"phase",R->Game->TransitPresentation().Phase},{"frame",Plans},{"body0Degrees",FMath::RadiansToDegrees(P.Bodies[0].AngularRadius)*2}})).Data);
    };
    Test();Check(TEXT("presentation reads never mutate campaign"),Campaign==Json(R->Game->Session.Data()));
    // Fixed epoch port samples, including both near-surface reference heights.
    auto OldTransfer=R->Game->Flight.State.StellarTransfer;auto OldState=R->Game->Flight.State;
    for(const auto& Loc:WFStellar::Locations()){
        R->Game->Flight.State.StellarTransfer.Reset();R->Game->Flight.State.SceneContext=Loc.Id;R->Game->Flight.State.Dock=Loc.Id;R->Game->Flight.State.Position=FWayfarerFlight::Port(Loc.Id);Test();
    }
    R->Game->Flight.State=OldState;
    // Exercise actual route evaluation for all 20 directed routes, never move
    // authoritative ports or copy a personal save.
    for(const auto& A:WFStellar::Locations())for(const auto& B0:WFStellar::Locations())if(A.Id!=B0.Id){
        FVector3d Gate(0,0,-300);
        if(WFCatalog::IsSurface(A.Id))Gate=FVector3d(WFSurface::Gate(A.Id==TEXT("mine_surface")?WFSurface::MiningProfile():WFSurface::AgriculturalProfile(),FVector3f::ZeroVector));
        auto Plan=WFTransit::Plan(A.Id,B0.Id,Gate);WFTransit::FState S;
        if(!Plan.Valid){Numeric=false;UE_LOG(LogTemp,Error,TEXT("WORLD276 invalid route %s -> %s"),*A.Id,*B0.Id);continue;}
        for(int I=0;I<=80;++I){S.Elapsed=I==80?Plan.Duration():Plan.Duration()*I/80.;S.Running=I<80;auto Record=WFTransit::Record(Plan,S);Numeric&=Record.IsValid();if(!Record)UE_LOG(LogTemp,Error,TEXT("WORLD276 rejected sample %s -> %s frame %d"),*A.Id,*B0.Id,I);R->Game->Flight.State.StellarTransfer=Record;Test();}
    }
    R->Game->Flight.State=OldState;
    Check(TEXT("finite body projection and ray ownership across all routes"),Numeric&&Plans>1600);
    Check(TEXT("real component uniforms no collision shadow navigation and free-look invariant"),ParamsOK);
    auto P=WFWorldReference::Read(*R->Game,{350,0,160});
    auto Invalid=P;Invalid.Valid=false;Reference->Apply(Invalid,{0,0,0},FQuat::Identity,76,16.f/9);Check(TEXT("invalid frame hides stale background"),!B(Reference->Inspect(),"visible"));
    Reference->Apply(P,{0,0,0},FQuat::Identity,76,0);Check(TEXT("invalid viewport hides background"),!B(Reference->Inspect(),"visible"));
    // Genuine runtime lifecycle + existing two freight trips, pause, takeover,
    // rejected save, restart and settlement: background enabled via config.
    auto Journey=WFSmoothFlight::Audit(*R);Check(TEXT("existing freight and restart with world reference enabled"),B(Journey,"passed"));
    int Count=0;for(TActorIterator<AWayfarerWorldReference> I(W);I;++I)++Count;
    Check(TEXT("one runtime background plus one diagnostic; no growth on reload"),Count==2);
    Reference->Destroy();
    auto Result=Make({{"task","MAIN276"},{"format",1},{"passed",Passed},{"checks",Checks},{"projectionPlans",Plans},{"samples",Samples},{"journey",Journey},{"gpuVerified",false},{"installed",false},{"personalSaveAccessed",false}});
    FFileHelper::SaveStringToFile(Json(Make({{"plans",ProjectionInputs}})),*(FPaths::ProjectDir()/TEXT("Automation/Evidence/world276-projection-inputs.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    FFileHelper::SaveStringToFile(Json(Result),*(FPaths::ProjectDir()/TEXT("Automation/Evidence/world276-native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    R->Game.Reset();R->Save.Reset();Player->Runtime=nullptr;return Passed?0:6;
}
