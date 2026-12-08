#include "Turret250Preview.h"
#include "Modules/ModuleManager.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/DecalActor.h"
#include "Engine/RectLight.h"
#include "Engine/SceneCapture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/RectLightComponent.h"
#include "Components/DecalComponent.h"
#include "EngineUtils.h"
#include "AssetCompilingManager.h"
#include "ShaderCompiler.h"
#include "ContentStreaming.h"
#include "RenderingThread.h"
#include "RHICommandList.h"
#include "SceneInterface.h"
#include "ImageUtils.h"
#include "Misc/App.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Misc/ScopeExit.h"
#include "Misc/CoreDelegates.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/SWindow.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"
IMPLEMENT_MODULE(FDefaultModuleImpl,Turret250Preview)
UTurret250PreviewCommandlet::UTurret250PreviewCommandlet(){IsClient=true;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UTurret250PreviewCommandlet::Main(const FString& Params)
{
    const auto Cmd=FCommandLine::Get();
    if(!IsRunningCommandlet()||!FParse::Param(Cmd,TEXT("RenderOffScreen"))||!FParse::Param(Cmd,TEXT("AllowCommandletRendering"))||FParse::Param(Cmd,TEXT("nullrhi"))||!FPaths::FileExists(FPaths::ProjectDir()/TEXT("turret250-marker.json")))return 2;
    if(FSlateApplication::IsInitialized()){
        if(!FSlateApplication::Get().IsRenderingOffScreen())return 3;
        for(const auto& W:FSlateApplication::Get().GetTopLevelWindows())if(W->GetNativeWindow().IsValid()&&W->GetNativeWindow()->GetOSWindowHandle())return 3;
    }
    const FString Out=FPaths::ProjectDir()/TEXT("GPU250")/(FDateTime::Now().ToString(TEXT("%Y%m%d-%H%M%S"))+TEXT("-")+FGuid::NewGuid().ToString().Left(8));IFileManager::Get().MakeDirectory(*Out,true);
    auto Previous=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){FlushRenderingCommands();W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
    FString Error;if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Turret250/Assembly"),TRAVEL_Absolute),nullptr,Error))return 4;
    auto World=Instance->GetWorld();TMap<FString,AStaticMeshActor*> Parts;TArray<ADecalActor*> Decals;TArray<AActor*> Remove;
    for(TActorIterator<AActor> It(World);It;++It){auto Label=It->GetActorLabel();if(Label.StartsWith(TEXT("T250_T1_"))||Label.StartsWith(TEXT("D250_T1_")))Remove.Add(*It);if(Label.StartsWith(TEXT("T250_T2_")))Parts.Add(Label.RightChop(8),CastChecked<AStaticMeshActor>(*It));if(Label.StartsWith(TEXT("D250_T2_")))Decals.Add(CastChecked<ADecalActor>(*It));}
    for(auto A:Remove)A->Destroy();if(Parts.Num()!=5||Decals.Num()!=3)return 5;
    FVector Base=Parts[TEXT("base")]->GetActorLocation();FVector Centre=Base+FVector(60,0,55);
    for(const auto& P:Parts)P.Value->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    const FVector Offsets[]={FVector(600,-700,850),FVector(-650,600,450),FVector(550,800,150)};const float Intensities[]={700,450,280};
    for(int I=0;I<3;I++){auto L=World->SpawnActor<ARectLight>();auto C=CastChecked<URectLightComponent>(L->GetLightComponent());C->SetMobility(EComponentMobility::Movable);L->SetActorLocation(Centre+Offsets[I]);L->SetActorRotation((-Offsets[I]).Rotation());C->SetIntensityUnits(ELightUnits::Candelas);C->SetIntensity(Intensities[I]);C->SetAttenuationRadius(2500);C->SetSourceWidth(500);C->SetSourceHeight(500);}
    FAssetCompilingManager::Get().FinishAllCompilation();if(GShaderCompilingManager)GShaderCompilingManager->FinishAllCompilation();FlushAsyncLoading();World->UpdateWorldComponents(false,false);FlushRenderingCommands();
    auto Actor=World->SpawnActor<ASceneCapture2D>();auto Capture=Actor->GetCaptureComponent2D();Capture->bCaptureEveryFrame=false;Capture->bCaptureOnMovement=false;Capture->bAlwaysPersistRenderingState=true;Capture->CaptureSource=ESceneCaptureSource::SCS_FinalColorLDR;Capture->FOVAngle=60;Capture->ShowFlags.SetTemporalAA(true);
    auto& PP=Capture->PostProcessSettings;Capture->PostProcessBlendWeight=1;PP.bOverride_AutoExposureMethod=true;PP.AutoExposureMethod=AEM_Manual;PP.bOverride_AutoExposureApplyPhysicalCameraExposure=true;PP.AutoExposureApplyPhysicalCameraExposure=false;PP.bOverride_AutoExposureBias=true;PP.AutoExposureBias=0;PP.bOverride_BloomIntensity=true;PP.BloomIntensity=.08;
    PP.bOverride_DynamicGlobalIlluminationMethod=true;PP.DynamicGlobalIlluminationMethod=EDynamicGlobalIlluminationMethod::Lumen;PP.bOverride_ReflectionMethod=true;PP.ReflectionMethod=EReflectionMethod::Lumen;PP.bOverride_LumenSurfaceCacheResolution=true;PP.LumenSurfaceCacheResolution=1;
    constexpr int Width=1600,Height=900;auto Target=NewObject<UTextureRenderTarget2D>(Actor);Target->RenderTargetFormat=RTF_RGBA8;Target->InitAutoFormat(Width,Height);Target->TargetGamma=2.2f;Target->UpdateResourceImmediate(true);Capture->TextureTarget=Target;TArray<TSharedPtr<FJsonValue>> Images;
    auto Shot=[&](FString Name,FVector Eye,FVector Aim,int Lod,bool Stow,bool DecalOn)->bool{
        Parts[TEXT("arm")]->SetActorRelativeRotation(FRotator(Stow?90:0,0,0));Parts[TEXT("carrier")]->SetActorRelativeRotation(FRotator(Stow?-90:0,0,0));
        for(auto& P:Parts)P.Value->GetStaticMeshComponent()->SetForcedLodModel(Lod+1);for(auto D:Decals)D->GetDecal()->SetVisibility(DecalOn);
        Actor->SetActorLocation(Eye);Actor->SetActorRotation((Aim-Eye).Rotation());IStreamingManager::Get().AddViewInformation(Eye,Width,Width/FMath::Tan(FMath::DegreesToRadians(30.f)));IStreamingManager::Get().StreamAllResources(5.f);
        for(int F=0;F<64;F++){FApp::SetDeltaTime(1./30);FApp::SetCurrentTime(FApp::GetCurrentTime()+1./30);GFrameCounter++;ENQUEUE_RENDER_COMMAND(T250Begin)([](FRHICommandListImmediate& R){GFrameNumberRenderThread++;FCoreDelegates::OnBeginFrameRT.Broadcast();});World->Tick(LEVELTICK_All,1.f/30);World->SendAllEndOfFrameUpdates();Capture->CaptureScene();auto Scene=World->Scene;ENQUEUE_RENDER_COMMAND(T250End)([Scene](FRHICommandListImmediate& R){Scene->EndFrame(R);FCoreDelegates::OnEndFrameRT.Broadcast();R.EndFrame();});FlushRenderingCommands();}
        TArray<FColor> Pixels;FReadSurfaceDataFlags Flags(RCM_UNorm);Flags.SetLinearToGamma(false);if(!Target->GameThread_GetRenderTargetResource()->ReadPixels(Pixels,Flags)||Pixels.Num()!=Width*Height)return false;
        int64 Visible=0,White=0;for(auto& P:Pixels){if(FMath::Max3(P.R,P.G,P.B)>3)Visible++;if(FMath::Min3(P.R,P.G,P.B)>250)White++;P.A=255;}if(Visible<100)return false;
        TArray64<uint8> PNG;FImageUtils::PNGCompressImageArray(Width,Height,MakeArrayView(Pixels),PNG);if(!FFileHelper::SaveArrayToFile(PNG,*(Out/(Name+TEXT(".png")))))return false;
        auto Row=MakeShared<FJsonObject>();Row->SetStringField(TEXT("file"),Name+TEXT(".png"));Row->SetNumberField(TEXT("forcedLod"),Lod);Row->SetBoolField(TEXT("stowed"),Stow);Row->SetBoolField(TEXT("decals"),DecalOn);Row->SetNumberField(TEXT("visiblePixels"),Visible);Row->SetNumberField(TEXT("nearWhitePixels"),White);Images.Add(MakeShared<FJsonValueObject>(Row));UE_LOG(LogTemp,Display,TEXT("TURRET250_FRAME %s"),*Name);return true;
    };
    for(int Lod=0;Lod<3;Lod++)if(!Shot(FString::Printf(TEXT("overview-lod%d"),Lod),Centre+FVector(430,-440,270),Centre,Lod,false,true))return 6;
    if(!Shot(TEXT("stowed"),Centre+FVector(430,-440,270),Centre,0,true,true))return 6;
    struct FClose{const TCHAR* Name;FVector Eye,Aim;};
    const FClose Views[]={{TEXT("hinge-port"),FVector(15,-220,100),FVector(0,-38,20.5)},{TEXT("hinge-stbd"),FVector(15,220,100),FVector(0,38,20.5)},{TEXT("rest-front"),FVector(240,-70,100),FVector(72,0,21)}};
    for(const auto& S:Views)for(bool On:{false,true})if(!Shot(FString(S.Name)+(On?TEXT("-on"):TEXT("-off")),Base+S.Eye,Base+S.Aim,0,false,On))return 6;
    auto Report=MakeShared<FJsonObject>();Report->SetStringField(TEXT("task"),TEXT("MAIN250"));Report->SetBoolField(TEXT("rendered"),true);Report->SetBoolField(TEXT("installed"),false);Report->SetBoolField(TEXT("fullPlayAcceptance"),false);Report->SetArrayField(TEXT("images"),Images);Report->SetStringField(TEXT("scope"),TEXT("Isolated native T2, original four K-01 MIs, controlled inspection lights, fixed LOD, deferred decal on/off. Not in-game combat or dynamic LOD acceptance."));FString Text;auto Writer=TJsonWriterFactory<>::Create(&Text);FJsonSerializer::Serialize(Report,Writer);FFileHelper::SaveStringToFile(Text,*(Out/TEXT("preview.json")));return 0;
}
