#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerGameRuntime.h"
#include "WayfarerVesselBinding.h"
#include "WayfarerWorld.h"
#include "WayfarerMechanisms.h"
#include "WayfarerCabinPresentation.h"
#include "WayfarerCharacter.h"
#include "WayfarerEngineerPawn.h"
#include "WayfarerFleet.h"
#include "Camera/CameraComponent.h"
#include "WayfarerDriveDamage.h"
#include "WayfarerView.h"
#include "WayfarerEconomy.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include <windows.h>
#include "Windows/HideWindowsPlatformTypes.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/CapsuleComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/ScopeExit.h"
#include "HAL/FileManager.h"
using namespace WFData;
namespace {
FString Text(const FString& P){FString S;FFileHelper::LoadFileToString(S,*P);return S;}
List XYZ(FVector P){return Array({P.X,P.Y,P.Z});}
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PROCESSING268_FIXED"))!=TEXT("MAIN268")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
 const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF464_OUT")),Fixture=FPlatformMisc::GetEnvironmentVariable(TEXT("WF464_FIXTURE"));
 bool Passed=true;List Checks,States;FString Error;
 auto Check=[&](const FString& Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",Name},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("SERVICE464 %s %s"),*Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
 auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN464"},{"passed",Passed},{"checks",Checks},{"states",States},{"error",Error},{"gpuVerified",false},{"scope","C03 mounted cabinet E and numeric controls, kit transaction, player repair and deck coordinates; independent synthetic damage, no new combat or GPU claim."}})),*(Out/(FPlatformMisc::GetEnvironmentVariable(TEXT("WF464_PHASE"))==TEXT("reopen")?TEXT("reopen.json"):TEXT("native.json"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
 IFileManager::Get().MakeDirectory(*Fixture,true);auto Save=FWayfarerSaveStore::Fixture(Fixture);if(!Save)return 3;Save->Load();
 const bool Reopen=FPlatformMisc::GetEnvironmentVariable(TEXT("WF464_PHASE"))==TEXT("reopen");
 if(!Reopen){auto Seed=Parse(Text(FPlatformMisc::GetEnvironmentVariable(TEXT("WF464_SEED"))));
    Set(M(M(Seed,"ship_drive"),"starboard_drive"),"capacity",2./3.);Set(M(M(Seed,"ship_drive"),"starboard_drive"),"breached",true);
    if(!Save->Persist(Seed))return 4;
 }
 TGuardValue<bool> StandaloneClient(GIsClient,true);UWorld* Previous=GWorld;
 auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
 ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
 if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error))return Finish();
 auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;AWayfarerCharacter* Player=nullptr;
 for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto A=Cast<AWayfarerGameRuntime>(*I))R=A;if(auto A=Cast<AWayfarerCharacter>(*I))Player=A;}
 if(!Check(TEXT("normal map has runtime"),R!=nullptr))return Finish();
 R->FixtureDirectory=Fixture;
 if(!Check(TEXT("C03 service bindings admitted by normal Initialize"),R->Initialize([](int Lo,int){return Lo==0?99:18;})&&R->VesselBinding->IsC03())){Error=R->StartupError;return Finish();}
 Check(TEXT("ordinary content file supplies the exact accepted vessel binding"),R->VesselBindingData==Text(FPlatformMisc::GetEnvironmentVariable(TEXT("WF464_BINDINGS"))));
 R->SetActorTickEnabled(false);auto& G=*R->Game;G.Started=true;G.Paused=false;G.External=true;
 if(!Player){FActorSpawnParameters P;P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;Player=W->SpawnActor<AWayfarerCharacter>(AWayfarerCharacter::StaticClass(),FVector::ZeroVector,FRotator::ZeroRotator,P);}
 Player->SetActorTickEnabled(false);Player->GetCharacterMovement()->SetComponentTickEnabled(false);R->AttachPlayer(Player);
 const bool RobotOnly=FPlatformMisc::GetEnvironmentVariable(TEXT("WF464_ROBOT_ONLY"))==TEXT("1");
 const auto Initial=Json(G.Session.Data());const auto Disk=Text(R->Save->Path());
 const auto Frame=R->VesselPlayerRoot->GetComponentTransform();
 auto Aim=[&](FVector Feet,FVector Point){
    G.ClosePanel();Player->SetExternal(false);G.External=false;G.Seated=false;
    Player->SetActorLocation(Feet+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
    const auto Rot=(Point-Player->Camera->GetComponentLocation()).Rotation();
    if(auto C=Player->GetController())C->SetControlRotation(Rot);else Player->SetActorRotation(Rot);
    Player->Camera->SetWorldRotation(Rot);G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;
 };
 if(Reopen){
    Check(TEXT("second process restores exact completed repair and inventory"),Json(G.Session.Data())==Text(Out/TEXT("final-state.json")));
    Check(TEXT("C03 kit terminal has no ghost stock after reopen"),WFView::Actions(G,TEXT("equipment")).IsEmpty()&&I(M(G.Session.Data(),"economy"),"repair_kits")==0&&!B(M(G.Session.Data(),"economy"),"kit_issued"));
    return Finish();
 }
 auto Data=[&](){return G.Session.Data();};auto Economy=[&](){return M(Data(),"economy");};
 auto KitStock=[&](){return I(Economy(),"repair_kits");};auto Held=[&](){return B(Economy(),"kit_issued");};
 auto Job=[&](){return M(M(Data(),"ship_drive"),"field_job");};
 auto Enter=[&](const TCHAR* Id){FVector Feet,Contact,Point,Normal;double Yaw;
    if(!R->VesselBinding->ServiceStation(Id,Feet,Contact,Yaw)||!R->Cabin->ScreenSurface(Id,Point,Normal))return false;
    const FVector Operator(Point.X,Point.Y+Normal.Y*85,Feet.Z);Aim(Operator,Point);
    const auto Target=R->InteractionTarget();States.Add(V(Make({{"station",FString(Id)},{"feet",XYZ(Operator)},{"aim",XYZ(Point)},{"target",Target},{"inRange",G.StationInRange(Id)}})).Data);
    if(Target!=Id)return false;R->Interact();return G.Panel==Id;};
 auto Command=[&](const TCHAR* Id){const auto Actions=WFView::Actions(G,G.Panel);const int Index=Actions.IndexOfByKey(FString(Id));if(Index<0)return false;
    R->Execute(FString::Printf(TEXT("screen:%d"),Index+1));return true;};
 auto Record=[&](const TCHAR* Id){R->Cabin->Apply(G,0);States.Add(V(Make({{"id",FString(Id)},{"credits",Get(Data(),"credits")},{"stock",KitStock()},{"held",Held()},
    {"panel",G.Panel},{"message",G.Message},{"cabinet",R->Cabin->Text(TEXT("terminal_equipment"))},{"diagnostic",R->Cabin->Text(TEXT("terminal_engineering"))},{"hull",Clone(M(Data(),"ship_drive"))}})).Data);};
 const auto Quote=G.Session.RepairKitQuote();const int Credits=I(Data(),"credits");
 const auto Purchase=G.Session.BuyRepairKit(Quote);States.Add(V(Make({{"id","kit-purchase"},{"quote",Quote},{"ok",Purchase.Ok},{"message",Purchase.Message}})).Data);
 if(!Check(TEXT("buy one actual port kit for the isolated C03"),B(Quote,"ok")&&Purchase.Ok&&KitStock()==1&&I(Data(),"credits")==Credits-I(Quote,"price")))return Finish();
 if(!Check(TEXT("E on mounted cabinet exposes issue on its existing numeric terminal"),Enter(TEXT("equipment"))&&WFView::Actions(G,G.Panel).Contains(TEXT("kit_issue"))))return Finish();
 Record(TEXT("cabinet-stock"));
 auto Before=Json(Data());auto OnDisk=Text(R->Save->Path());
 HANDLE Lock=CreateFileW(*(R->Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
 if(!Check(TEXT("independent fixture writer is locked"),Lock!=INVALID_HANDLE_VALUE))return Finish();
 Command(TEXT("kit_issue"));CloseHandle(Lock);
 Check(TEXT("issue refusal keeps cabinet held stock wallet and disk unchanged"),Before==Json(Data())&&OnDisk==Text(R->Save->Path())&&G.Panel==TEXT("equipment")&&G.Message.Contains(TEXT("保存")));
 Record(TEXT("issue-failed"));
 Command(TEXT("kit_issue"));Before=Json(Data());
 Check(TEXT("retry issues exactly one existing kit"),KitStock()==0&&Held()&&G.Panel==TEXT("equipment"));
 Check(TEXT("stale issue cannot issue twice"),!G.Act(TEXT("kit_issue"),TEXT("equipment"))&&Before==Json(Data()));
 Record(TEXT("issued"));
 Check(TEXT("same physical terminal can return the kit"),Command(TEXT("kit_return"))&&KitStock()==1&&!Held());
 G.Session.ReadOnly=true;Before=Json(Data());Check(TEXT("readonly terminal cannot issue"),!G.Act(TEXT("kit_issue"),TEXT("equipment"))&&Before==Json(Data()));G.Session.ReadOnly=false;
 if(!Check(TEXT("second issue prepares the repair"),Command(TEXT("kit_issue"))&&Held()))return Finish();
 if(!Check(TEXT("actual diagnostic E offers damaged side only"),Enter(TEXT("engineering"))&&WFView::Actions(G,G.Panel).Contains(TEXT("drive_starboard"))&&!WFView::Actions(G,G.Panel).Contains(TEXT("drive_port"))))return Finish();
 if(!Check(TEXT("existing numeric repair action starts held-kit isolation"),Command(TEXT("drive_starboard"))&&G.Panel.IsEmpty()&&S(Job(),"phase")==TEXT("isolate")&&S(Job(),"source")==TEXT("issued")))return Finish();
 for(int N0=0;N0<45&&S(Job(),"phase")==TEXT("isolate");++N0)R->Simulate(.05f);
 Check(TEXT("physical C03 work position reaches isolated state"),S(Job(),"phase")==TEXT("isolated")&&Held());
 if(!Check(TEXT("reopen diagnostic and connect existing bypass"),Enter(TEXT("engineering"))&&Command(TEXT("drive_bypass"))&&G.Panel.IsEmpty()))return Finish();
 for(int N0=0;N0<90&&WFDriveDamage::HasFieldJob(Data());++N0)R->Simulate(.05f);
 int Installs=0;for(auto Entry:A(Economy(),"ledger"))Installs+=S(Entry->AsObject(),"kind")==TEXT("kit_install");
 Check(TEXT("one repair consumes one kit without further payment"),!WFDriveDamage::HasFieldJob(Data())&&!Held()&&KitStock()==0&&Installs==1&&I(Data(),"credits")==Credits-I(Quote,"price"));
 Check(TEXT("repaired C03 side retains partial damage for port repair"),FMath::Abs(WFDriveDamage::Capacity(Data(),true)-5./6.)<1.e-8&&B(M(M(Data(),"ship_drive"),"starboard_drive"),"patched"));Record(TEXT("repair-completed"));
 // Verify the guide uses actual ship-local data and remains stable under a berth rebase.
 auto Deck=R->VesselBinding->DeckPlan();const auto Encoded=Json(Deck);
 Check(TEXT("deck has four real cargo bays and five current service markers"),A(Deck,"regions").Num()==4&&A(Deck,"markers").Num()==5&&!Encoded.Contains(TEXT("生活区")));
 FVector Feet,Contact;double Yaw;R->VesselBinding->ServiceStation(TEXT("engineering"),Feet,Contact,Yaw);
 Check(TEXT("map transforms world station to actual local stand"),R->VesselBinding->LocalPoint(Feet).Equals(FVector(-330,226.8,-30),.001));
 const auto Pose=R->VesselPlayerRoot->GetOwner()->GetActorTransform();auto Moved=Pose;Moved.AddToTranslation(FVector(0,0,73));R->VesselPlayerRoot->GetOwner()->SetActorTransform(Moved);
 Check(TEXT("map point is invariant under whole ship height change"),R->VesselBinding->LocalPoint(Feet+FVector(0,0,73)).Equals(FVector(-330,226.8,-30),.001));R->VesselPlayerRoot->GetOwner()->SetActorTransform(Pose);
 States.Add(V(Make({{"id","deck"},{"data",Deck}})).Data);
 G.ClosePanel();Check(TEXT("completed independent save remains valid"),G.Session.IsValid()&&G.PrepareExit());
 FFileHelper::SaveStringToFile(Json(Data()),*(Out/TEXT("final-state.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
 return Finish();
}
