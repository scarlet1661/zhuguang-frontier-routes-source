#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerGameRuntime.h"
#include "WayfarerVesselBinding.h"
#include "WayfarerCabinPresentation.h"
#include "WayfarerLighting.h"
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
 const FVector Positions[]={FVector(-990,200,381.79),FVector(-730,200,388.57),FVector(-470,200,388.19),FVector(-210,200,381.17),FVector(160,200,369.93),FVector(-440,140,390.98),FVector(-960,140,386.27),FVector(160,352,279.18),FVector(770,0,330.98),FVector(600,0,348.64)};
 const TCHAR* Names[]={TEXT("aisle_1"),TEXT("aisle_2"),TEXT("aisle_3"),TEXT("aisle_4"),TEXT("aisle_entry"),TEXT("cooling_a_task"),TEXT("cooling_b_task"),TEXT("airlock_wash"),TEXT("cockpit_ambient"),TEXT("helm_stair")};
 const auto Layout=M(Parse(R->VesselBindingData),"scene");const auto Rows=A(Layout,"lights");
 const auto Data=Json(G.Session.Data()),Disk=Text481(R->Save->Path());const auto Original=Root->GetComponentTransform();
 TArray<TWeakObjectPtr<UPointLightComponent>> PreviousLights;TArray<FLinearColor> Colors;
 const bool EmergencyOnly=FPlatformMisc::GetEnvironmentVariable(TEXT("WF481_EMERGENCY_ONLY"))==TEXT("1");
 if(!EmergencyOnly)for(int I=0;I<10;++I){
  UPointLightComponent* C=nullptr;for(auto P:Components)if(P->GetName()==Names[I])C=P;
  if(!Check(FString::Printf(TEXT("light %s exists"),Names[I]),C!=nullptr))return Finish();
  const double Cd=I<7?.6439*11:I==7?.85*7:I==8?.7*7:6.;const double Range=I<7?600:I==7?380:I==8?460:500;
  auto Spot=Cast<USpotLightComponent>(C);const auto Row=Rows[I]->AsObject();auto D=A(Row,"direction");FVector Direction(D[0]->AsNumber(),D[1]->AsNumber(),D[2]->AsNumber());
  Check(FString::Printf(TEXT("%s position direction physical preset and shadows"),Names[I]),
   C->GetRelativeLocation().Equals(Positions[I],.011)&&C->GetRelativeRotation().Vector().Equals(Direction,.0001)
   &&FMath::Abs(C->Intensity-Cd)<.0001&&FMath::Abs(C->AttenuationRadius-Range)<.001&&C->bUseInverseSquaredFalloff
   &&C->IntensityUnits==ELightUnits::Candelas&&C->CastShadows&&!C->IsComponentTickEnabled()
   &&FMath::Abs(C->SourceRadius-12)<.001&&FMath::Abs(C->SpecularScale-.5)<.001&&FMath::Abs(C->IndirectLightingIntensity-1.3)<.001
   &&((I==8&&!Spot)||(I!=8&&Spot&&FMath::Abs(Spot->OuterConeAngle-78)<.001&&FMath::Abs(Spot->InnerConeAngle-50)<.001)));
  PreviousLights.Add(C);Colors.Add(C->GetLightColor());
  States.Add(V(Make({{"id",FString(Names[I])},{"position",Vec481(C->GetRelativeLocation())},{"direction",Vec481(C->GetRelativeRotation().Vector())},{"candela",C->Intensity},{"rangeCm",C->AttenuationRadius},{"color",Vec481(FVector(C->GetLightColor().R,C->GetLightColor().G,C->GetLightColor().B))}})).Data);
 }
 if(EmergencyOnly)for(auto C:Components)Colors.Add(C->GetLightColor());
 if(!EmergencyOnly){Root->SetWorldTransform(FTransform(FRotator(0,37,0),Original.GetTranslation()+FVector(43,29,137),FVector::OneVector));
 bool Follow=true;for(auto C:Components)Follow&=C->GetComponentLocation().Equals(Root->GetComponentTransform().TransformPosition(C->GetRelativeLocation()),.001)
   &&C->GetForwardVector().Equals(Root->GetComponentTransform().TransformVectorNoScale(C->GetRelativeRotation().Vector()),.0001);
 Check(TEXT("lights follow actual ship root without ticks"),Follow);Root->SetWorldTransform(Original);}
 // Existing cabin Hex() treats FF995E as LINEAR. The test checks binding,
 // not a new colour rule; K01 Apply cannot run against a four-bay C03 cargo model.
 const auto ExpectedAlert=FColor::FromHex(TEXT("ff995e")).ReinterpretAsLinear().ToFColorSRGB();
 G.ManualEmergency=true;R->Cabin->Apply(G,0);bool Alert=true;
 for(int I=0;I<Components.Num();++I){const auto Actual=Components[I]->GetLightColor();
  States.Add(V(Make({{"alertId",Components[I]->GetName()},{"actualSRGB",Actual.ToFColorSRGB().ToHex()},{"expectedSRGB",ExpectedAlert.ToHex()},{"before",Vec481(FVector(Colors[I].R,Colors[I].G,Colors[I].B))}})).Data);
  Alert&=Actual.ToFColorSRGB()==ExpectedAlert&&!Actual.Equals(Colors[I],.01);
 }
 Check(TEXT("existing emergency rule reaches all C03 lights"),Alert);G.ManualEmergency=false;R->Cabin->Apply(G,0);
 bool Normal=true;for(int I=0;I<Components.Num();++I)Normal&=Components[I]->GetLightColor().Equals(Colors[I],.001);Check(TEXT("normal colours restored exactly"),Normal);
 Check(TEXT("presentation writes neither campaign nor independent disk"),Data==Json(G.Session.Data())&&Disk==Text481(R->Save->Path()));
 if(EmergencyOnly)return Finish();
 auto Q=G.Session.VesselQuote(TEXT("legacy-kestrel-0001"));if(!Check(TEXT("actual switch to K01"),B(Q,"ok")&&R->SwitchVesselPresentation(Q)))return Finish();
 bool Released=true;for(auto C:PreviousLights)Released&=!C.IsValid()||!C->IsRegistered();Check(TEXT("old C03 light components released"),Released);
 Q=G.Session.VesselQuote(TEXT("commissioned-1"));if(!Check(TEXT("actual switch back to C03"),B(Q,"ok")&&R->SwitchVesselPresentation(Q)))return Finish();
 Check(TEXT("no duplicate lights after changeover"),Lights().Num()==10);
 return Finish();
}
