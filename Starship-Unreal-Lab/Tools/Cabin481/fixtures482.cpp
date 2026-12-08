#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerGameRuntime.h"
#include "WayfarerVesselBinding.h"
#include "WayfarerCabinPresentation.h"
#include "WayfarerLighting.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/SpotLightComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/ScopeExit.h"
#include "HAL/FileManager.h"
using namespace WFData;
namespace {
FString Text481(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return T;}
List Vec481(FVector P){return Array({P.X,P.Y,P.Z});}
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PROCESSING268_FIXED"))!=TEXT("MAIN268")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
 const auto Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF481_OUT")),Fixture=FPlatformMisc::GetEnvironmentVariable(TEXT("WF481_FIXTURE"));
 bool Passed=true;List Checks,States;FString Error;
 auto Check=[&](const FString& Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",Name},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("CABIN481 %s %s"),*Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
 auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN481"},{"passed",Passed},{"checks",Checks},{"lights",States},{"error",Error},{"gpuVerified",false},{"installed",false},{"personalSaveAccessed",false}})),*(Out/TEXT("native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
 IFileManager::Get().MakeDirectory(*Fixture,true);auto Save=FWayfarerSaveStore::Fixture(Fixture);if(!Save)return 3;Save->Load();
 auto Seed=Parse(Text481(FPlatformMisc::GetEnvironmentVariable(TEXT("WF481_SEED"))));if(!Save->Persist(Seed))return 4;
 TGuardValue<bool> StandaloneClient(GIsClient,true);UWorld* Previous=GWorld;
 auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
 ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
 if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error)){Check(TEXT("normal map loads"),false);return Finish();}
 auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;
 for(TActorIterator<AActor> It(W);It;++It){It->SetActorTickEnabled(false);if(auto A=Cast<AWayfarerGameRuntime>(*It))R=A;}
 if(!Check(TEXT("normal map runtime"),R!=nullptr))return Finish();R->FixtureDirectory=Fixture;
 R->VesselBindingData=Text481(FPlatformMisc::GetEnvironmentVariable(TEXT("WF481_BINDINGS")));
 if(!Check(TEXT("synthetic C03 loads isolated bindings"),R->Initialize([](int Lo,int){return Lo==0?99:18;})&&R->VesselBinding->IsC03())){Error=R->StartupError;return Finish();}
 auto& G=*R->Game;G.Started=true;G.Paused=false;G.ClosePanel();
 auto Root=R->VesselPlayerRoot.Get();if(!Check(TEXT("C03 owner exists"),Root!=nullptr))return Finish();
 auto Lights=[&](){TArray<UPointLightComponent*> All,Found;R->VesselPlayerRoot->GetOwner()->GetComponents(All);for(auto C:All)if(C->ComponentHasTag(TEXT("C03CabinLight")))Found.Add(C);return Found;};
 auto Components=Lights();if(!Check(TEXT("exactly ten scene-owned lights"),Components.Num()==10))return Finish();

 TArray<UStaticMeshComponent*> All,Fixtures;Root->GetOwner()->GetComponents(All);
 for(auto C:All)if(C->ComponentHasTag(TEXT("C03Fixture")))Fixtures.Add(C);
 if(!Check(TEXT("nine isolated fixture components"),Fixtures.Num()==9))return Finish();
 auto TestFixture=[&](const TCHAR* Id,FVector Position,FQuat Rotation){
  UStaticMeshComponent* C=nullptr;for(auto Mesh:Fixtures)if(Mesh->ComponentHasTag(FName(Id)))C=Mesh;
  auto Light=FindObject<UPointLightComponent>(Root->GetOwner(),Id);
  if(!Check(FString(Id)+TEXT(" mesh and light paired"),C&&Light))return;
  auto Mat=Cast<UMaterialInstanceDynamic>(C->GetMaterial(1));
  Check(FString(Id)+TEXT(" author transform materials no collision shadow tick"),
   C->GetRelativeTransform().Equals(FTransform(Rotation,Position,FVector::OneVector),.001)&&C->GetAttachParent()==Root
   &&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision&&!C->CastShadow&&!C->IsComponentTickEnabled()
   &&C->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/Wayfarer/Inspection482/Fixtures/"))
   &&Mat&&Mat->K2_GetVectorParameterValue(TEXT("Tint")).Equals(Light->GetLightColor(),.001));
 };
 TestFixture(TEXT("aisle_1"),FVector(-989.998,199.997,385.737),FQuat(0.999431,0.000514,0.018004,0.028532));
 TestFixture(TEXT("aisle_2"),FVector(-729.999,199.996,392.507),FQuat(0.999558,0.000238,0.008342,0.028536));
 TestFixture(TEXT("aisle_3"),FVector(-470.001,199.996,392.123),FQuat(0.999536,-0.000305,-0.010687,0.028535));
 TestFixture(TEXT("aisle_4"),FVector(-210.001,199.997,385.119),FQuat(0.999498,-0.000392,-0.013748,0.028534));
 TestFixture(TEXT("aisle_entry"),FVector(159.998,199.997,373.881),FQuat(0.999215,-0.000753,-0.023759,0.031678));
 TestFixture(TEXT("cooling_a_task"),FVector(-440.001,139.997,394.925),FQuat(0.901384,0.431947,-0.021975,0.021108));
 TestFixture(TEXT("cooling_b_task"),FVector(-959.998,139.997,390.215),FQuat(0.901326,0.431871,0.002926,0.033032));
 TestFixture(TEXT("cockpit_ambient"),FVector(769.919,1.932,336.15),FQuat(0.997062,-0.002814,-0.061434,0.045663));
 TestFixture(TEXT("helm_stair"),FVector(599.939,0.078,351.732),FQuat(0.998512,0.001442,-0.033428,-0.043062));

 bool Calibrated=true;for(auto C:Components){if(C->GetName().StartsWith(TEXT("aisle_"))||C->GetName().StartsWith(TEXT("cooling_")))Calibrated&=FMath::Abs(C->Intensity-.6439*11*4)<.0001;}
 Check(TEXT("seven calibrated service lamps actual candela"),Calibrated);
 const auto Disk=Text481(R->Save->Path()),Data=Json(G.Session.Data());
 auto Paired=[&](){bool OK=true;for(auto C:Fixtures){auto Mat=Cast<UMaterialInstanceDynamic>(C->GetMaterial(1));
  for(auto Light:Components)if(C->ComponentHasTag(Light->GetFName()))OK&=Mat&&Mat->K2_GetVectorParameterValue(TEXT("Tint")).Equals(Light->GetLightColor(),.001);
 }return OK;};
 G.ManualEmergency=true;R->Cabin->Apply(G,0);Check(TEXT("private lenses follow emergency colour"),Paired());
 G.ManualEmergency=false;R->Cabin->Apply(G,0);Check(TEXT("private lenses restore normal colour"),Paired());
 const auto Original=Root->GetComponentTransform();Root->SetWorldTransform(FTransform(FRotator(0,37,0),Original.GetTranslation()+FVector(43,29,137),FVector::OneVector));
 bool Follow=true;for(auto C:Fixtures)Follow&=C->GetComponentTransform().Equals(C->GetRelativeTransform()*Root->GetComponentTransform(),.001);
 Check(TEXT("fixtures follow ship root"),Follow);Root->SetWorldTransform(Original);
 Check(TEXT("fixture presentation never writes save"),Data==Json(G.Session.Data())&&Disk==Text481(R->Save->Path()));
 TArray<TWeakObjectPtr<UStaticMeshComponent>> Old;for(auto C:Fixtures)Old.Add(C);
 auto Q=G.Session.VesselQuote(TEXT("legacy-kestrel-0001"));if(!Check(TEXT("switch releases fixtures"),B(Q,"ok")&&R->SwitchVesselPresentation(Q)))return Finish();
 bool Released=true;for(auto C:Old)Released&=!C.IsValid()||!C->IsRegistered();Check(TEXT("old fixtures unregistered"),Released);
 return Finish();
}
