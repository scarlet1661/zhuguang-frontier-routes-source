#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerWorld.h"
#include "WayfarerGameRuntime.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Misc/FileHelper.h"
#include "Misc/ScopeExit.h"
using namespace WFData;
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString&)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF571_FIXED"))!=TEXT("MAIN571")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const auto Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF571_OUT"));bool Passed=true;List Checks;
    auto Check=[&](const TCHAR* Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",FString(Name)},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("ENV571 %s %s"),Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    Map Final;
    auto Finish=[&](){auto R=Make({{"passed",Passed},{"checks",Checks},{"environment",Final},{"syntheticPlacement",true},
        {"authorCandidateReviewed",false},{"gpuVerified",false},{"installed",false},{"personalSaveAccessed",false}});
        FFileHelper::SaveStringToFile(Json(R),*(Out/TEXT("result.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
    TGuardValue<bool> Client(GIsClient,true);UWorld* Previous=GWorld;
    auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W0=Instance->GetWorld()){W0->BeginTearingDown();W0->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W0->DestroyWorld(false);GEngine->DestroyWorldContext(W0);}Instance->RemoveFromRoot();GWorld=Previous;};
    FString Error;if(!Check(TEXT("actual map loads without opening a save"),GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error)))return Finish();
    auto W=Instance->GetWorld();AWayfarerWorld* World=nullptr;bool NoRuntime=true;
    for(TActorIterator<AActor> It(W);It;++It){It->SetActorTickEnabled(false);if(auto A=Cast<AWayfarerWorld>(*It))World=A;
        if(auto R=Cast<AWayfarerGameRuntime>(*It))NoRuntime&=!R->Game&&!R->Save;}
    if(!Check(TEXT("world bindings and original contexts initialize, no campaign"),NoRuntime&&World&&World->InitializeBindings()&&World->ConfigureStellarContexts()&&World->ConfigureOuterRegionArt()&&World->SetStellarContext(TEXT("belt_mine"),true)))return Finish();
    const auto Original=Json(World->AuditOuterArt());auto Root=World->Resolve(TEXT("world/belt_mine"));
    auto Row=[](const char* Id,FVector At,const char* Layer){return Make({{"id",Id},{"asset","/Game/World428/Finish568/Meshes/SM_W04_Mine_Boulder"},
        {"locationUeCm",Array({At.X,At.Y,At.Z})},{"xAxisUe",Array({1,0,0})},{"yAxisUe",Array({0,1,0})},{"zAxisUe",Array({0,0,1})},{"scale",2.},{"layer",Layer}});};
    auto Near=Row("native-near",{80000,80000,10000},"middle"),Far=Row("native-far",{0,500000,200000},"far");
    auto Layout=Make({{"site","belt_mine"},{"frame","site-local-ue-cm"},{"instances",Array({Near,Far})}});
    auto Bad=Clone(Layout);Set(A(Bad,"instances")[1]->AsObject(),"asset","/Game/World428/Placed/SM_W04_Mine_Boulder");
    Check(TEXT("invalid final asset rejects entire table before registration"),!World->EnableMineEnvironment571(Bad)&&I(World->AuditMineEnvironment571(),"instances")==0);
    if(!Check(TEXT("valid near/far reuse admitted at native scale"),World->EnableMineEnvironment571(Layout)&&B(World->AuditMineEnvironment571(),"passed")&&I(World->AuditMineEnvironment571(),"instances")==2))return Finish();
    Check(TEXT("repeat admission cannot duplicate rocks"),!World->EnableMineEnvironment571(Layout)&&I(World->AuditMineEnvironment571(),"instances")==2);
    TArray<UStaticMeshComponent*> All;World->GetComponents(All);TArray<UStaticMeshComponent*> Contacts;
    for(auto C:All)if(C->ComponentTags.Contains(TEXT("MineEnvironmentContact571")))Contacts.Add(C);
    auto HitAll=[&](){bool OK=Contacts.Num()==2;for(auto C:Contacts){const auto B=C->GetStaticMesh()->GetBoundingBox();
        const auto T=C->GetComponentTransform();const auto Center=B.GetCenter();const double R=B.GetExtent().Z+100.;FHitResult Hit;
        FCollisionQueryParams Params(SCENE_QUERY_STAT(Belt571),true);
        OK&=W->LineTraceSingleByChannel(Hit,T.TransformPosition(Center+FVector(0,0,R)),T.TransformPosition(Center-FVector(0,0,R)),ECC_Visibility,Params)&&Hit.GetComponent()==C;}return OK;};
    Check(TEXT("both near and far rocks stop a real complex visibility trace"),HitAll());
    Check(TEXT("original station visibility and query ownership unchanged"),Json(World->AuditOuterArt())==Original);
    const auto Pose=Root->GetComponentTransform();Root->SetWorldTransform(FTransform(FRotator(9,43,0),FVector(12000,-23000,4100)));
    Check(TEXT("rotated/rebased site keeps paired geometry and native contact"),B(World->AuditMineEnvironment571(),"passed")&&HitAll());Root->SetWorldTransform(Pose);
    Check(TEXT("other site hides all new visuals and disables contacts"),World->SetStellarContext(TEXT("outer_hub"),true)&&B(World->AuditMineEnvironment571(),"passed")&&!HitAll());
    Check(TEXT("return restores only mine-owned instances and original state"),World->SetStellarContext(TEXT("belt_mine"),true)&&B(World->AuditMineEnvironment571(),"passed")&&HitAll()&&Json(World->AuditOuterArt())==Original&&B(World->AuditStellarContext(),"passed"));
    Final=World->AuditMineEnvironment571();return Finish();
}
