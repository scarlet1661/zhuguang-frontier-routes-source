#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerGameRuntime.h"
#include "WayfarerVesselBinding.h"
#include "WayfarerCharacter.h"
#include "WayfarerEngineerPawn.h"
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
namespace { FString Read523(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return T;} List XYZ523(FVector P){return Array({P.X,P.Y,P.Z});} }
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString&)
{
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF523_FIXED"))!=TEXT("C03-contact")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
 const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF523_OUT")),Fixture=FPlatformMisc::GetEnvironmentVariable(TEXT("WF523_FIXTURE"));
 const FString Station=FPlatformMisc::GetEnvironmentVariable(TEXT("WF523_STATION"));if(Station!=TEXT("engineering")&&Station!=TEXT("pump"))return 2;
 bool Passed=true;List Checks,Observations;FString Error;
 auto Check=[&](const TCHAR* N,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",FString(N)},{"passed",OK}})).Data);return OK;};
 auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"passed",Passed},{"checks",Checks},{"observations",Observations},{"error",Error},{"gpuVerified",false},{"installed",false},{"personalSaveAccessed",false},{"scope","Real current C03 mover/ground/bones; fixed-delta direct presentation driver, no campaign dispatch or complete arm mesh sweep claim."}})),*(Out/TEXT("contact.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
 IFileManager::Get().MakeDirectory(*Fixture,true);auto Save=FWayfarerSaveStore::Fixture(Fixture);if(!Save)return 3;Save->Load();
 if(!Save->Persist(Parse(Read523(FPlatformMisc::GetEnvironmentVariable(TEXT("WF523_SEED"))))))return 4;
 TGuardValue<bool> Client(GIsClient,true);UWorld* Previous=GWorld;
 auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
 ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
 if(!Check(TEXT("normal map loaded"),GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error)))return Finish();
 auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;AWayfarerCharacter* Player=nullptr;
 for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto A=Cast<AWayfarerGameRuntime>(*I))R=A;if(auto A=Cast<AWayfarerCharacter>(*I))Player=A;}
 if(!Check(TEXT("normal map runtime"),R!=nullptr))return Finish();
 R->FixtureDirectory=Fixture;
 if(!Check(TEXT("current C03 bindings initialize"),R->Initialize([](int Lo,int){return Lo==0?99:18;})&&R->VesselBinding->IsC03())){Error=R->StartupError;return Finish();}
 auto& G=*R->Game;G.Started=true;G.Paused=false;G.External=true;G.ClosePanel();
 if(!Player){FActorSpawnParameters S;S.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;Player=W->SpawnActor<AWayfarerCharacter>(AWayfarerCharacter::StaticClass(),FVector::ZeroVector,FRotator::ZeroRotator,S);}
 Player->SetActorTickEnabled(false);Player->GetCharacterMovement()->SetComponentTickEnabled(false);R->AttachPlayer(Player);Player->SetExternal(true);
 const FString Initial=Json(G.Session.Data()),Disk=Read523(R->Save->Path());
 FVector Feet,Contact;double Yaw=0;
 if(!Check(TEXT("station supplied by current vessel"),R->VesselBinding->ServiceStation(Station,Feet,Contact,Yaw)))return Finish();
 auto Worker=R->SpawnEngineer();if(!Check(TEXT("accepted robot spawned"),Worker&&Worker->HasEngineerRobot())){Error=R->EngineerSpawnFailure;return Finish();}
 auto Advance=[&](bool Returning,bool Authorized){return Station==TEXT("engineering")?Worker->AdvanceToDriveConsole(.05f,Returning,Authorized):Worker->AdvanceAtService(.05f,Feet,Contact,Yaw,Returning,Authorized);};
 auto Tip=[&](){auto* C=Worker->RobotBody.Get();auto* M=Cast<USkeletalMesh>(C->GetSkinnedAsset());const auto& S=M->GetRefSkeleton();int I=S.FindBoneIndex(TEXT("arm_tool"));FTransform Rest=S.GetRefBonePose()[I];while((I=S.GetParentIndex(I))!=INDEX_NONE)Rest=Rest*S.GetRefBonePose()[I];
   return C->GetComponentTransform().TransformPosition(C->GetBoneTransformByName(TEXT("arm_tool"),EBoneSpaces::ComponentSpace).TransformPosition(Rest.InverseTransformPosition(FVector(2.4763141,21.4750004,115.))));};
 auto Sample=[&](const TCHAR* Id){const FVector P=Tip();Observations.Add(V(Make({{"id",FString(Id)},{"feetShip",XYZ523(R->VesselBinding->LocalPoint(Worker->Feet()))},{"tipShip",XYZ523(R->VesselBinding->LocalPoint(P))},{"contactShip",XYZ523(R->VesselBinding->LocalPoint(Contact))},{"tipErrorCm",FVector::Distance(P,Contact)},{"groundTransform",Worker->RobotGroundTransform().ToString()},{"componentTransform",Worker->RobotBody->GetComponentTransform().ToString()},{"work",Worker->WorkPose().Work},{"observe",Worker->WorkPose().Observe},{"blocked",Worker->Blocked},{"blockReason",Worker->RobotBlockReason}})).Data);};
 bool Ready=false;int Frames=0;
 while(!Ready&&Frames++<3000)Ready=Advance(false,false);
 Sample(TEXT("awaiting"));if(!Check(TEXT("real swept path reaches station"),Ready))return Finish();
 for(int I=0;I<100&&Worker->WorkPose().Work<1.;++I){Advance(false,true);if(I%10==0)Sample(TEXT("extending"));}
 Sample(TEXT("contact"));if(!Check(TEXT("native tool reaches declared contact within 0.5 cm"),Worker->WorkPose().Work>=1.&&FVector::Distance(Tip(),Contact)<=.5))return Finish();
 const auto Held=Tip();const double HeldWork=Worker->WorkPose().Work;G.Paused=true;
 for(int I=0;I<3;++I)Advance(false,true);
 Check(TEXT("pause holds the native contact pose"),Tip().Equals(Held,.001)&&Worker->WorkPose().Work==HeldWork);G.Paused=false;
 bool Returned=false;Frames=0;
 while(!Returned&&Frames++<3000){Advance(true,false);Returned=!Worker->WorkPose().Active&&Worker->AtGoal()&&FVector::Dist2D(Worker->Feet(),Worker->StandbyFeet())<5;}
 Sample(TEXT("returned"));Check(TEXT("retract then return on real mover"),Returned);
 Check(TEXT("presentation probe leaves session and synthetic disk unchanged"),Initial==Json(G.Session.Data())&&Disk==Read523(R->Save->Path()));
 return Finish();
}
