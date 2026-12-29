// Geometry is the scaled image itself. A drag is expressed in this view,
// then mapped back through any previous crop into the full source pixels.
class SFrameCut414 final : public SLeafWidget {
    FVector2f Start414=FVector2f::ZeroVector,End414=FVector2f::ZeroVector;
    TFunction<void(FVector2f,FVector2f)> Apply414;
    bool Drag414=false;
    static FVector2f Unit414(const FGeometry& G,const FPointerEvent& E){
        const auto Here=FVector2f(G.AbsoluteToLocal(E.GetScreenSpacePosition()));
        const auto Size=FVector2f(G.GetLocalSize());
        return {FMath::Clamp(Here.X/FMath::Max(1.f,Size.X),0.f,1.f),
                FMath::Clamp(Here.Y/FMath::Max(1.f,Size.Y),0.f,1.f)};
    }
public:
    SLATE_BEGIN_ARGS(SFrameCut414){}
    SLATE_END_ARGS()
    void Construct(const FArguments&,TFunction<void(FVector2f,FVector2f)> InApply){
        Apply414=MoveTemp(InApply);SetCanTick(false);
    }
    FVector2D ComputeDesiredSize(float)const override{return FVector2D::ZeroVector;}
    FCursorReply OnCursorQuery(const FGeometry&,const FPointerEvent&)const override{
        return FCursorReply::Cursor(EMouseCursor::Crosshairs);
    }
    FReply OnMouseButtonDown(const FGeometry& G,const FPointerEvent& E)override{
        if(E.GetEffectingButton()!=EKeys::LeftMouseButton||Drag414)return FReply::Unhandled();
        Start414=End414=Unit414(G,E);Drag414=true;Invalidate(EInvalidateWidgetReason::Paint);
        return FReply::Handled().CaptureMouse(SharedThis(this));
    }
    FReply OnMouseMove(const FGeometry& G,const FPointerEvent& E)override{
        if(!Drag414||!HasMouseCaptureByUser(E.GetUserIndex(),E.GetPointerIndex()))return FReply::Unhandled();
        End414=Unit414(G,E);Invalidate(EInvalidateWidgetReason::Paint);
        return FReply::Handled();
    }
    FReply OnMouseButtonUp(const FGeometry& G,const FPointerEvent& E)override{
        if(E.GetEffectingButton()!=EKeys::LeftMouseButton||!Drag414||
            !HasMouseCaptureByUser(E.GetUserIndex(),E.GetPointerIndex()))return FReply::Unhandled();
        Drag414=false;End414=Unit414(G,E);Invalidate(EInvalidateWidgetReason::Paint);
        if(FMath::Abs(End414.X-Start414.X)>.025f&&FMath::Abs(End414.Y-Start414.Y)>.025f)
            Apply414(Start414,End414);
        return FReply::Handled().ReleaseMouseCapture();
    }
    void OnMouseCaptureLost(const FCaptureLostEvent& Event)override{
        Drag414=false;Invalidate(EInvalidateWidgetReason::Paint);SLeafWidget::OnMouseCaptureLost(Event);
    }
    int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Elements,
                  int32 Layer,const FWidgetStyle&,bool)const override{
        if(!Drag414)return Layer;
        const FVector2f Span(G.GetLocalSize());
        const auto P=Start414*Span,Q=End414*Span;
        TArray<FVector2f> Outline{P,{P.X,Q.Y},Q,{Q.X,P.Y},P};
        FSlateDrawElement::MakeLines(Elements,Layer+1,G.ToPaintGeometry(),Outline,ESlateDrawEffect::None,
            FLinearColor::Black,true,4.f);
        FSlateDrawElement::MakeLines(Elements,Layer+2,G.ToPaintGeometry(),Outline,ESlateDrawEffect::None,
            FLinearColor(1.f,.5f,.15f,1.f),true,2.f);
        return Layer+2;
    }
};
