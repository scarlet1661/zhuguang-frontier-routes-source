#pragma once
#include "Widgets/SCompoundWidget.h"
#include "WayfarerData.h"
#include "Styling/SlateBrush.h"
#include "UObject/StrongObjectPtr.h"
#include "Engine/TextureRenderTarget2D.h"
class FPreviewScene;
class USceneCaptureComponent2D;

// One bounded offscreen view, shared by future component and ship recipes.
class SWayfarerModelPreview : public SCompoundWidget
{
public:
    SLATE_BEGIN_ARGS(SWayfarerModelPreview){}
        SLATE_ARGUMENT(FString,AssetPath)
        SLATE_ARGUMENT(FSlateFontInfo,Font)
    SLATE_END_ARGS()
    void Construct(const FArguments& Args);
    WFData::Map Inspect()const{return WFData::Make({{"loaded",Capture!=nullptr},{"active",bool(Target)},{"captures",Captures},{"yaw",Yaw},{"pitch",Pitch},{"zoom",Zoom}});}
    void Suspend();
    void Resume();
    virtual ~SWayfarerModelPreview() override;
    virtual void Tick(const FGeometry&,double CurrentTime,float DeltaTime) override;
    virtual FReply OnMouseButtonDown(const FGeometry&,const FPointerEvent&) override;
    virtual FReply OnMouseButtonUp(const FGeometry&,const FPointerEvent&) override;
    virtual FReply OnMouseMove(const FGeometry&,const FPointerEvent&) override;
    virtual FReply OnMouseWheel(const FGeometry&,const FPointerEvent&) override;
private:
    TUniquePtr<FPreviewScene> Scene;
    TStrongObjectPtr<UTextureRenderTarget2D> Target;
    USceneCaptureComponent2D* Capture=nullptr;
    FSlateBrush Brush;
    FVector Center=FVector::ZeroVector;
    float Radius=100,Yaw=-35,Pitch=18,Zoom=1;
    double LastCapture=-1;
    int32 Captures=0;
    bool Dirty=true;
};
