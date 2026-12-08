#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerGameRuntime.h"
#include "WayfarerVesselBinding.h"
#include "WayfarerCharacter.h"
#include "WayfarerEngineerPawn.h"
#include "WayfarerCargoPresentation.h"
#include "WayfarerColdChain.h"
#include "WayfarerRepair.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/GameInstance.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/ScopeExit.h"
using namespace WFData;
namespace { FString Read524(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return T;} List XYZ524(FVector P){return Array({P.X,P.Y,P.Z});} }
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString&)
{
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF524_FIXED"))!=TEXT("C03-pump-job")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
 const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF524_OUT")),Fixture=FPlatformMisc::GetEnvironmentVariable(TEXT("WF524_FIXTURE"));
 const FString Station=FPlatformMisc::GetEnvironmentVariable(TEXT("WF524_STATION"));if(Station!=TEXT("engineering")&&Station!=TEXT("pump"))return 2;
 bool Passed=true;List Checks,Observations;FString Error;
 auto Check=[&](const TCHAR* N,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",FString(N)},{"passed",OK}})).Data);return OK;};
 auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"passed",Passed},{"checks",Checks},{"observations",Observations},{"error",Error},{"gpuVerified",false},{"installed",false},{"personalSaveAccessed",false},{"scope","Actual cold-chain job at current C03 pump; fixed-delta native mover and bones, no GPU/full arm mesh sweep claim."}})),*(Out/TEXT("contact.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
 IFileManager::Get().MakeDirectory(*Fixture,true);auto Save=FWayfarerSaveStore::Fixture(Fixture);if(!Save)return 3;Save->Load();
 if(!Save->Persist(Parse(Read524(FPlatformMisc::GetEnvironmentVariable(TEXT("WF524_SEED"))))))return 4;
 TGuardValue<bool> Client(GIsClient,true);UWorld* Previous=GWorld;
 auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
 ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
 if(!Check(TEXT("normal map loaded"),GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error)))return Finish();
 auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;AWayfarerCharacter* Player=nullptr;
 for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto A=Cast<AWayfarerGameRuntime>(*I))R=A;if(auto A=Cast<AWayfarerCharacter>(*I))Player=A;}
 if(!Check(TEXT("normal map runtime"),R!=nullptr))return Finish();
 R->FixtureDirectory=Fixture;
 if(!Check(TEXT("current C03 bindings initialize"),R->Initialize([](int Lo,int){return Lo==0?99:18;})&&R->VesselBinding->IsC03())){Error=R->StartupError;return Finish();}
 R->Game->Started=true;R->Game->Paused=false;R->Game->External=true;R->Game->ClosePanel();
 if(!Player){FActorSpawnParameters S;S.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;Player=W->SpawnActor<AWayfarerCharacter>(AWayfarerCharacter::StaticClass(),FVector::ZeroVector,FRotator::ZeroRotator,S);}
 Player->SetActorTickEnabled(false);Player->GetCharacterMovement()->SetComponentTickEnabled(false);R->AttachPlayer(Player);Player->SetExternal(true);
 auto& Setup=*R->Game;auto& Session=Setup.Session;
 if(!Check(TEXT("synthetic preparation hires and buys one real pump core"),Session.HireEngineer().Ok&&Session.ConfigureEngineer(true,true,120).Ok&&Session.BuyPumpCore(Session.PumpCoreQuote()).Ok))return Finish();
 if(!Check(TEXT("real cold contract accepted and loaded"),Session.SelectOrder(TEXT("medical")).Ok&&Session.Act(TEXT("accept")).Ok&&Session.Act(TEXT("load")).Ok))return Finish();
 auto Flight=FWayfarerSession::FlightFrom(Session.Data());Flight.Dock.Empty();
 if(!Check(TEXT("independent departure persisted"),Session.SaveFlight(FWayfarerSession::FlightData(Flight))))return Finish();Setup.RefreshFlight();Session.AdvanceVoyage(20);
 if(!Check(TEXT("real pump fault"),WFCold::Broken(Session.Data())&&S(M(Session.Data(),"voyage"),"event")==TEXT("pump")))return Finish();
 // Previously accepted short steps only prepare the changed pump branch. This
 // supplied-attendance setup is not claimed as a physical full-repair playthrough.
 for(int I=0;I<4;++I)if(!Check(TEXT("prepare diagnosed isolated circuit"),Session.AdvanceEngineer(1,{TEXT("engineering"),true,false}).Ok))return Finish();
 if(!Check(TEXT("issue one bought core through existing job"),Session.AdvanceEngineer(1,{TEXT("equipment"),true,false}).Ok&&B(Session.Data(),"spare")&&WFEngineer::Target(Session.Data())==TEXT("pump")))return Finish();
 if(!Check(TEXT("withhold permission for presentation wait"),Session.ConfigureEngineer(true,false,120,false).Ok))return Finish();
 const auto Prepared=Clone(Session.Data());FFileHelper::SaveStringToFile(Json(Prepared),*(Out/TEXT("pump-start.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
 FVector Feet,Contact;double Yaw=0;
 if(!Check(TEXT("current pump station"),R->VesselBinding->ServiceStation(TEXT("pump"),Feet,Contact,Yaw)))return Finish();
 for(bool Takeover:{false,true}){
  if(R->Engineer){R->Engineer->Destroy();R->Engineer=nullptr;}
  if(!Check(TEXT("fresh isolated branch persisted"),R->Save->Persist(Clone(Prepared))))return Finish();
  R->Game=MakeUnique<FWayfarerGameplay>(R->Save->Load(),R->Cargo->Model,[&](const Map& D){return R->Save->Persist(D);},[](int Lo,int){return Lo==0?99:18;});
  auto& G=*R->Game;G.Resume();G.External=true;G.ClosePanel();
  auto Data=[&](){return G.Session.Data();};auto Job=[&](){return M(M(Data(),"engineer"),"job");};
  auto Tick=[&](){R->UpdateEngineer(.05f);};
  int Frames=0;while(Frames++<4000){Tick();if(R->Engineer&&R->Engineer->Attendance.AtStation&&S(Job(),"phase")==TEXT("permission"))break;}
  auto Worker=R->Engineer;
  if(!Check(TEXT("actual mover reaches pump and waits without extending"),Worker&&Worker->Attendance.Station==TEXT("pump")&&Worker->Attendance.AtStation&&Worker->WorkPose().Work==0&&S(Job(),"phase")==TEXT("permission")))return Finish();
  const auto Waiting=Json(Data());for(int I=0;I<40;++I)Tick();
  if(!Check(TEXT("permission wait does not consume or progress"),Json(Data())==Waiting&&Worker->WorkPose().Work==0))return Finish();
  if(!Check(TEXT("existing authorization commits"),G.Session.ConfigureEngineer(true,true,120,false).Ok))return Finish();
  bool Paused=false,ContactReached=false;Frames=0;double MaxWork=0,TipError=-1;int WorkingTicks=0;
  auto Tip=[&](){auto* C=Worker->RobotBody.Get();auto* M=Cast<USkeletalMesh>(C->GetSkinnedAsset());const auto& Skeleton=M->GetRefSkeleton();int I=Skeleton.FindBoneIndex(TEXT("arm_tool"));FTransform Rest=Skeleton.GetRefBonePose()[I];while((I=Skeleton.GetParentIndex(I))!=INDEX_NONE)Rest=Rest*Skeleton.GetRefBonePose()[I];return C->GetComponentTransform().TransformPosition(C->GetBoneTransformByName(TEXT("arm_tool"),EBoneSpaces::ComponentSpace).TransformPosition(Rest.InverseTransformPosition(FVector(2.4763141,21.4750004,115.))));};
  while(Frames++<1000){
   const double Prior=N(Job(),"progress");Tick();MaxWork=FMath::Max(MaxWork,Worker->WorkPose().Work);
   if(N(Job(),"progress")>Prior||I(M(Data(),"voyage"),"step")==3)++WorkingTicks;
   if(!Paused&&Worker->WorkPose().Work>.25){
    const auto Frozen=Json(Data());const auto Point=Tip();const auto Pose=Worker->WorkPose().Work;
    G.Paused=true;for(int I=0;I<20;++I)Tick();G.Paused=false;
    if(!Check(TEXT("pause freezes real job and arm pose"),Json(Data())==Frozen&&Tip().Equals(Point,.001)&&Worker->WorkPose().Work==Pose))return Finish();Paused=true;
    if(Takeover){
     if(!Check(TEXT("player replacement takes ownership once"),G.Session.Act(TEXT("replace")).Ok&&B(Job(),"held")&&I(M(Data(),"voyage"),"step")==3))return Finish();
     const auto Taken=Json(Data());const auto Position=Worker->GetActorLocation();
     while(Worker->WorkPose().Active&&Frames++<1000){Tick();if(!Check(TEXT("retract in place before walking"),Worker->GetActorLocation().Equals(Position,.001)))return Finish();}
     if(!Check(TEXT("takeover retracts without another job commit"),!Worker->WorkPose().Active&&Json(Data())==Taken))return Finish();
     break;
    }
   }
   if(!ContactReached&&Worker->WorkPose().Work>=1.){ContactReached=true;TipError=FVector::Dist(Tip(),Contact);}
   if(I(M(Data(),"voyage"),"step")==3)break;
  }
  if(!Takeover){
   if(!Check(TEXT("actual four-second replacement reaches accepted contact"),ContactReached&&TipError<=.5&&WorkingTicks==4&&WFRepair::Duration(TEXT("replace"))==4&&I(M(Data(),"voyage"),"step")==3&&!B(Data(),"spare")))return Finish();
   const auto Position=Worker->GetActorLocation();Frames=0;while(Worker->WorkPose().Active&&Frames++<120){Tick();if(!Worker->GetActorLocation().Equals(Position,.001))return Check(TEXT("completed arm must retract before walking"),false),Finish();}
   if(!Check(TEXT("completion releases physical pose"),!Worker->WorkPose().Active))return Finish();
   int InstallEntries=0;for(auto Entry:A(M(Data(),"economy"),"ledger"))if(S(Entry->AsObject(),"kind")==TEXT("pump_install"))++InstallEntries;
   if(!Check(TEXT("save remains valid with one pump installation"),G.Session.IsValid()&&InstallEntries==1))return Finish();
   FFileHelper::SaveStringToFile(Json(Data()),*(Out/TEXT("pump-completed.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
  }
  Observations.Add(V(Make({{"case",Takeover?"player_takeover":"engineer_completes"},{"maxWork",MaxWork},{"tipErrorCm",TipError},{"committedWorkingTicks",WorkingTicks},{"paused",Paused},{"final",Clone(Data())}})).Data);
 }
 return Finish();
}
