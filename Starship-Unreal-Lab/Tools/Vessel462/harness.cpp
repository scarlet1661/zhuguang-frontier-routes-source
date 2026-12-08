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
 const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF462_OUT")),Fixture=FPlatformMisc::GetEnvironmentVariable(TEXT("WF462_FIXTURE"));
 const bool Reopen=FPlatformMisc::GetEnvironmentVariable(TEXT("WF462_PHASE"))==TEXT("reopen");
 bool Passed=true;List Checks,States;FString Error;
 auto Check=[&](const FString& Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",Name},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("VESSEL462 %s %s"),*Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
 auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN462"},{"passed",Passed},{"checks",Checks},{"states",States},{"error",Error},{"gpuVerified",false},{"scope","Normal map and Runtime::Initialize; independent fixture, no OS input or widget pixels."}})),*(Out/(Reopen?TEXT("reopen.json"):TEXT("native.json"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
 if(!Reopen){
    IFileManager::Get().MakeDirectory(*Fixture,true);auto Save=FWayfarerSaveStore::Fixture(Fixture);
    if(!Save)return 3;Save->Load();if(!Save->Persist(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF462_SEED")))))return 4;
 }
 TGuardValue<bool> StandaloneClient(GIsClient,true);UWorld* Previous=GWorld;
 auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
 ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
 if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error))return Finish();
 auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;AWayfarerCharacter* Player=nullptr;
 for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto A=Cast<AWayfarerGameRuntime>(*I))R=A;if(auto A=Cast<AWayfarerCharacter>(*I))Player=A;}
 if(!Check(TEXT("full normal map contains runtime ship world and bindings"),R!=nullptr))return Finish();
 R->FixtureDirectory=Fixture;R->VesselBindingData=Text(FPlatformMisc::GetEnvironmentVariable(TEXT("WF462_BINDINGS")));
 bool Initialized=R->Initialize([](int Lo,int){return Lo==0?99:18;});Error=R->StartupError;
 if(!Check(TEXT("normal Initialize loads active C03 and prepares physical presentation"),Initialized&&R->VesselBinding&&R->VesselBinding->IsC03()))return Finish();
 R->SetActorTickEnabled(false);R->Game->Started=true;R->Game->Paused=false;R->Game->External=true;R->Game->Session.VesselCandidate=true;
 if(!Player){FActorSpawnParameters P;P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;Player=W->SpawnActor<AWayfarerCharacter>(AWayfarerCharacter::StaticClass(),FVector::ZeroVector,FRotator::ZeroRotator,P);Player->SetActorTickEnabled(false);}
 R->AttachPlayer(Player);R->Game->External=true;
 auto Snapshot=[&](const FString& Id){auto D=R->Game->Session.Data();States.Add(V(Make({{"id",Id},{"model",WFFleet::Model(M(D,"economy"))},{"credits",Get(D,"credits")},{"bays",R->Cargo->Model.Visible.Num()},
    {"root",R->VesselPlayerRoot.IsValid()?XYZ(R->VesselPlayerRoot->GetComponentLocation()):List()},{"player",XYZ(Player->GetActorLocation())},{"boardingReady",R->VesselBoardingReady()},
    {"cargoBusy",R->Cargo->Model.Busy()},{"rigError",R->Cargo->RigError},{"oldHullHidden",R->Ship->IsHidden()}})).Data);};
 Snapshot(TEXT("loaded-c03"));
 Check(TEXT("C03 owns four physical 8U bays, mounted instruments and seat root"),R->Cargo->Model.UsesCustomRig()&&R->Cargo->Model.Visible.Num()==4&&R->Cargo->Model.SlotCapacity(3)==8&&Player->HasVesselSeat()&&R->VesselBoardingReady());
 Check(TEXT("old K01 hull hidden and inactive; normal map remains standalone"),R->Ship->IsHidden()&&!R->Ship->GetActorEnableCollision()&&!W->GetNetDriver());
 const FString Initial=Json(R->Game->Session.Data());
 if(Reopen){Check(TEXT("new process restores exact C03 state without new writes"),Initial==Text(Out/TEXT("final-state.json")));return Finish();}
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF462_FLIGHT_ONLY"))==TEXT("1")){
    R->Game->EngineerCommand(TEXT("hire"));R->Simulate(.1f);
    auto FlightWorker=R->Engineer.Get();
    if(!Check(TEXT("employed robot joins the normal C03 runtime"),FlightWorker&&FlightWorker->HasEngineerRobot()))return Finish();
    const FVector CrewLocal=FlightWorker->Feet()-R->VesselPlayerRoot->GetComponentLocation();
    const FVector PlayerLocal=Player->GetActorLocation()-R->VesselPlayerRoot->GetComponentLocation();
    if(!Check(TEXT("normal destination command selects agricultural surface port"),R->Game->ChooseDestination(TEXT("agri_surface")))){Error=R->Game->Message;return Finish();}
    if(!Check(TEXT("normal navigation command departs in C03"),R->Game->Travel())){Error=R->Game->Message;return Finish();}
    int Frames=0;bool Quantum=false,Stowed=false,PausedOnce=false;FString PreviousPhase;
    while(R->Game->Flight.State.Dock!=TEXT("agri_surface")&&Frames++<20000){
        R->Simulate(.1f);
        const auto& F=R->Game->Flight;const FString Phase=F.State.StellarTransfer?TEXT("stellar"):F.Leg;
        if(PreviousPhase!=Phase){States.Add(V(Make({{"id","flight-phase"},{"phase",Phase},{"frame",Frames},{"root",XYZ(R->VesselPlayerRoot->GetComponentLocation())},{"stop",F.StopReason},{"message",R->Game->Message}})).Data);PreviousPhase=Phase;}
        Stowed|=R->VesselStowed();Quantum|=bool(F.State.StellarTransfer);
        if(Quantum&&!PausedOnce){
            R->Game->Pause();const auto T=R->VesselPlayerRoot->GetComponentTransform();R->Simulate(.1f);
            Check(TEXT("pause retains C03 physical reference"),T.Equals(R->VesselPlayerRoot->GetComponentTransform()));R->Game->Resume();PausedOnce=true;
        }
        if(F.SaveFailed||R->Game->ExitSaveFailed){Error=R->Game->Message;break;}
    }
    Error=R->Game->Flight.StopReason;Snapshot(TEXT("surface-arrival"));
    if(!Check(TEXT("C03 closes boarding ramp and reaches surface port through quantum"),Stowed&&Quantum&&R->Game->Flight.State.Dock==TEXT("agri_surface")))return Finish();
    for(int I=0;I<200&&!R->VesselBoardingReady();I++)R->Simulate(.1f);
    const double Floor=R->Stations->VesselFloor(TEXT("agri_surface"));
    States.Add(V(Make({{"id","surface-ground"},{"floorCm",Floor},{"gearDatumCm",R->VesselPlayerRoot->GetComponentLocation().Z-260},{"boardingReady",R->VesselBoardingReady()}})).Data);
    Check(TEXT("surface landing datum and cargo ground preserve two-centimetre clearance"),FMath::Abs(R->VesselPlayerRoot->GetComponentLocation().Z-260-Floor-2)<.02&&R->VesselBoardingReady());
    Check(TEXT("port reference change preserves player and same robot cabin positions"),FlightWorker==R->Engineer.Get()&&FlightWorker->HasEngineerRobot()&&!FlightWorker->RobotPose().InvalidMotion&&
        (FlightWorker->Feet()-R->VesselPlayerRoot->GetComponentLocation()).Equals(CrewLocal,.26)&&
        (Player->GetActorLocation()-R->VesselPlayerRoot->GetComponentLocation()).Equals(PlayerLocal,.01));
    Check(TEXT("surface arrival persists for independent process reopen"),R->Game->PrepareExit());
    FFileHelper::SaveStringToFile(Json(R->Game->Session.Data()),*(Out/TEXT("final-state.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Finish();
 }
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF462_ROBOT_ONLY"))==TEXT("1")){
    auto Worker=R->SpawnEngineer();Error=R->EngineerSpawnFailure;
    if(Worker)States.Add(V(Make({{"id","robot"},{"feet",XYZ(Worker->Feet())},{"reason",Worker->RobotBlockReason}})).Data);
    // Frozen c3_layout.py robot_home_pad: DECK .. DECK+.02m. Its
    // real top is -28cm, not the -30cm marker; tyre clearance is .08cm.
    Check(TEXT("C03 robot spawns on two-centimetre home pad with berth offset"),Worker&&Worker->HasEngineerRobot()&&FVector::Dist2D(Worker->Feet(),FVector(230,-290,70.58))<.01&&FMath::Abs(Worker->Feet().Z-70.58)<.01);
    if(Worker)Worker->Destroy();return Finish();
 }
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF462_LOCAL_ONLY"))==TEXT("1")){
    auto Worker=R->SpawnEngineer();
    Check(TEXT("C03 robot spawns at accepted home with actual berth offset"),Worker&&FVector::Dist2D(Worker->Feet(),FVector(230,-290,68.5))<.3&&FMath::Abs(Worker->Feet().Z-68.5)<1);
    if(Worker)Worker->Destroy();
    const auto BuyLocal=R->Game->Session.Quote(TEXT("water"),1,true);
    if(!Check(TEXT("local frame probe uses real loading transaction"),B(BuyLocal,"ok")&&R->Game->Trade(BuyLocal)))return Finish();
    R->Game->External=false;R->Game->Feet=FVector3f(2,.685,1.6);
    auto& Model=R->Cargo->Model;int FramesLocal=0;
    while(Model.Busy()&&Model.RoverPosition.Y<-.5f&&FramesLocal++<6000)R->Simulate(1.f/60.f);
    if(!Check(TEXT("rover reaches raised ship deck for height boundary probe"),Model.Busy()&&Model.RoverPosition.Y>-.5f))return Finish();
    // Feet on the ground directly below the raised rover: body top is below deck.
    const FVector3f LocalFeet(Model.RoverPosition.X,-2.6f,Model.RoverPosition.Z);
    const auto World=R->VesselPlayerRoot->GetComponentTransform().TransformPosition(FVector(LocalFeet.Z,LocalFeet.X,LocalFeet.Y)*100);
    R->Game->Feet=FVector3f(World.Y,World.Z,World.X)*.01f;
    auto Old=Model;Old.Tick(1.f/60.f,true,&R->Game->Feet);
    const auto RetainedFeet=R->Game->Feet;R->Simulate(1.f/60.f);
    Check(TEXT("old world frame falsely blocks lower floor, corrected local frame advances"),Old.Waiting&&!Model.Waiting&&R->Game->Feet==RetainedFeet);
    const auto Direct=R->VesselPlayerRoot->GetComponentTransform().TransformPosition(FVector(Model.RoverPosition.Z,Model.RoverPosition.X,Model.RoverPosition.Y)*100);
    R->Game->Feet=FVector3f(Direct.Y,Direct.Z,Direct.X)*.01f;const auto Held=Model.RoverPosition;
    R->Simulate(1.f/60.f);Check(TEXT("player in the real route freezes actual rover"),Model.Waiting&&Model.RoverPosition.Equals(Held));
    R->Game->Feet=FVector3f(2,.685,1.6);R->Simulate(.1f);Check(TEXT("clear route resumes without rebasing player world feet"),!Model.Waiting&&R->Game->Feet.Equals(FVector3f(2,.685,1.6)));
    Snapshot(TEXT("local-frame-probes"));return Finish();
 }
 const auto Quote=R->Game->Session.VesselQuote(TEXT("legacy-kestrel-0001"));
 const FString Disk=Text(R->Save->Path());
 // Real writer failure at the atomic temporary path, confined to this fixture.
 HANDLE Lock=CreateFileW(*(R->Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
 if(!Check(TEXT("independent fixture writer lock acquired"),Lock!=INVALID_HANDLE_VALUE))return Finish();
 const bool Refused=!R->Game->SwitchVessel(Quote);
 Check(TEXT("refused write preserves current actor cargo wallet and disk"),Refused&&R->VesselBinding->IsC03()&&Json(R->Game->Session.Data())==Initial&&Text(R->Save->Path())==Disk);
 CloseHandle(Lock);
 if(!Check(TEXT("retry switches physical ship to K01 exactly once"),R->Game->SwitchVessel(Quote)&&!R->VesselBinding->IsC03()&&R->Cargo->Model.Visible.Num()==5&&!Player->HasVesselSeat()&&!R->Ship->IsHidden()))return Finish();
 Snapshot(TEXT("k01"));const auto Once=Json(R->Game->Session.Data());
 Check(TEXT("duplicate switch does not recreate presentation or commit twice"),!R->Game->SwitchVessel(Quote)&&Json(R->Game->Session.Data())==Once);
 if(!Check(TEXT("switch back prepares C03 before committing"),R->Game->SwitchVessel(R->Game->Session.VesselQuote(TEXT("commissioned-1")))&&R->VesselBinding->IsC03()))return Finish();
 Snapshot(TEXT("c03-again"));
 const auto Buy=R->Game->Session.Quote(TEXT("water"),1,true);
 if(!Check(TEXT("normal transaction starts actual C03 loading"),B(Buy,"ok")&&R->Game->Trade(Buy)&&R->Cargo->Model.Busy()))return Finish();
 R->Game->External=false;int Frames=0;
 while(R->Cargo->Model.Busy()&&Frames++<18000&&R->Cargo->RigError.IsEmpty())R->Simulate(1.f/60.f);
 Snapshot(TEXT("loaded-water"));
 if(!Check(TEXT("normal Runtime Simulate finishes C03 lift rover and return"),!R->Cargo->Model.Busy()&&R->Cargo->RigError.IsEmpty()&&WFEconomy::Units(M(R->Game->Session.Data(),"economy"))==1))return Finish();
 Check(TEXT("loaded vessel cannot switch away"),!B(R->Game->Session.VesselQuote(TEXT("legacy-kestrel-0001")),"ok"));
 Check(TEXT("same real source state persisted for process reopen"),R->Game->PrepareExit());
 FFileHelper::SaveStringToFile(Json(R->Game->Session.Data()),*(Out/TEXT("final-state.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
 return Finish();
}
