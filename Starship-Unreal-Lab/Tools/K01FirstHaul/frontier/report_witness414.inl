    if(Runtime.IsValid() && Runtime->Game && Runtime->Game->ReportOpen && Arg==TEXT("reject415")){
        Packet->SetBoolField(TEXT("privacy415"),!ReportDraft.IsEmpty()&&!Runtime->ReportSaved&&
            Runtime->ReportError==TEXT("请删去路径、联系方式或密钥"));
    }
    // Synthetic inputs only. No caller-supplied payload, UI automation or external destination.
    if(Op==TEXT("state")&&Note413.IsValid()){
        if(Arg==TEXT("fieldMail415"))Note413->SetText(FText::FromString(TEXT("placeholder@example.invalid")));
        if(Arg==TEXT("fieldPath415"))Note413->SetText(FText::FromString(TEXT("X:/sample.png")));
        if(Arg==TEXT("fieldAuth415"))Note413->SetText(FText::FromString(TEXT("password")));
    }
// Only in the instrumented offscreen twin. Use a dedicated virtual user and
// this widget's window. Never send hardware events, activate or focus a window.
    if(Op==TEXT("state") && Arg==TEXT("cut414") && Pad414.IsValid()){
        // ObserveHaul is called by the parent's Tick, before the children
        // paint into this frame's grid. Route only after the grid is complete.
        // Captures must outlive the route. Removing our own delegate would
        // destroy the packet (and button references) inside the callback.
        if(!DeferredPointer.IsValid()){
            DeferredPointer=FSlateApplication::Get().OnPostTick().AddSPLambda(this,[this](float){
                if(DeferredPadPress){
                    auto SendToPad=MoveTemp(DeferredPadPress);
                    DeferredPadPress=nullptr;
                    SendToPad();
                }
            });
        }
        DeferredPadPress=[this,In,Packet](){
            auto TargetPad=Pad414;
            auto& SlateApp=FSlateApplication::Get();
            auto Reading=Make({{"shown",TargetPad.IsValid()}});
            Packet->SetObjectField(TEXT("cut414"),Reading);
            if(TargetPad){
                const auto PadGeo=TargetPad->GetCachedGeometry();
                const FVector2D PadSize(PadGeo.GetLocalSize());
                auto PadWindow=SlateApp.FindWidgetWindow(TargetPad.ToSharedRef());
                if(PadWindow){
                    if(!MiniUser)MiniUser=SlateApp.FindOrCreateVirtualUser(17);
                    auto SlatePerson=SlateApp.GetUser(MiniUser->GetUserIndex());
                    if(SlatePerson&&SlatePerson->IsVirtualUser()){
                        constexpr uint32 Finger=39;
                        const FString Gesture414=S(In,"gesture");
                        const FKey KeyPad=EKeys::LeftMouseButton;
                        FVector2D PointOnPad(PadGeo.LocalToAbsolute(FVector2D(N(In,"sx")*PadSize.X,N(In,"sy")*PadSize.Y)));
                        auto CropHits414=PadWindow->GetHittestGrid().GetBubblePath(PointOnPad,0.f,false);
                        FWidgetPath PathPad{MakeArrayView(CropHits414)};
                        const bool bHitsCrop414=PathPad.IsValid()&&PathPad.ContainsWidget(TargetPad.Get());
                        const bool bHeld414=SlatePerson->HasCapture(Finger);
                        const bool bCropDown414=Gesture414==TEXT("down"), bCropMove414=Gesture414==TEXT("move");
                        TSet<FKey> PadPressed;
                        if(bCropDown414||bCropMove414)PadPressed.Add(KeyPad);
                        if(bCropDown414)MiniLast=PointOnPad;
                        FPointerEvent PadEvent(INPUTDEVICEID_NONE,Finger,PointOnPad,MiniLast,PadPressed,
                            bCropMove414?EKeys::Invalid:KeyPad,
                            0.f,FModifierKeysState(),TOptional<int32>(MiniUser->GetUserIndex()));
                        bool bCropHandled414=false;
                        if(PadEvent.GetUserIndex()==MiniUser->GetUserIndex()){
                            if(bCropDown414&&bHitsCrop414)bCropHandled414=SlateApp.RoutePointerDownEvent(PathPad,PadEvent).IsEventHandled();
                            else if(bCropMove414&&bHeld414)bCropHandled414=SlateApp.RoutePointerMoveEvent(PathPad,PadEvent,false);
                            else if(Gesture414==TEXT("up")&&bHeld414)bCropHandled414=SlateApp.RoutePointerUpEvent(PathPad,PadEvent).IsEventHandled();
                            else if(Gesture414==TEXT("lost")&&bHeld414){SlatePerson->ReleaseCapture(Finger);bCropHandled414=true;}
                        }
                        MiniLast=PointOnPad;
                        Packet->SetObjectField(TEXT("cut414"),Make({{"shown",true},{"user",MiniUser->GetUserIndex()},
                            {"eventUser",int32(PadEvent.GetUserIndex())},{"hit",bHitsCrop414},{"handled",bCropHandled414},
                            {"before",bHeld414},{"held",SlatePerson->HasCapture(Finger)},{"w",PadSize.X},{"h",PadSize.Y},
                            {"x",Clip413.Min.X},{"y",Clip413.Min.Y},{"width",Clip413.Width()},{"height",Clip413.Height()}}));
                    }
                }
            }
            FirstHaulObserver::State(Packet);
        };
        return;
    }
