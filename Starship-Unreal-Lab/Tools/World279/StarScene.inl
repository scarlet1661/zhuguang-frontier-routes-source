// Included only in the isolated editor commandlet, never in the game module source.
#include "WayfarerGameRuntime.h"
#include "WayfarerWorldReference.h"
#include "WayfarerFlightVisuals.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/PlayerController.h"
static int32 RunStarScene279()
{
    using namespace WFData;
    if(!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")) ||
       FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_STARS_FIXED"))!=TEXT("MAIN279"))return 2;
    FGuid TestId;
    if(!FGuid::ParseExact(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_STAR_FIXTURE")),EGuidFormats::Digits,TestId))return 2;
    TGuardValue<bool> Client(GIsClient,true);
    auto PreviousWorld=GWorld;
    auto Instance=NewObject<UGameInstance>(GEngine);
    Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=PreviousWorld;};
    FString Error;
    if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Wayfarer/Maps/WayfarerPlay"),TRAVEL_Absolute),nullptr,Error))return 3;
    auto World=Instance->GetWorld();
    AWayfarerGameRuntime* Runtime=nullptr;
    for(TActorIterator<AActor> It(World);It;++It){It->SetActorTickEnabled(false);if(auto R=Cast<AWayfarerGameRuntime>(*It))Runtime=R;}
    if(!Runtime)return 4;
    Runtime->FixtureDirectory=FPaths::ProjectDir()/TEXT("Automation/Verification/save_star279_")+TestId.ToString(EGuidFormats::Digits);
    if(!Runtime->Initialize([](int Low,int){return Low==0?99:18;}))return 5;
    auto Player=World->SpawnActor<AWayfarerCharacter>();
    auto Controller=World->SpawnActor<APlayerController>();
    Player->SetActorTickEnabled(false);Controller->Possess(Player);Controller->SetActorTickEnabled(false);
    Runtime->AttachPlayer(Player);Runtime->Simulate(1.f/60.f,FVector3f::ZeroVector,0);
    AWayfarerWorldReference* Ref=nullptr;int Count=0;
    for(TActorIterator<AWayfarerWorldReference> It(World);It;++It){Ref=*It;++Count;}
    if(Count!=1)return 6;
    auto& Game=*Runtime->Game;List Checks;bool Passed=true;
    auto Check=[&](const char* Name,bool Ok){Checks.Add(V(Make({{"check",Name},{"passed",Ok}})).Data);Passed&=Ok;};
    const Map Campaign=Clone(Game.Session.Data());
    const bool Reload=FParse::Param(FCommandLine::Get(),TEXT("star279-reload"));
    const FString Checkpoint=Runtime->FixtureDirectory/TEXT("star279-expected.json");
    if(Reload){FString Text;Check("exact synthetic campaign restored",FFileHelper::LoadFileToString(Text,*Checkpoint)&&Equal(V(Campaign).Data,V(Parse(Text)).Data));}
    const Map Active=Ref->Inspect();
    Check("normal gameplay activated one sky and suppressed 650 near points",B(Active,"starFieldVisible")&&I(Active,"legacyStarsSuppressed")==650);
    UStaticMeshComponent* Stars=nullptr;
    TInlineComponentArray<UStaticMeshComponent*> Parts(Ref);
    for(auto Part:Parts)if(Part->GetFName()==TEXT("InertialStarField"))Stars=Part;
    auto Mid=Stars?Cast<UMaterialInstanceDynamic>(Stars->GetMaterial(0)):nullptr;
    if(!Mid)return 7;
    Check("render-only distant draw",Stars->GetCollisionEnabled()==ECollisionEnabled::NoCollision&&!Stars->CastShadow&&!Stars->CanEverAffectNavigation()&&Stars->TranslucencySortPriority<0);
    auto Group=Runtime->Stations->Resolve(TEXT("space/."));
    TArray<UStaticMeshComponent*> Points;
    for(auto Child:Group->GetAttachChildren())if(auto M=Cast<UStaticMeshComponent>(Child))Points.Add(M);
    auto Visible=[&](){int N=0;for(auto P:Points)N+=P->IsVisible();return N;};
    Check("old geometry actually hidden",Points.Num()==650&&Visible()==0);
    const auto SavedFlight=Game.Flight.State;
    int Cases=0;bool Geometry=true,Directions=true;
    const FVector3d Ray=FVector3d(.28,.85,-.45).GetSafeNormal();
    double MaxRayError=0,MaxDepthError=0;
    for(const auto& Port:WFStellar::Locations()){
        Game.Flight.State.StellarTransfer.Reset();Game.Flight.State.Dock=Port.Id;Game.Flight.State.SceneContext=Port.Id;
        Game.Flight.State.Position=FWayfarerFlight::Port(Port.Id);
        for(double Yaw:{0.,.6,-1.7}){
            Game.Flight.State.Yaw=Yaw;
            const auto Expected=Game.NavigationRotation().Inverse().RotateVector(FVector3d(-Ray.Dot(Port.Frame.Back),Ray.Dot(Port.Frame.Right),Ray.Dot(Port.Frame.Up)));
            for(auto Eye:{FVector(0,0,160),FVector(-6000,3100,2900)}){
                const auto Plan=WFWorldReference::Read(Game,Eye);Directions&=Plan.Valid;
                for(auto Rotation:{FRotator(0,0,0),FRotator(-28,117,15)}){
                    const auto View=Rotation.Quaternion();Ref->Apply(Plan,Eye,View,76,16.f/9);
                    const auto WorldRay=View.RotateVector(View.UnrotateVector(Expected));
                    FVector Recovered;
                    for(int I=0;I<3;++I){
                        const FName Key=I==0?TEXT("SystemX"):I==1?TEXT("SystemY"):TEXT("SystemZ");
                        const auto Axis=Mid->K2_GetVectorParameterValue(Key);
                        Recovered[I]=FVector(Axis.R,Axis.G,Axis.B).Dot(WorldRay);
                    }
                    MaxRayError=FMath::Max(MaxRayError,(Recovered-Ray).Size());
                    const FVector Plane=View.UnrotateVector(Stars->GetComponentLocation()-Eye);
                    MaxDepthError=FMath::Max(MaxDepthError,(Plane-FVector(20000000,0,0)).Size());
                    Geometry&=Plane.X>View.UnrotateVector(Ref->GetActorLocation()-Eye).X&&Stars->IsVisible()&&Visible()==0;
                    ++Cases;
                }
            }
        }
    }
    Game.Flight.State=SavedFlight;
    Check("port basis and free camera recover fixed catalog direction",Directions&&MaxRayError<1.e-6&&Cases==60);
    Check("stars behind body plane with either camera and through all attitudes",Geometry&&MaxDepthError<.01);
    const auto Plan=WFWorldReference::Read(Game,FVector::ZeroVector);auto Bad=Plan;Bad.Valid=false;
    Ref->Apply(Bad,FVector::ZeroVector,FQuat::Identity,76,16.f/9);
    Check("invalid frame restores original points",!Stars->IsVisible()&&Visible()==650);
    if(Points.IsEmpty())return 8;
    Points[0]->SetVisibility(false);
    Ref->Apply(Plan,FVector::ZeroVector,FQuat::Identity,76,16.f/9);
    Ref->Apply(Bad,FVector::ZeroVector,FQuat::Identity,76,16.f/9);
    Check("fallback preserves individually hidden point",Visible()==649&&!Points[0]->IsVisible());
    Points[0]->SetVisibility(true);
    Ref->Apply(Plan,FVector::ZeroVector,FQuat::Identity,76,16.f/9);Ref->Destroy();
    Check("destroy restores original visibility",Visible()==650);
    Check("camera and presentation did not mutate campaign",Equal(V(Campaign).Data,V(Game.Session.Data()).Data));
    if(!Reload){Check("first process saves isolated campaign",Game.PrepareExit()&&FFileHelper::SaveStringToFile(Json(Game.Session.Data()),*Checkpoint));}
    const auto Result=Make({{"passed",Passed},{"cases",Cases},{"checks",Checks},{"maxRayVectorError",MaxRayError},{"maxDepthErrorCm",MaxDepthError},{"gpuVerified",false},{"reload",Reload}});
    FFileHelper::SaveStringToFile(Json(Result),*(Runtime->FixtureDirectory/(Reload?TEXT("star279-reload.json"):TEXT("star279-first.json"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    Player->Runtime=nullptr;Runtime->Game.Reset();Runtime->Save.Reset();
    return Passed?0:9;
}
