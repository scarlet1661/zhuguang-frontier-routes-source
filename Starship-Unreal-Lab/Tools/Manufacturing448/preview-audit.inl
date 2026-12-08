    Map AuditManufacturingPreview(bool Exercise){
        if(!WFPackageAudit::Requested()||!FactoryPreview446)return Make({{"passed",false}});
        auto Target=FactoryPreview446.ToSharedRef();const auto Geo=Target->GetCachedGeometry();
        const auto Pos=Geo.LocalToAbsolute(Geo.GetLocalSize()*.5f);
        auto& App=FSlateApplication::Get();const auto Path=App.LocateWindowUnderMouse(Pos,App.GetInteractiveTopLevelWindows());
        bool Hit=false;for(int J=0;J<Path.Widgets.Num();++J)Hit|=Path.Widgets[J].Widget==Target;
        const auto Before=FactoryPreview446->Inspect();const auto State=Json(Runtime->Game->Session.Data());
        const auto Rotation=Runtime->GetWorld()->GetFirstPlayerController()->GetControlRotation();
        bool Routed=true;
        if(Exercise&&Hit){
            const FVector2D End=Pos+FVector2D(65,20);
            App.ProcessMouseMoveEvent(FPointerEvent(0,Pos,Pos,TSet<FKey>{},EKeys::Invalid,0,FModifierKeysState()),false);
            Routed&=App.ProcessMouseButtonDownEvent(nullptr,FPointerEvent(0,Pos,Pos,TSet<FKey>{EKeys::LeftMouseButton},EKeys::LeftMouseButton,0,FModifierKeysState()));
            App.ProcessMouseMoveEvent(FPointerEvent(0,End,Pos,TSet<FKey>{EKeys::LeftMouseButton},EKeys::Invalid,0,FModifierKeysState()),false);
            Routed&=App.ProcessMouseButtonUpEvent(FPointerEvent(0,End,End,TSet<FKey>{},EKeys::LeftMouseButton,0,FModifierKeysState()));
            Routed&=App.ProcessMouseWheelOrGestureEvent(FPointerEvent(0,End,End,TSet<FKey>{},EKeys::Invalid,1,FModifierKeysState()),nullptr);
        }
        auto Result=FactoryPreview446->Inspect();Set(Result,"hit",Hit);Set(Result,"before",Before);
        Set(Result,"passed",Hit&&B(Result,"loaded")&&B(Result,"active")&&Geo.GetLocalSize().X>100&&Geo.GetLocalSize().Y>100&&
            FMath::IsNearlyEqual(Geo.GetLocalSize().X/Geo.GetLocalSize().Y,4./3.,.01)&&Routed&&
            (!Exercise||(N(Result,"yaw")!=N(Before,"yaw")&&N(Result,"zoom")!=N(Before,"zoom")&&!Target->HasMouseCapture()))&&
            State==Json(Runtime->Game->Session.Data())&&Rotation.Equals(Runtime->GetWorld()->GetFirstPlayerController()->GetControlRotation(),.001));
        Set(Result,"width",Geo.GetAbsoluteSize().X);Set(Result,"height",Geo.GetAbsoluteSize().Y);return Result;
    }
