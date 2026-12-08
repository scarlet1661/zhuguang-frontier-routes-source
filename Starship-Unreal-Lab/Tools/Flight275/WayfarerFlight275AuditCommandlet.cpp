#include "WayfarerFlight275AuditCommandlet.h"
#include "WayfarerGameRuntime.h"
#include "WayfarerCharacter.h"
#include "WayfarerSmoothFlight.h"
#include "WayfarerCargoPresentation.h"
#include "WayfarerData.h"
#include "Engine/GameInstance.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/ScopeExit.h"
using namespace WFData;
UWayfarerFlight275AuditCommandlet::UWayfarerFlight275AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerFlight275AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_FLIGHT275_FIXED"))!=TEXT("MAIN275")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi"))||!FPaths::FileExists(FPaths::ProjectDir()/TEXT("flight275-marker.json")))return 2;
    TGuardValue<bool> StandaloneClient(GIsClient,true);
    UWorld* PreviousWorld=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=PreviousWorld;};
    FString Error;if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error))return 3;
    auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;
    for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto P=Cast<AWayfarerGameRuntime>(*I))R=P;}
    if(!R)return 4;
    bool Passed=true;List Checks;auto Check=[&](const FString& N,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",N},{"pass",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("FLIGHT275 %s %s"),*N,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    Check(TEXT("standalone no network"),W->GetNetDriver()==nullptr&&W->GetNetMode()==NM_Standalone);
    R->FixtureDirectory=FPaths::ProjectDir()/TEXT("Automation/Verification/save_flight275_")+FGuid::NewGuid().ToString(EGuidFormats::Digits);
    if(!Check(TEXT("normal startup uses isolated synthetic store"),R->Initialize([](int Lo,int){return Lo==0?99:18;})))return 5;
    auto P=W->SpawnActor<AWayfarerCharacter>();P->SetActorTickEnabled(false);
    auto PC=W->SpawnActor<APlayerController>();PC->SetActorTickEnabled(false);PC->Possess(P);
    R->AttachPlayer(P);
    Check(TEXT("startup config admits both continuous flight and chase without audit setters"),R->Game->Session.SmoothFlightCandidate&&P->FlightCameraCandidate&&P->Runtime==R);
    // A presentation profile is not a save migration. Its switches only choose
    // the rules for the next departure, never rewrite a saved journey.
    auto Plan=WFTransit::Plan(TEXT("haven"),TEXT("relay"),FVector3d(0,0,-300));
    auto Legacy=WFTransit::Record(Plan,{10,true});const auto LegacyJson=Json(Legacy);
    auto Old=R->Game->Flight.State.StellarTransfer;R->Game->Flight.State.StellarTransfer=Legacy;
    R->ApplyFlightProfile();WFTransit::FPlan Restored;WFTransit::FState State;
    Check(TEXT("legacy in-progress route is not converted by new profile"),R->Game->StellarSample(Restored,State)&&!Restored.Smooth&&Json(R->Game->Flight.State.StellarTransfer)==LegacyJson);
    R->Game->Flight.State.StellarTransfer=Old;
    auto Journey=WFSmoothFlight::Audit(*R);
    Check(TEXT("combined actual-map trip takeover save recovery and two deliveries"),B(Journey,"passed"));
    // Rollback affects future admissions. Existing rules3 remains readable.
    auto Smooth=WFTransit::Plan(TEXT("haven"),TEXT("relay"),FVector3d(0,0,-300));WFTransit::FState SmoothState;
    Check(TEXT("candidate state valid for rollback probe"),WFSmoothFlight::Enable(Smooth,SmoothState,20));
    const auto Saved=WFTransit::Record(Smooth,SmoothState);const auto SavedJson=Json(Saved);R->Game->Flight.State.StellarTransfer=Saved;
    const auto Campaign=Json(R->Game->Session.Data());P->ApplyLookDelta(3,1,true);auto Manual=P->OrbitState().Direction;
    R->ApplyFlightProfile();
    Check(TEXT("idempotent admission preserves user orbit"),P->OrbitState().Manual&&P->OrbitState().Direction.Equals(Manual,1e-9));
    GConfig->SetBool(TEXT("WayfarerFlightExperience"),TEXT("ContinuousRoutes"),false,GGameIni);
    GConfig->SetBool(TEXT("WayfarerFlightExperience"),TEXT("ChaseCamera"),false,GGameIni);R->ApplyFlightProfile();
    Check(TEXT("rollback disables new admissions without changing stored progress"),!R->Game->Session.SmoothFlightCandidate&&!P->FlightCameraCandidate&&Campaign==Json(R->Game->Session.Data())&&SavedJson==Json(R->Game->Flight.State.StellarTransfer)&&R->Game->StellarSample(Restored,State)&&Restored.Smooth.IsValid());
    auto Result=Make({{"task","MAIN275"},{"passed",Passed},{"checks",Checks},{"journey",Journey},{"usesActualMap",true},{"cpuOnly",true},{"gpuVerified",false},{"installed",false},{"personalSaveAccessed",false}});
    FFileHelper::SaveStringToFile(Json(Result),*(FPaths::ProjectDir()/TEXT("Automation/Evidence/flight275-native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    R->Game.Reset();R->Save.Reset();P->Runtime=nullptr;
    return Passed?0:6;
}
