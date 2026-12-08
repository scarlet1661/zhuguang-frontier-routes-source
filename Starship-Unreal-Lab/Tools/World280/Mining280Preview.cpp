#include "Mining280Preview.h"
#include "Modules/ModuleManager.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/SceneCapture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Materials/MaterialInterface.h"
#include "EngineUtils.h"
#include "AssetCompilingManager.h"
#include "ShaderCompiler.h"
#include "ContentStreaming.h"
#include "RenderingThread.h"
#include "RHICommandList.h"
#include "SceneInterface.h"
#include "SceneView.h"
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
IMPLEMENT_MODULE(FDefaultModuleImpl,Mining280Preview)
UMining280PreviewCommandlet::UMining280PreviewCommandlet(){IsClient=true;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UMining280PreviewCommandlet::Main(const FString& Params)
{
    auto Cmd=FCommandLine::Get();
    if(!IsRunningCommandlet()||!FParse::Param(Cmd,TEXT("RenderOffScreen"))||!FParse::Param(Cmd,TEXT("AllowCommandletRendering"))||FParse::Param(Cmd,TEXT("nullrhi")))return 2;
    if(FSlateApplication::IsInitialized()){
        if(!FSlateApplication::Get().IsRenderingOffScreen())return 3;
        for(auto& W:FSlateApplication::Get().GetTopLevelWindows())if(W->GetNativeWindow().IsValid()&&W->GetNativeWindow()->GetOSWindowHandle())return 3;
    }
    FString Text;TSharedPtr<FJsonObject> Plan;
    if(!FFileHelper::LoadFileToString(Text,*(FPaths::ProjectDir()/TEXT("Input280/preview-plan.json")))||!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Plan))return 4;
    if(Plan->GetStringField(TEXT("task"))!=TEXT("MAIN280"))return 4;
    const FString Out=FPaths::ProjectDir()/TEXT("GPU280")/(FDateTime::Now().ToString(TEXT("%Y%m%d-%H%M%S"))+TEXT("-")+FGuid::NewGuid().ToString().Left(8));IFileManager::Get().MakeDirectory(*Out,true);
    auto Previous=GWorld;auto Instance=NewObject<UGameInstance>(GEngine);Instance->AddToRoot();Instance->InitializeStandalone();
    ON_SCOPE_EXIT{if(auto W=Instance->GetWorld()){FlushRenderingCommands();W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);Instance->Shutdown();W->DestroyWorld(false);GEngine->DestroyWorldContext(W);}Instance->RemoveFromRoot();GWorld=Previous;};
    FString Error;if(!GEngine->LoadMap(*Instance->GetWorldContext(),FURL(nullptr,TEXT("/Game/Mining280/Preview"),TRAVEL_Absolute),nullptr,Error))return 5;
    auto World=Instance->GetWorld();TMap<FString,AStaticMeshActor*> Parts;
    for(TActorIterator<AStaticMeshActor> It(World);It;++It)if(It->GetActorLabel().StartsWith(TEXT("M280_")))Parts.Add(It->GetActorLabel().RightChop(5),*It);
    if(Parts.Num()!=8)return 5;
    auto White=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Mining280/M_Silhouette.M_Silhouette"));if(!White)return 5;
    // Compile all three variants before capturing; no runtime world or saved gameplay is involved.
    for(auto& P:Parts)for(int I=0;I<3;I++){
        FString Folder=P.Key==TEXT("SM_W03_Near_NE")?TEXT("Mining280"):TEXT("Mining277");
        if(!LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/%s/%s_LOD%d"),*Folder,*P.Key,I)))return 5;
    }
    FAssetCompilingManager::Get().FinishAllCompilation();if(GShaderCompilingManager)GShaderCompilingManager->FinishAllCompilation();FlushAsyncLoading();World->UpdateWorldComponents(false,false);FlushRenderingCommands();
    auto Actor=World->SpawnActor<ASceneCapture2D>();auto Capture=Actor->GetCaptureComponent2D();Capture->bCaptureEveryFrame=false;Capture->bCaptureOnMovement=false;Capture->bAlwaysPersistRenderingState=true;Capture->CaptureSource=ESceneCaptureSource::SCS_FinalColorLDR;
    Capture->ShowFlags.SetTemporalAA(false);Capture->ShowFlags.SetAntiAliasing(false);Capture->ShowFlags.SetBloom(false);Capture->ShowFlags.SetMotionBlur(false);
    auto& PP=Capture->PostProcessSettings;Capture->PostProcessBlendWeight=1;PP.bOverride_AutoExposureMethod=true;PP.AutoExposureMethod=AEM_Manual;PP.bOverride_AutoExposureApplyPhysicalCameraExposure=true;PP.AutoExposureApplyPhysicalCameraExposure=false;PP.bOverride_AutoExposureBias=true;PP.AutoExposureBias=0;PP.bOverride_BloomIntensity=true;PP.BloomIntensity=0;
    constexpr int Width=1920,Height=1080;auto Target=NewObject<UTextureRenderTarget2D>(Actor);Target->RenderTargetFormat=RTF_RGBA8;Target->InitAutoFormat(Width,Height);Target->TargetGamma=2.2f;Target->UpdateResourceImmediate(true);Capture->TextureTarget=Target;
    TArray<TSharedPtr<FJsonValue>> Images;
    auto Vec=[](const TSharedPtr<FJsonObject>& O,const TCHAR* Key){auto A=O->GetArrayField(Key);return FVector(A[0]->AsNumber(),A[1]->AsNumber(),A[2]->AsNumber());};
    for(auto& V:Plan->GetArrayField(TEXT("shots"))){auto S=V->AsObject();FVector Eye=Vec(S,TEXT("eyeCm")),Rot=Vec(S,TEXT("rotation"));int Lod=S->GetIntegerField(TEXT("lod"));bool Mask=S->GetBoolField(TEXT("mask"));
        TArray<TSharedPtr<FJsonValue>> MeshRows;
        for(auto& P:Parts){int Use=P.Key.Contains(TEXT("Far_"))?Lod:0;FString Folder=P.Key==TEXT("SM_W03_Near_NE")?TEXT("Mining280"):TEXT("Mining277");
            auto Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/%s/%s_LOD%d"),*Folder,*P.Key,Use));auto C=P.Value->GetStaticMeshComponent();
            // Only the transient diagnostic world may switch standalone LOD assets.
            C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(Mesh);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            if(!Mesh||C->GetStaticMesh()!=Mesh)return 7;
            P.Value->SetActorLocation(FVector::ZeroVector);
            if(S->HasField(TEXT("positiveControl"))&&P.Key==TEXT("SM_W03_Far_W"))P.Value->SetActorLocation(FVector(0,0,10000));
            auto MR=MakeShared<FJsonObject>();MR->SetStringField(TEXT("part"),P.Key);MR->SetStringField(TEXT("actualAsset"),C->GetStaticMesh()->GetPathName());MR->SetNumberField(TEXT("triangles"),Mesh->GetNumTriangles(0));MeshRows.Add(MakeShared<FJsonValueObject>(MR));
            for(int I=0;I<Mesh->GetStaticMaterials().Num();I++){
                auto Slot=Mesh->GetStaticMaterials()[I].ImportedMaterialSlotName.ToString();
                const bool SampleSlot=Slot.StartsWith(TEXT("MI_W01_"))||Slot==TEXT("MI_W03_DumpRock");
                auto Mat=Mask||!SampleSlot?White:LoadObject<UMaterialInterface>(nullptr,*(TEXT("/Game/Mining274/Materials/")+Slot));
                if(!Mat)return 8;C->SetMaterial(I,Mat);
            }
        }
        Actor->SetActorLocation(Eye);Actor->SetActorRotation(FRotator(Rot.X,Rot.Y,Rot.Z));Capture->FOVAngle=S->GetNumberField(TEXT("hfov"));
        FAssetCompilingManager::Get().FinishAllCompilation();if(GShaderCompilingManager)GShaderCompilingManager->FinishAllCompilation();
        IStreamingManager::Get().AddViewInformation(Eye,Width,Width/FMath::Tan(FMath::DegreesToRadians(Capture->FOVAngle*.5f)));IStreamingManager::Get().StreamAllResources(3.f);
        for(int F=0;F<8;F++){FApp::SetDeltaTime(1./30);FApp::SetCurrentTime(FApp::GetCurrentTime()+1./30);GFrameCounter++;ENQUEUE_RENDER_COMMAND(M280Begin)([](FRHICommandListImmediate& R){GFrameNumberRenderThread++;FCoreDelegates::OnBeginFrameRT.Broadcast();});World->Tick(LEVELTICK_All,1.f/30);World->SendAllEndOfFrameUpdates();Capture->CaptureScene();auto Scene=World->Scene;ENQUEUE_RENDER_COMMAND(M280End)([Scene](FRHICommandListImmediate& R){Scene->EndFrame(R);FCoreDelegates::OnEndFrameRT.Broadcast();R.EndFrame();});FlushRenderingCommands();}
        TArray<FColor> Pixels;FReadSurfaceDataFlags Flags(RCM_UNorm);Flags.SetLinearToGamma(false);if(!Target->GameThread_GetRenderTargetResource()->ReadPixels(Pixels,Flags)||Pixels.Num()!=Width*Height)return 6;
        int64 Visible=0;for(auto& P:Pixels){if(FMath::Max3(P.R,P.G,P.B)>3)Visible++;P.A=255;}
        TArray64<uint8> PNG;FImageUtils::PNGCompressImageArray(Width,Height,MakeArrayView(Pixels),PNG);auto Name=S->GetStringField(TEXT("id"));if(!FFileHelper::SaveArrayToFile(PNG,*(Out/(Name+TEXT(".png")))))return 6;
        auto Row=MakeShared<FJsonObject>();Row->SetStringField(TEXT("file"),Name+TEXT(".png"));Row->SetNumberField(TEXT("visiblePixels"),Visible);Row->SetNumberField(TEXT("lod"),Lod);Row->SetBoolField(TEXT("mask"),Mask);Row->SetArrayField(TEXT("actualMeshes"),MeshRows);
        FMinimalViewInfo View;Capture->GetCameraView(0,View);FMatrix Projection=View.CalculateProjectionMatrix();FMatrix ViewRotation=FInverseRotationMatrix(Actor->GetActorRotation())*FMatrix(FPlane(0,0,1,0),FPlane(1,0,0,0),FPlane(0,1,0,0),FPlane(0,0,0,1));FMatrix VP=FTranslationMatrix(-Eye)*ViewRotation*Projection;
        for(const TCHAR* Key:{TEXT("pointCm"),TEXT("lowerPointCm")}){if(S->HasField(Key)){FVector2D Pos;bool Ok=FSceneView::ProjectWorldToScreen(Vec(S,Key),FIntRect(0,0,Width,Height),VP,Pos);Row->SetBoolField(FString(Key)+TEXT("Visible"),Ok);TArray<TSharedPtr<FJsonValue>> A;A.Add(MakeShared<FJsonValueNumber>(Pos.X));A.Add(MakeShared<FJsonValueNumber>(Pos.Y));Row->SetArrayField(Key,A);}}
        Images.Add(MakeShared<FJsonValueObject>(Row));UE_LOG(LogTemp,Display,TEXT("MINING280_FRAME %s"),*Name);
    }
    auto Report=MakeShared<FJsonObject>();Report->SetStringField(TEXT("task"),TEXT("MAIN280"));Report->SetBoolField(TEXT("rendered"),true);Report->SetBoolField(TEXT("fullPlayAcceptance"),false);Report->SetArrayField(TEXT("images"),Images);Report->SetStringField(TEXT("scope"),TEXT("Native isolated geometry projection and fixed LOD pairs. No AA silhouette diagnostics and diagnostic PBR; not gameplay or shipping temporal LOD acceptance."));auto Writer=TJsonWriterFactory<>::Create(&Text);FJsonSerializer::Serialize(Report,Writer);FFileHelper::SaveStringToFile(Text,*(Out/TEXT("preview.json")));return 0;
}
