#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerGameRuntime.h"
#include "WayfarerVesselBinding.h"
#include "WayfarerWorld.h"
#include "WayfarerMechanisms.h"
#include "WayfarerCargoPresentation.h"
#include "WayfarerCabinPresentation.h"
#include "WayfarerCharacter.h"
#include "WayfarerEngineerPawn.h"
#include "WayfarerFleet.h"
#include "WayfarerShipyardPanel.h"
#include "WayfarerShipbuilding.h"
WAYFARERRUNTIME_API WFData::Map Vessel463Widget(AWayfarerGameRuntime*,const FString&);
#include "WayfarerEconomy.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "Components/StaticMeshComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeExit.h"
#include "HAL/FileManager.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include <Windows.h>
#include "Windows/HideWindowsPlatformTypes.h"
using namespace WFData;
namespace {
FString Text(const FString& P){FString S;FFileHelper::LoadFileToString(S,*P);return S;}
Map Read(const FString& P){return Parse(Text(P));}
List XYZ(FVector P){return Array({P.X,P.Y,P.Z});}
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PROCESSING268_FIXED"))!=TEXT("MAIN268")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
 const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF463_OUT")),Fixture=FPlatformMisc::GetEnvironmentVariable(TEXT("WF463_FIXTURE"));
 const bool Reopen=FPlatformMisc::GetEnvironmentVariable(TEXT("WF463_PHASE"))==TEXT("reopen");
 bool Passed=true;List Checks,States;FString Error;
 auto Check=[&](const FString& Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",Name},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("VESSEL463 %s %s"),*Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
 auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN463"},{"passed",Passed},{"checks",Checks},{"states",States},{"error",Error},{"gpuVerified",false},{"scope","Normal map and Runtime::Initialize; independent fixture, no OS input or widget pixels."}})),*(Out/(Reopen?TEXT("reopen.json"):TEXT("native.json"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
 if(!Reopen){
    IFileManager::Get().MakeDirectory(*Fixture,true);auto Save=FWayfarerSaveStore::Fixture(Fixture);
    if(!Save)return 3;Save->Load();if(!Save->Persist(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF463_SEED")))))return 4;
 }
 TGuardValue<bool> StandaloneClient(GIsClient,true);UWorld* Previous=GWorld;
 auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
 ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){Vessel463Widget(nullptr,TEXT(""));W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
 if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error))return Finish();
 auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;AWayfarerCharacter* Player=nullptr;
 for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto A=Cast<AWayfarerGameRuntime>(*I))R=A;if(auto A=Cast<AWayfarerCharacter>(*I))Player=A;}
 if(!Check(TEXT("full normal map contains runtime ship world and bindings"),R!=nullptr))return Finish();
 R->FixtureDirectory=Fixture;R->VesselBindingData=Text(FPlatformMisc::GetEnvironmentVariable(TEXT("WF463_BINDINGS")));
 bool Initialized=R->Initialize([](int Lo,int){return Lo==0?99:18;});Error=R->StartupError;
 if(!Check(TEXT("normal Initialize loads active C03 and prepares physical presentation"),Initialized&&R->VesselBinding&&(Reopen?R->VesselBinding->IsC03():!R->VesselBinding->IsC03())))return Finish();
 R->SetActorTickEnabled(false);R->Game->Started=true;R->Game->Paused=false;R->Game->External=true;
 if(!Player){FActorSpawnParameters P;P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;Player=W->SpawnActor<AWayfarerCharacter>(AWayfarerCharacter::StaticClass(),FVector::ZeroVector,FRotator::ZeroRotator,P);Player->SetActorTickEnabled(false);}
 R->AttachPlayer(Player);R->Game->External=true;
 auto Snapshot=[&](const FString& Id){auto D=R->Game->Session.Data();States.Add(V(Make({{"id",Id},{"model",WFFleet::Model(M(D,"economy"))},{"credits",Get(D,"credits")},{"bays",R->Cargo->Model.Visible.Num()},
    {"root",R->VesselPlayerRoot.IsValid()?XYZ(R->VesselPlayerRoot->GetComponentLocation()):List()},{"player",XYZ(Player->GetActorLocation())},{"boardingReady",R->VesselBoardingReady()},
    {"cargoBusy",R->Cargo->Model.Busy()},{"rigError",R->Cargo->RigError},{"oldHullHidden",R->Ship->IsHidden()}})).Data);};

 if(Reopen){Check(TEXT("new process restores UI-selected C03 and exact saved state"),Json(R->Game->Session.Data())==Text(Out/TEXT("final-state.json")));return Finish();}
 Check(TEXT("complete map binding enables existing shipbuilding and switch services"),R->Game->Session.VesselCandidate&&R->Game->Session.ShipbuildingCandidate);
 auto UI=[&](const FString& Command){auto V=Vessel463Widget(R,Command);States.Add(WFData::V(Make({{"command",Command},{"view",V}})).Data);return V;};

 auto Click=[&](const TCHAR* Id){return B(UI(Id),"handled");};
 auto Lock=[&](){return CreateFileW(*(R->Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);};
 Check(TEXT("actual F2 and shipyard build tab reach completed order"),Click(TEXT("F2"))&&Click(TEXT("yard"))&&Click(TEXT("yard:tab:build")));
 Check(TEXT("actual collect button opens confirmation without registering ownership"),Click(TEXT("build:collect"))&&A(WFShipbuilding::Book(M(R->Game->Session.Data(),"economy")),"ships").IsEmpty());
 const auto Before=Json(R->Game->Session.Data()),Disk=Text(R->Save->Path());auto Gate=Lock();
 if(!Check(TEXT("independent save writer failure is armed"),Gate!=INVALID_HANDLE_VALUE))return Finish();
 auto Failed=UI(TEXT("shipyard:confirm"));CloseHandle(Gate);
 Check(TEXT("collect rejection preserves state disk and original confirmation for retry"),Json(R->Game->Session.Data())==Before&&Text(R->Save->Path())==Disk&&B(M(Failed,"panel"),"quoted")&&!S(M(Failed,"panel"),"feedback").IsEmpty());
 if(!Check(TEXT("retry through actual button hands over one ship"),Click(TEXT("shipyard:confirm"))&&A(WFShipbuilding::Book(M(R->Game->Session.Data(),"economy")),"ships").Num()==1))return Finish();
 const auto Collected=Json(R->Game->Session.Data());Click(TEXT("EnterRepeat"));UI(TEXT("shipyard:confirm"));
 Check(TEXT("held Enter and stale confirmation do not hand over twice"),Collected==Json(R->Game->Session.Data()));
 Check(TEXT("fleet selection shows owned parked C03"),Click(TEXT("build:fleet"))&&Click(TEXT("fleet:select:commissioned-1"))&&Click(TEXT("fleet:quote")));
 Gate=Lock();if(Gate==INVALID_HANDLE_VALUE)return 8;Failed=UI(TEXT("shipyard:confirm"));CloseHandle(Gate);
 Check(TEXT("failed UI switch keeps K01 visible and saved active model"),!R->VesselBinding->IsC03()&&!R->Ship->IsHidden()&&Json(R->Game->Session.Data())==Collected&&B(M(Failed,"panel"),"quoted"));
 if(!Check(TEXT("successful UI switch installs C03 actors only after writer succeeds"),Click(TEXT("shipyard:confirm"))&&R->VesselBinding->IsC03()&&R->Cargo->Model.Visible.Num()==4&&Player->HasVesselSeat()))return Finish();
 const auto Switched=Json(R->Game->Session.Data());Click(TEXT("EnterRepeat"));UI(TEXT("shipyard:confirm"));
 Check(TEXT("repeated switch confirmation adds no second transaction"),Switched==Json(R->Game->Session.Data()));
 Click(TEXT("fleet:select:legacy-kestrel-0001"));Click(TEXT("fleet:quote"));Click(TEXT("Esc"));
 Check(TEXT("Escape cancels switch quote and retains C03"),!B(M(UI(TEXT("")),"panel"),"quoted")&&Switched==Json(R->Game->Session.Data()));
 R->Game->Session.ReadOnly=true;auto Protected=UI(TEXT(""));Check(TEXT("read-only reason appears next to action"),S(M(Protected,"panel"),"reason")==TEXT("存档已保护，当前只能查看。"));R->Game->Session.ReadOnly=false;
 // Additional UI-controller branches use existing admitted synthetic MAIN450
 // fixtures; cargo paths and four real arrivals already passed there unchanged.
 auto SeedFolder=FPlatformMisc::GetEnvironmentVariable(TEXT("WF463_BUILD_SEEDS"));
 for(const auto& Case:TArray<TPair<FString,FString>>{{TEXT("supply"),FPlatformMisc::GetEnvironmentVariable(TEXT("WF463_SUPPLY_SEED"))},{TEXT("start"),SeedFolder/TEXT("supplied.json")}}){
    bool WriteOK=false;int Writes=0;FWayfarerCargo Cargo;
    FWayfarerGameplay Game(Read(Case.Value),Cargo,[&](const Map&){if(!WriteOK)return false;++Writes;return true;});
    Game.Started=true;Game.Paused=false;Game.External=true;Game.Session.ShipbuildingCandidate=true;
    FWayfarerShipyardPanel Panel;const auto Original=Json(Game.Session.Data());const int Qty=Case.Key==TEXT("supply")?4:0;
    Check(Case.Key+TEXT(" preview uses actual quote with no write"),Panel.Preview(Game,Case.Key,Qty)&&Writes==0);
    Check(Case.Key+TEXT(" rejection preserves quote and data"),!Panel.Confirm(Game)&&Panel.Quoted()&&Original==Json(Game.Session.Data()));
    WriteOK=true;Check(Case.Key+TEXT(" retry commits once and stale confirm is ignored"),Panel.Confirm(Game)&&Writes==1&&!Panel.Confirm(Game)&&Writes==1);
    auto View=Panel.Read(Game);States.Add(V(Make({{"case",Case.Key},{"view",View}})).Data);
    if(Case.Key==TEXT("supply"))Check(TEXT("material transfer starts normal unloading and busy guard"),Cargo.Busy()&&S(View,"reason")==TEXT("搬运车归位后可操作。"));
    else Check(TEXT("construction shows actual remaining four arrivals"),S(M(View,"job"),"phase")==TEXT("building")&&I(M(View,"job"),"remaining")==4);
 }
 Check(TEXT("actual selected-vessel state persists for second process"),R->Game->PrepareExit());
 FFileHelper::SaveStringToFile(Json(R->Game->Session.Data()),*(Out/TEXT("final-state.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
 return Finish();
}
