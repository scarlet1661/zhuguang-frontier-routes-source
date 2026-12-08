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
 const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF463_OUT")),Fixture=FPlatformMisc::GetEnvironmentVariable(TEXT("WF463_FIXTURE"));
 bool Passed=true;List Checks,States;FString Error;
 auto Check=[&](const FString& Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",Name},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("SERVICE463 %s %s"),*Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
 auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN463"},{"passed",Passed},{"checks",Checks},{"states",States},{"error",Error},{"gpuVerified",false},{"scope","C03 physical interaction and station lookup, not a new full repair mission or pixel review."}})),*(Out/TEXT("native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
 IFileManager::Get().MakeDirectory(*Fixture,true);auto Save=FWayfarerSaveStore::Fixture(Fixture);if(!Save)return 3;Save->Load();
 if(!Save->Persist(Parse(Text(FPlatformMisc::GetEnvironmentVariable(TEXT("WF463_SEED"))))))return 4;
 TGuardValue<bool> StandaloneClient(GIsClient,true);UWorld* Previous=GWorld;
 auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
 ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
 if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error))return Finish();
 auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;AWayfarerCharacter* Player=nullptr;
 for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto A=Cast<AWayfarerGameRuntime>(*I))R=A;if(auto A=Cast<AWayfarerCharacter>(*I))Player=A;}
 if(!Check(TEXT("normal map has runtime"),R!=nullptr))return Finish();
 R->FixtureDirectory=Fixture;R->VesselBindingData=Text(FPlatformMisc::GetEnvironmentVariable(TEXT("WF463_BINDINGS")));
 if(!Check(TEXT("C03 service bindings admitted by normal Initialize"),R->Initialize([](int Lo,int){return Lo==0?99:18;})&&R->VesselBinding->IsC03())){Error=R->StartupError;return Finish();}
 R->SetActorTickEnabled(false);auto& G=*R->Game;G.Started=true;G.Paused=false;G.External=true;
 if(!Player){FActorSpawnParameters P;P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;Player=W->SpawnActor<AWayfarerCharacter>(AWayfarerCharacter::StaticClass(),FVector::ZeroVector,FRotator::ZeroRotator,P);}
 Player->SetActorTickEnabled(false);Player->GetCharacterMovement()->SetComponentTickEnabled(false);R->AttachPlayer(Player);
 const bool RobotOnly=FPlatformMisc::GetEnvironmentVariable(TEXT("WF463_ROBOT_ONLY"))==TEXT("1");
 const auto Initial=Json(G.Session.Data());const auto Disk=Text(R->Save->Path());
 const auto Frame=R->VesselPlayerRoot->GetComponentTransform();
 auto Aim=[&](FVector Feet,FVector Point){
    G.ClosePanel();Player->SetExternal(false);G.External=false;G.Seated=false;
    Player->SetActorLocation(Feet+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
    const auto Rot=(Point-Player->Camera->GetComponentLocation()).Rotation();
    if(auto C=Player->GetController())C->SetControlRotation(Rot);else Player->SetActorRotation(Rot);
    Player->Camera->SetWorldRotation(Rot);G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;
 };
 if(!RobotOnly)for(const auto Id:{TEXT("engineering"),TEXT("pump"),TEXT("equipment")}){
    FVector Feet,Contact,Point,Normal;double Yaw;
    if(!Check(FString(Id)+TEXT(" has mounted world-space screen and stand"),R->VesselBinding->ServiceStation(Id,Feet,Contact,Yaw)&&R->Cabin->ScreenSurface(Id,Point,Normal)))continue;
    // Approach each front face at the actual floor height and within normal reach.
    const FVector Operator(Point.X,Point.Y+Normal.Y*85,Feet.Z);
    Aim(Operator,Point);const auto Target=R->InteractionTarget();R->Interact();R->Cabin->Apply(G,0);
    States.Add(V(Make({{"station",FString(Id)},{"pointCm",XYZ(Point)},{"normal",XYZ(Normal)},{"operatorFeetCm",XYZ(Operator)},
        {"target",Target},{"panel",G.Panel},{"deviceText",R->Cabin->Text(TEXT("terminal_")+FString(Id))},{"aboard",G.Aboard()}})).Data);
    Check(FString(Id)+TEXT(" actual E path opens the mounted device"),Target==Id&&G.Panel==Id&&G.Aboard()&&!R->Cabin->Text(TEXT("terminal_")+FString(Id)).IsEmpty());
    if(FString(Id)==TEXT("equipment"))Check(TEXT("empty owned pump store displays zero instead of legacy free one"),R->Cabin->Text(TEXT("terminal_equipment")).Contains(TEXT("柜内泵芯 0 件"))&&!R->Cabin->Text(TEXT("terminal_equipment")).Contains(TEXT("免费领用")));
    G.ClosePanel();Aim(Operator+Normal*400,Point);
    Check(FString(Id)+TEXT(" distant view cannot use station"),!G.StationInRange(Id)&&R->InteractionTarget()!=Id&&!G.OpenPanel(Id));
 }
 G.ClosePanel();Player->SetExternal(true);G.External=true;
 FVector Unused,N;Check(TEXT("old K01 station is not exposed on C03"),!G.StationPoints().Contains(TEXT("life"))&&!R->InteractionPoint(TEXT("life"),Unused,N));
 Check(TEXT("inspection does not write wallet cargo or fixture"),Initial==Json(G.Session.Data())&&Disk==Text(R->Save->Path()));
 // The existing service executor must resolve its goal from this ship, not K01 constants.
 if(!Check(TEXT("hire uses existing crew transaction"),G.EngineerCommand(TEXT("hire"))))return Finish();
 R->Simulate(.05);if(!Check(TEXT("normal runtime spawns configured engineer"),R->Engineer!=nullptr))return Finish();
 auto Worker=R->Engineer.Get();Worker->SetActorTickEnabled(false);bool At=false;int Frames=0;
 while(!At&&Frames++<1200){
    At=Worker->AdvanceToDriveConsole(.05,false,false);++GFrameCounter;W->Tick(LEVELTICK_All,.05);
    if(Frames%120==0)UE_LOG(LogTemp,Display,TEXT("SERVICE463 robot frame %d feet %s blocked %d %s"),Frames,*Worker->Feet().ToString(),Worker->Blocked,*Worker->RobotBlockReason);
 }
 FVector Feet,Contact;double Yaw;R->VesselBinding->ServiceStation(TEXT("engineering"),Feet,Contact,Yaw);
 const auto Actual=Worker->GetActorLocation()-FVector(0,0,89);
 List Hits;TArray<FHitResult> Blockers;FCollisionQueryParams Q(SCENE_QUERY_STAT(Service463Probe),false,Worker);
 W->SweepMultiByChannel(Blockers,Worker->GetActorLocation(),Worker->GetActorLocation()+FVector(-20,0,0),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(32,89),Q);
 for(const auto& H:Blockers)Hits.Add(V(Make({{"actor",H.GetActor()?H.GetActor()->GetName():FString()},{"component",H.GetComponent()?H.GetComponent()->GetName():FString()},{"point",XYZ(H.ImpactPoint)}})).Data);
 States.Add(V(Make({{"robotFrames",Frames},{"expectedFeetCm",XYZ(Feet)},{"actualFeetCm",XYZ(Actual)},{"ready",At},{"blocked",Worker->Blocked},{"reason",Worker->RobotBlockReason},{"probeBlockers",Hits}})).Data);
 Check(TEXT("service executor reaches C03 diagnostic station without authorization"),At&&FVector::DistSquared2D(Actual,Feet)<.25*.25);
 if(RobotOnly)return Finish();
 // Switch restoration covers the newly added transient anchors only, not old economy tests.
 G.ClosePanel();G.External=true;Player->SetExternal(true);
 if(!Check(TEXT("switch back restores K01 station map"),G.SwitchVessel(G.Session.VesselQuote(TEXT("legacy-kestrel-0001")))&&!G.VesselAboardArea.IsSet()&&G.StationPoints().Contains(TEXT("life"))))return Finish();
 Check(TEXT("switching back to C03 reinstalls only current service anchors"),G.SwitchVessel(G.Session.VesselQuote(TEXT("commissioned-1")))&&G.VesselAboardArea.IsSet()&&G.StationPoints().Num()==3);
 return Finish();
}
