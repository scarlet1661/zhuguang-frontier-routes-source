private:
    FDeckPress334 Press334;
    bool Position334(const FGeometry& Area334,const FPointerEvent& Event334){
        const auto Here334=Event334.GetScreenSpacePosition();
        return Press334.Check(Here334.X,Here334.Y,Area334.IsUnderLocation(Here334));
    }
public:
    void Interrupt334(){Press334.Reset();Release();}
    FReply OnMouseButtonDown(const FGeometry& Area334,const FPointerEvent& Event334)override{
        if(Event334.IsTouchEvent()||Event334.GetEffectingButton()!=EKeys::LeftMouseButton)
            return SButton::OnMouseButtonDown(Area334,Event334);
        if(Press334.User!=INDEX_NONE)return FReply::Handled();
        auto Answer334=SButton::OnMouseButtonDown(Area334,Event334);
        if(Answer334.IsEventHandled()){
            const auto Here334=Event334.GetScreenSpacePosition();
            Press334.Begin(Event334.GetUserIndex(),Event334.GetPointerIndex(),Here334.X,Here334.Y,
                FSlateApplication::Get().GetDragTriggerDistanceSquared());
        }
        return Answer334;
    }
    FReply OnMouseMove(const FGeometry& Area334,const FPointerEvent& Event334)override{
        if(!Press334.Owns(Event334.GetUserIndex(),Event334.GetPointerIndex()))
            return SButton::OnMouseMove(Area334,Event334);
        if(!Event334.IsMouseButtonDown(EKeys::LeftMouseButton)){
            Interrupt334();return FReply::Handled().ReleaseMouseCapture();
        }
        if(!Position334(Area334,Event334))Release();
        return FReply::Handled();
    }
    FReply OnMouseButtonUp(const FGeometry& Area334,const FPointerEvent& Event334)override{
        if(Event334.IsTouchEvent()||Event334.GetEffectingButton()!=EKeys::LeftMouseButton)
            return SButton::OnMouseButtonUp(Area334,Event334);
        const int32 Who334=Event334.GetUserIndex();
        const uint32 Id334=Event334.GetPointerIndex();
        if(!Press334.Owns(Who334,Id334)){
            if(HasMouseCaptureByUser(Who334,Id334))return FReply::Handled().ReleaseMouseCapture();
            return FReply::Unhandled();
        }
        const bool Trigger334=HasMouseCaptureByUser(Who334,Id334)&&Position334(Area334,Event334);
        Press334.Reset();
        if(!Trigger334){Release();return FReply::Handled().ReleaseMouseCapture();}
        return SButton::OnMouseButtonUp(Area334,Event334);
    }
    void OnMouseCaptureLost(const FCaptureLostEvent& Event334)override{
        Press334.Reset();SButton::OnMouseCaptureLost(Event334);
    }
