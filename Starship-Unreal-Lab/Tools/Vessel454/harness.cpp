#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerVesselInterior.h"
#include "WayfarerData.h"
#include "GameFramework/WorldSettings.h"
#include "Components/PrimitiveComponent.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Engine/OverlapResult.h"
#include "Misc/ScopeExit.h"
#include "Misc/FileHelper.h"
using namespace WFData;
namespace {
Map Read454(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return Parse(T);}
FVector Vec454(const List& L){return FVector(L[0]->AsNumber(),L[1]->AsNumber(),L[2]->AsNumber());}
FVector Transform454(const List& Rows,const FVector& V){FVector O;for(int I=0;I<3;++I){auto R=Rows[I]->AsArray();O[I]=R[0]->AsNumber()*V.X+R[1]->AsNumber()*V.Y+R[2]->AsNumber()*V.Z+R[3]->AsNumber();}return O;}
List Point454(const FVector& P){return Array({P.X,P.Y,P.Z});}
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PROCESSING268_FIXED"))!=TEXT("MAIN268")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const auto Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF454_OUT"));
    bool Passed=true;List Checks,Poses,Contacts,States,Ramps;
    auto Check=[&](const FString& Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",Name},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("VESSEL454 %s %s"),*Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN454"},{"passed",Passed},{"checks",Checks},{"poses",Poses},{"contacts",Contacts},{"states",States},{"ramps",Ramps},{"gpuVerified",false},{"installed",false},{"personalSaveAccessed",false}})),*(Out/TEXT("native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
    auto IV=UWorld::InitializationValues().AllowAudioPlayback(false).RequiresHitProxies(false).CreatePhysicsScene(true).CreateNavigation(false).CreateAISystem(false).ShouldSimulatePhysics(true);
    auto W=UWorld::CreateWorld(EWorldType::Game,false,FName(TEXT("Vessel454Physics")),nullptr,true,ERHIFeatureLevel::Num,&IV);
    if(!Check(TEXT("isolated world created"),W!=nullptr))return Finish();
    auto& Context=GEngine->CreateNewWorldContext(EWorldType::Game);Context.SetCurrentWorld(W);
    ON_SCOPE_EXIT {W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);W->DestroyWorld(false);GEngine->DestroyWorldContext(W);};
    WFVesselInterior::FScene Scene;FString Error;
    const auto Data=Read454(FPlatformMisc::GetEnvironmentVariable(TEXT("WF454_SCENE"))),Oracle=Read454(FPlatformMisc::GetEnvironmentVariable(TEXT("WF454_ORACLES")));
    if(!Check(TEXT("31 imported parts and new physical contact pieces bind"),Scene.Build(*W,Data,Error))){UE_LOG(LogTemp,Error,TEXT("%s"),*Error);return Finish();}
    W->InitializeActorsForPlay(FURL());W->BeginPlay();W->GetWorldSettings()->NotifyBeginPlay();
    auto Tick=[&](){++GFrameCounter;W->Tick(LEVELTICK_All,1.f/60.f);};Tick();
    double MaxError=0;
    for(auto O0:A(Oracle,"poses")){
        const auto O=O0->AsObject();const auto Id=S(O,"mechanism");Scene.SetMechanism(Id,N(O,"t"));Tick();double Error0=0;
        for(auto& Pair:M(O,"poses")->Values){const FString Name(Pair.Key.ToView());auto C=Scene.Part(Name);const auto T=C->GetComponentTransform();
            for(auto V0:A(M(Oracle,"vertices"),TCHAR_TO_UTF8(*Name))){const auto P=Vec454(V0->AsArray());Error0=FMath::Max(Error0,FVector::Dist(T.TransformPosition(P),Transform454(Pair.Value->AsArray(),P)));}}
        MaxError=FMath::Max(MaxError,Error0);Poses.Add(V(Make({{"id",Id},{"t",N(O,"t")},{"maxVertexErrorCm",Error0}})).Data);
        Scene.SetMechanism(Id,0);
    }
    Check(TEXT("local hierarchy matches frozen ship-space oracle within 0.02 cm"),MaxError<.02);
    TArray<UPrimitiveComponent*> Bodies;Scene.Actor()->GetComponents(Bodies);TSet<FString> Seen;
    double MinZ=1e9;bool Level=true;
    for(int I=0;I<=100;++I){const double T=I/100.;for(const auto Id:{TEXT("gear_nose"),TEXT("gear_main_left"),TEXT("gear_main_right")})Scene.SetMechanism(Id,T);Tick();List Bounds;
        for(auto& Pair:M(Oracle,"vertices")->Values){const FString Name(Pair.Key.ToView());if(!Name.StartsWith(TEXT("SM_C03_Gear_")))continue;auto C=Scene.Part(Name);FBox B(ForceInit);
            for(auto V0:Pair.Value->AsArray())B+=C->GetComponentTransform().TransformPosition(Vec454(V0->AsArray()));
            MinZ=FMath::Min(MinZ,B.Min.Z);if(Name.EndsWith(TEXT("_Pad")))Level&=C->GetUpVector().Equals(FVector::UpVector,.0001);
            if(I%10==0||I==30||I==85)Bounds.Add(V(Make({{"part",Name},{"min",Point454(B.Min)},{"max",Point454(B.Max)}})).Data);
        }
        if(!Bounds.IsEmpty())States.Add(V(Make({{"t",T},{"bounds",Bounds}})).Data);
        for(auto C:Bodies){const auto Name=C->GetName();if(!Name.StartsWith(TEXT("gear_"))||Name.Contains(TEXT("door")))continue;
            TArray<FOverlapResult> Hits;FComponentQueryParams Q(SCENE_QUERY_STAT(Vessel454Contact));Q.bTraceComplex=false;
            C->ComponentOverlapMulti(Hits,W,C->GetComponentLocation(),C->GetComponentQuat(),ECC_WorldStatic,Q);
            for(auto& H:Hits){auto Other=H.GetComponent();if(!Other)continue;const auto N0=Other->GetName();
                // Intended coaxial telescope / pad hinges are excluded; surrounding doors are not.
                if(N0.StartsWith(TEXT("gear_"))&&!N0.Contains(TEXT("door")))continue;
                const auto Key=Name+TEXT(" -> ")+N0;if(Seen.Contains(Key))continue;Seen.Add(Key);
                Contacts.Add(V(Make({{"t",T},{"part",Name},{"against",N0}})).Data);
            }
        }
    }
    Check(TEXT("gear pads stay level and no geometry falls below deployed ground"),Level&&MinZ>=-260.02);
    Check(TEXT("gear sweep does not overlap hull deck or doors"),Contacts.IsEmpty());
    Scene.SetMechanism(TEXT("cargo_door_aft"),1);
    Check(TEXT("deck flaps deploy only at deck and prevent moving an open flap"),Scene.SetMechanism(TEXT("lift_ramp_fore"),1)&&Scene.SetMechanism(TEXT("lift_ramp_aft"),1)&&!Scene.SetMechanism(TEXT("cargo_lift"),.1)&&!Scene.SetMechanism(TEXT("lift_ramp_ground"),1));
    auto CaptureRamp=[&](const FString& Id){auto C=Scene.Part(Id);List Verts;for(auto V0:A(M(Oracle,"vertices"),TCHAR_TO_UTF8(*Id)))Verts.Add(V(Point454(C->GetComponentTransform().TransformPosition(Vec454(V0->AsArray())))).Data);Ramps.Add(V(Make({{"part",Id},{"vertices",Verts}})).Data);};
    CaptureRamp(TEXT("SM_C03_CargoLift_RampFore"));CaptureRamp(TEXT("SM_C03_CargoLift_RampAft"));
    Scene.SetMechanism(TEXT("lift_ramp_fore"),0);Scene.SetMechanism(TEXT("lift_ramp_aft"),0);
    Check(TEXT("fold lift lower then ground flap deploy follows actual parent"),Scene.SetMechanism(TEXT("cargo_lift"),1)&&Scene.SetMechanism(TEXT("lift_ramp_ground"),1)&&!Scene.SetMechanism(TEXT("lift_ramp_fore"),1));
    CaptureRamp(TEXT("SM_C03_CargoLift_RampGround"));
    const auto RampT=Scene.Part(TEXT("SM_C03_CargoLift_RampGround"))->GetComponentTransform();
    Check(TEXT("ground ramp hinge includes carriage and platform travel once"),RampT.TransformPosition(FVector(-870,-440,-22)).Equals(FVector(-870,-700,-252),.02));
    Scene.SetMechanism(TEXT("lift_ramp_ground"),0);Scene.SetMechanism(TEXT("cargo_lift"),0);Scene.Clear();Tick();
    return Finish();
}
