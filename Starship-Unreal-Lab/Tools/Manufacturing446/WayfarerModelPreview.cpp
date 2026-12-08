#include "WayfarerModelPreview.h"
#include "PreviewScene.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Framework/Application/SlateApplication.h"
#include "InputCoreTypes.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Text/STextBlock.h"

void SWayfarerModelPreview::Construct(const FArguments& Args)
{
    // Missing art and NullRHI never create a render world or a GPU allocation.
    ChildSlot[SNew(STextBlock).Text(FText::FromString(TEXT("模型暂不可用"))).Font(Args._Font)
        .ColorAndOpacity(FLinearColor(.55f,.6f,.65f)).Justification(ETextJustify::Center)];
    if(!FApp::CanEverRender()||Args._AssetPath.IsEmpty()||
       !FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(Args._AssetPath)))return;
    auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Args._AssetPath);
    if(!Mesh||Mesh->GetBounds().SphereRadius<=KINDA_SMALL_NUMBER)return;
    Scene=MakeUnique<FPreviewScene>(FPreviewScene::ConstructionValues().SetEditor(false)
        .SetCreatePhysicsScene(false).SetForceMipsResident(false).AllowAudioPlayback(false)
        .SetTransactional(false).SetLightBrightness(4).SetSkyBrightness(1));
    auto* Part=NewObject<UStaticMeshComponent>();Part->SetStaticMesh(Mesh);
    Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);Part->SetGenerateOverlapEvents(false);
    Part->SetCastShadow(false);Scene->AddComponent(Part,FTransform::Identity);
    Center=Mesh->GetBounds().Origin;Radius=Mesh->GetBounds().SphereRadius;
    Capture=NewObject<USceneCaptureComponent2D>();Capture->bCaptureEveryFrame=false;Capture->bCaptureOnMovement=false;
    Capture->FOVAngle=35;Capture->CaptureSource=ESceneCaptureSource::SCS_FinalColorLDR;
    Capture->PrimitiveRenderMode=ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
    Capture->ShowOnlyComponent(Part);Capture->ShowFlags.SetMotionBlur(false);Capture->ShowFlags.SetTemporalAA(false);
    Capture->ShowFlags.SetBloom(false);Capture->ShowFlags.SetDynamicShadows(false);
    Capture->PostProcessSettings.bOverride_AutoExposureMethod=true;Capture->PostProcessSettings.AutoExposureMethod=EAutoExposureMethod::AEM_Manual;
    Capture->PostProcessSettings.bOverride_AutoExposureBias=true;Capture->PostProcessSettings.AutoExposureBias=0;
    Scene->AddComponent(Capture,FTransform::Identity);
    Brush.ImageSize=FVector2D(512,384);Resume();
    ChildSlot[SNew(SImage).Image(&Brush)];
}
void SWayfarerModelPreview::Suspend()
{
    Brush.SetResourceObject(nullptr);if(Capture)Capture->TextureTarget=nullptr;
    if(Target)Target->ReleaseResource();Target.Reset();Dirty=false;
}
void SWayfarerModelPreview::Resume()
{
    if(!Capture||Target)return;
    Target.Reset(NewObject<UTextureRenderTarget2D>());Target->ClearColor=FLinearColor(.018f,.028f,.034f,1);
    Target->InitCustomFormat(512,384,PF_B8G8R8A8,false);Target->UpdateResourceImmediate(true);
    Capture->TextureTarget=Target.Get();Brush.SetResourceObject(Target.Get());Dirty=true;
}
SWayfarerModelPreview::~SWayfarerModelPreview()
{
    Suspend();Capture=nullptr;Scene.Reset();
}
void SWayfarerModelPreview::Tick(const FGeometry& Geometry,double Now,float Delta)
{
    SCompoundWidget::Tick(Geometry,Now,Delta);
    if(!Capture||!Target||!Dirty||Now-LastCapture<.05||Geometry.GetLocalSize().X<=1||Geometry.GetLocalSize().Y<=1)return;
    // 4:3 target, horizontal FOV35. Fit the bounding sphere against the smaller vertical cone.
    const float VerticalHalf=FMath::Atan(FMath::Tan(FMath::DegreesToRadians(17.5f))*.75f);
    const float Distance=Radius/FMath::Sin(VerticalHalf)*1.1f*Zoom;
    const FVector Offset=FRotator(Pitch,Yaw,0).Vector()*Distance;
    Capture->SetWorldLocationAndRotation(Center+Offset,(-Offset).Rotation());
    Capture->CaptureScene();Dirty=false;LastCapture=Now;
}
FReply SWayfarerModelPreview::OnMouseButtonDown(const FGeometry&,const FPointerEvent& Event)
{
    return Capture&&Event.GetEffectingButton()==EKeys::LeftMouseButton?FReply::Handled().CaptureMouse(SharedThis(this)):FReply::Unhandled();
}
FReply SWayfarerModelPreview::OnMouseButtonUp(const FGeometry&,const FPointerEvent& Event)
{
    if(HasMouseCapture()&&Event.GetEffectingButton()==EKeys::LeftMouseButton){
        FSlateApplication::Get().SetAllUserFocusToGameViewport();return FReply::Handled().ReleaseMouseCapture();
    }return FReply::Unhandled();
}
FReply SWayfarerModelPreview::OnMouseMove(const FGeometry&,const FPointerEvent& Event)
{
    if(!Capture||!HasMouseCapture())return FReply::Unhandled();
    const auto Delta=Event.GetCursorDelta();Yaw=FMath::UnwindDegrees(Yaw-Delta.X*.4f);
    Pitch=FMath::Clamp(Pitch+Delta.Y*.4f,-70.f,70.f);Dirty=true;return FReply::Handled();
}
FReply SWayfarerModelPreview::OnMouseWheel(const FGeometry&,const FPointerEvent& Event)
{
    if(!Capture)return FReply::Unhandled();Zoom=FMath::Clamp(Zoom*FMath::Pow(.9f,Event.GetWheelDelta()),.7f,2.5f);
    Dirty=true;return FReply::Handled();
}
