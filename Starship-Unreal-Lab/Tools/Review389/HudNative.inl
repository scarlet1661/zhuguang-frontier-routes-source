    Map VerifyFocus389(){
        using namespace WFPursuit;
        auto& R=*Runtime;const auto Saved=Json(R.Game->Session.Data());const bool Started=R.Game->Started;
        int Calls=0;
        auto Legacy=StaticCastSharedRef<SButton>(BenchButton(TEXT("focus389:legacy"),TEXT("legacy"),[&Calls](){++Calls;}));
        const auto Geo=FGeometry::MakeRoot(FVector2D(180,47),FSlateLayoutTransform());
        const FVector2D Inside(60,20),Outside(300,200);
        const FPointerEvent Down(0,Inside,Inside,TSet<FKey>{EKeys::LeftMouseButton},EKeys::LeftMouseButton,0,FModifierKeysState());
        const FPointerEvent Leave(0,Outside,Inside,TSet<FKey>{EKeys::LeftMouseButton},EKeys::Invalid,0,FModifierKeysState());
        const FPointerEvent Up(0,Outside,Outside,TSet<FKey>{},EKeys::LeftMouseButton,0,FModifierKeysState());
        Legacy->OnMouseEnter(Geo,Down);Legacy->OnMouseButtonDown(Geo,Down);Legacy->OnMouseLeave(Leave);Legacy->OnMouseButtonUp(Geo,Up);
        bool Cancelled=Calls==0&&!Legacy->IsPressed(),OldEligible=Legacy->SupportsKeyboardFocus();
        for(FKey Key:{EKeys::Enter,EKeys::SpaceBar}){FKeyEvent Event(Key,FModifierKeysState(),0,false,0,0);Legacy->OnKeyDown(Geo,Event);Legacy->OnKeyUp(Geo,Event);}
        bool OldAccepts=Calls==2; // Native button behavior only; OS/Slate focus routing is tested in Shipping.
        auto Fixed=StaticCastSharedRef<SButton>(BenchButton(TEXT("focus389:fixed"),TEXT("fixed"),[&Calls](){++Calls;},true,false,false,false,EBenchControl::Action,17,false));
        Fixed->OnMouseEnter(Geo,Down);Fixed->OnMouseButtonDown(Geo,Down);Fixed->OnMouseLeave(Leave);Fixed->OnMouseButtonUp(Geo,Up);
        bool SafeCancel=Calls==2&&!Fixed->IsPressed()&&!Fixed->SupportsKeyboardFocus();
        auto Normal=StaticCastSharedRef<SButton>(Button(TEXT("normal"),[](){}));
        bool Defaults=Legacy->SupportsKeyboardFocus()&&Normal->SupportsKeyboardFocus();
        bool Patch=true,OldPractice=true,SpacePass=true;int Inspected=0;
        R.Game->Started=false;
        for(const FString Profile:{TEXT("patch"),TEXT("limp"),TEXT("shield"),TEXT("light")}){
            R.StartPursuitPractice(Profile);Rebuild();
            if(Profile==TEXT("patch")){auto& P=R.PursuitPractice.GetValue();P.Run.TwinDrive->FirstShot=EResult::HullHit;P.Run.TwinDrive->Port=.3884;RefreshStructure();}
            for(const auto& Pair:AuditButtons)if(Pair.Key.StartsWith(TEXT("practice:"))||Pair.Key.StartsWith(TEXT("patch:")))if(auto W=Pair.Value.Pin()){
                ++Inspected;if(Profile==TEXT("patch"))Patch&=!W->SupportsKeyboardFocus();else OldPractice&=!W->SupportsKeyboardFocus();
            }
            for(FKey Key:{EKeys::Enter,EKeys::SpaceBar})SpacePass&=!OnPreviewKeyDown(Geo,FKeyEvent(Key,FModifierKeysState(),0,false,0,0)).IsEventHandled();
            R.EndPursuitPractice();
        }
        R.Game->Started=Started;Rebuild();bool Preserved=Saved==Json(R.Game->Session.Data());
        return Make({{"passed",Cancelled&&OldEligible&&OldAccepts&&SafeCancel&&Defaults&&Patch&&OldPractice&&SpacePass&&Inspected>10&&Preserved},
            {"nativeCancelNoClick",Cancelled},{"legacyEligibleForFocus",OldEligible},{"legacyAcceptKeysExecute",OldAccepts},
            {"fixedCancelAndNoFocus",SafeCancel},{"normalButtonsRetainKeyboard",Defaults},{"patchButtonsNonFocusable",Patch},{"legacyPracticeNonFocusable",OldPractice},
            {"previewPassesSpaceEnter",SpacePass},{"inspectedCommandWidgets",Inspected},{"campaignPreserved",Preserved},{"fullSlateRoutingTested",false}});
    }
