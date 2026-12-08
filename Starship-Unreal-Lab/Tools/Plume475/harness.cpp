#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerGameRuntime.h"
#include "WayfarerVesselBinding.h"
#include "WayfarerFlightVisuals.h"
#include "WayfarerWorld.h"
#include "WayfarerFleet.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/ScopeExit.h"
#include "HAL/FileManager.h"
using namespace WFData;
namespace {
FString Text475(const FString& P){FString S;FFileHelper::LoadFileToString(S,*P);return S;}
List Vec475(FVector P){return Array({P.X,P.Y,P.Z});}
float Scalar475(UStaticMeshComponent* C,const TCHAR* K){float X=0;if(auto D=Cast<UMaterialInstanceDynamic>(C->GetMaterial(0)))D->GetScalarParameterValue(FMaterialParameterInfo(K),X);return X;}
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PROCESSING268_FIXED"))!=TEXT("MAIN268")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
 const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF475_OUT")),Fixture=FPlatformMisc::GetEnvironmentVariable(TEXT("WF475_FIXTURE"));
 bool Passed=true;List Checks,States;FString Error;
 auto Check=[&](const FString& Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",Name},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("PLUME475 %s %s"),*Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
 auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN475"},{"passed",Passed},{"checks",Checks},{"states",States},{"error",Error},{"gpuVerified",false},{"installed",false},{"personalSaveAccessed",false},{"scope","Real native components on normal map; synthetic independent fixture. No visual or manual-play claim."}})),*(Out/TEXT("native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
 IFileManager::Get().MakeDirectory(*Fixture,true);auto Save=FWayfarerSaveStore::Fixture(Fixture);if(!Save)return 3;Save->Load();
 auto Seed=Parse(Text475(FPlatformMisc::GetEnvironmentVariable(TEXT("WF475_SEED"))));if(!Save->Persist(Seed))return 4;
 TGuardValue<bool> StandaloneClient(GIsClient,true);UWorld* Previous=GWorld;
 auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
 ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
 if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error)){Check(TEXT("normal map loads"),false);return Finish();}
 auto W=Instance->GetWorld();AWayfarerGameRuntime* R=nullptr;
 for(TActorIterator<AActor> I(W);I;++I){I->SetActorTickEnabled(false);if(auto A=Cast<AWayfarerGameRuntime>(*I))R=A;}
 if(!Check(TEXT("normal map runtime"),R!=nullptr))return Finish();R->FixtureDirectory=Fixture;
 if(!Check(TEXT("real saved C03 loads its actual binding"),R->Initialize([](int Lo,int){return Lo==0?99:18;})&&R->VesselBinding->IsC03())){Error=R->StartupError;return Finish();}
 auto& G=*R->Game;G.Started=true;G.Paused=false;G.ClosePanel();
 auto Root=R->VesselPlayerRoot.Get();if(!Check(TEXT("actual C03 scene root exists"),Root!=nullptr))return Finish();
 const auto OriginalPose=Root->GetComponentTransform();
 TArray<UStaticMeshComponent*> HullParts;Root->GetOwner()->GetComponents(HullParts);
 TArray<TPair<UStaticMeshComponent*,TArray<UMaterialInterface*>>> Materials;
 for(auto C:HullParts){TArray<UMaterialInterface*> Slots;for(int I=0;I<C->GetNumMaterials();++I)Slots.Add(C->GetMaterial(I));Materials.Add({C,Slots});}
 TArray<UStaticMeshComponent*> Legacy;for(TActorIterator<AActor>I(W);I;++I)if(I->ActorHasTag(TEXT("part_02513"))||I->ActorHasTag(TEXT("part_02514")))if(auto C=I->FindComponentByClass<UStaticMeshComponent>())Legacy.Add(C);
 Check(TEXT("hidden K01 cores remain in C03 scene; absence was not the full failure"),Legacy.Num()==2&&Legacy[0]->GetOwner()->IsHidden()&&Legacy[1]->GetOwner()->IsHidden());
 if(R->FlightVisuals){R->FlightVisuals->Destroy();R->FlightVisuals=nullptr;}
 TArray<UMaterialInterface*> OriginalK01;for(auto C:Legacy)OriginalK01.Add(C->GetMaterial(0));
 auto Fx=W->SpawnActor<AWayfarerFlightVisuals>();R->FlightVisuals=Fx;
 if(!Check(TEXT("existing flight assets initialize without import"),Fx&&Fx->Initialize()))return Finish();
 auto Parts=[&](){TArray<UStaticMeshComponent*> All,OutP;Fx->GetComponents(All);for(auto C:All)if(auto D=Cast<UMaterialInstanceDynamic>(C->GetMaterial(0)))if(D->Parent&&D->Parent->GetPathName().Contains(TEXT("M_K01_Exhaust")))OutP.Add(C);return OutP;};
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF475_SWITCH_ONLY"))!=TEXT("1")){
 const auto Disk=Text475(R->Save->Path());const auto Data=Json(G.Session.Data());
 G.Flight.State.Dock.Empty();G.Flight.MainDriveOrder=.5;Fx->Update(*R,.1f);
 Check(TEXT("normal Update selects C03 and four independent plume components"),S(Fx->Inspect(),"plumeVessel")==TEXT("snowowl_c03")&&Parts().Num()==4&&A(Fx->Inspect(),"motors").Num()==2);
 for(int I=0;I<Legacy.Num();++I)Check(FString::Printf(TEXT("C03 restores hidden K01 original core %d"),I),Legacy[I]->GetMaterial(0)==OriginalK01[I]);
 for(double Output:{.15,.5,1.}){
    Fx->DrivePlumes(FVector(-5000,1800,900),.25,Output,1.,1.,false,Root);
    bool OK=Parts().Num()==4;List Render;
    for(auto C:Parts()){
        const bool Card=Scalar475(C,TEXT("Card"))>.5;
        const auto Local=Root->GetComponentTransform().InverseTransformPosition(C->GetComponentLocation());
        const double Side=Local.Y<0?-1.:1.,Length=300.*112./62.*(.45+.55*Output),Width=110.*112./62.*(.8+.2*Output);
        const FVector Expected(-1686.5-(Card?.41*Length:0.),Side*387,79.67);
        const FVector Scale=Card?FVector(Length/100,Width/100,1):FVector((112./62.)*(.45+.55*Output),(112./62.)*(.8+.2*Output),(112./62.)*(.8+.2*Output));
        OK&=Local.Equals(Expected,.011)&&C->GetComponentScale().Equals(Scale,.0001)&&C->IsVisible()&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision&&!C->CastShadow&&FMath::Abs(Scalar475(C,TEXT("Intensity"))-3.5*Output)<.0001;
        OK&=C->GetForwardVector().Equals(Root->GetForwardVector()*-1,.00001);
        Render.Add(V(Make({{"card",Card},{"local",Vec475(Local)},{"scale",Vec475(C->GetComponentScale())},{"intensity",Scalar475(C,TEXT("Intensity"))}})).Data);
    }
    Check(FString::Printf(TEXT("two nozzles at output %.2f match placement dimensions direction and intensity"),Output),OK);
    States.Add(V(Make({{"output",Output},{"components",Render}})).Data);
 }
 const auto Moved=FTransform(FRotator(0,31,0),OriginalPose.GetTranslation()+FVector(0,0,137),FVector::OneVector);Root->SetWorldTransform(Moved);
 Fx->DrivePlumes(FVector(-5000,1800,900),.25,1,1,1,false,Root);
 bool Follow=true;for(auto C:Parts())if(Scalar475(C,TEXT("Card"))<.5){auto At=Moved.InverseTransformPosition(C->GetComponentLocation());Follow&=FMath::Abs(At.X+1686.5)<.01&&FMath::Abs(At.Z-79.67)<.01&&C->GetForwardVector().Equals(Moved.GetUnitAxis(EAxis::X)*-1,.00001);}
 Check(TEXT("unchanged throttle follows root translation and rotation, including cone"),Follow);Root->SetWorldTransform(OriginalPose);
 Fx->DrivePlumes(FVector(-5000,1800,900),.25,.8,0,1,false,Root);
 auto Motors=A(Fx->Inspect(),"motors");Check(TEXT("real side capacities extinguish damaged side without equating standby with damage"),Motors.Num()==2&&!B(Motors[0]->AsObject(),"visible")&&B(Motors[1]->AsObject(),"visible")&&FMath::IsNearlyEqual(N(Motors[1]->AsObject(),"output"),.8));
 Fx->DrivePlumes(FVector(-5000,1800,900),.25,0,1,1,false,Root);bool Hidden=true;for(auto C:Parts())Hidden&=!C->IsVisible();Check(TEXT("zero output hides both card and cone"),Hidden);
 Fx->Update(*R,.1f);const auto Clock=N(Fx->Inspect(),"driveClock");G.Paused=true;Fx->Update(*R,.1f);Check(TEXT("pause does not advance atlas clock"),N(Fx->Inspect(),"driveClock")==Clock);G.Paused=false;G.Panel=TEXT("engineering");Fx->Update(*R,.1f);Check(TEXT("terminal hold does not advance atlas clock"),N(Fx->Inspect(),"driveClock")==Clock);G.ClosePanel();Fx->Update(*R,.05f);Check(TEXT("resume advances only new delta"),FMath::Abs(N(Fx->Inspect(),"driveClock")-Clock-.05)<.00001);
 G.Flight.State.Dock=TEXT("haven");Fx->Update(*R,0);Hidden=true;for(auto C:Parts())Hidden&=!C->IsVisible();Check(TEXT("docked ship has no plume"),Hidden);
 bool Unchanged=true;for(auto Pair:Materials)for(int I=0;I<Pair.Value.Num();++I)Unchanged&=Pair.Key->GetMaterial(I)==Pair.Value[I];
 Check(TEXT("C03 shared hull and every other material remain untouched"),Unchanged);
 Check(TEXT("presentation probes never write campaign or independent disk"),Data==Json(G.Session.Data())&&Disk==Text475(R->Save->Path()));
 }
 Fx->Update(*R,0);
 auto Fleet=M(M(G.Session.Data(),"economy"),"fleet");States.Add(V(Make({{"fleetBeforeSwitch",Fleet}})).Data);
 auto Q=G.Session.VesselQuote(TEXT("legacy-kestrel-0001"));
 if(!Check(TEXT("actual fleet switch to K01 succeeds"),B(Q,"ok")&&R->SwitchVesselPresentation(Q))){States.Add(V(Make({{"quote",Q},{"message",G.Message}})).Data);return Finish();}
 Fx->Update(*R,0);Fx->DrivePlumes(FVector(-4000,2000,1000),.2,.6,.5,1,true);
 Check(TEXT("K01 restores balanced legacy output and exactly four components"),S(Fx->Inspect(),"plumeVessel")==TEXT("kestrel_k01")&&Parts().Num()==4&&FMath::Abs(N(A(Fx->Inspect(),"motors")[0]->AsObject(),"output")-.3)<1e-6);
 Q=G.Session.VesselQuote(TEXT("commissioned-1"));
 if(!Check(TEXT("actual fleet switch back to C03 succeeds"),B(Q,"ok")&&R->SwitchVesselPresentation(Q))){States.Add(V(Make({{"quote",Q},{"message",G.Message}})).Data);return Finish();}
 Fx->Update(*R,0);bool Restored=true;for(int I=0;I<Legacy.Num();++I)Restored&=Legacy[I]->GetMaterial(0)==OriginalK01[I];
 Check(TEXT("C03 rebind has four components, no legacy emission and no leaked old plumes"),S(Fx->Inspect(),"plumeVessel")==TEXT("snowowl_c03")&&Parts().Num()==4&&Restored&&!B(A(Fx->Inspect(),"motors")[0]->AsObject(),"coreDriven"));
 return Finish();
}
