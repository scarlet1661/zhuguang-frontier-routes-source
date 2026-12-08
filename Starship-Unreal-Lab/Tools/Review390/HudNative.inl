    Map VerifyInput390(){
        using namespace WFPursuit;
        auto& R=*Runtime;const auto Saved=Json(R.Game->Session.Data());const bool Started=R.Game->Started,Paused=R.Game->Paused;
        int Calls=0;const auto Geo=FGeometry::MakeRoot(FVector2D(180,47),FSlateLayoutTransform());
        const FVector2D Inside(60,20),Outside(300,200);
        const FPointerEvent Down(0,Inside,Inside,TSet<FKey>{EKeys::LeftMouseButton},EKeys::LeftMouseButton,0,FModifierKeysState());
        const FPointerEvent Leave(0,Outside,Inside,TSet<FKey>{EKeys::LeftMouseButton},EKeys::Invalid,0,FModifierKeysState());
        const FPointerEvent Up(0,Outside,Outside,TSet<FKey>{},EKeys::LeftMouseButton,0,FModifierKeysState());
        auto Old=SNew(SButton).OnClicked_Lambda([&Calls](){++Calls;return FReply::Handled();});
        Old->OnMouseButtonDoubleClick(Geo,Down);bool Negative=Old->IsPressed();Old->OnMouseLeave(Leave);Old->OnMouseButtonUp(Geo,Up);
        auto Fixed=StaticCastSharedRef<SButton>(Button(TEXT("fixed"),[&Calls](){++Calls;},true,FString(),false,false,false));
        Fixed->OnMouseButtonDoubleClick(Geo,Down);bool Guard=!Fixed->IsPressed()&&Calls==0;
        R.Game->Started=false;R.Game->Paused=true;Rebuild();bool Title=true;int Titles=0;
        for(int I=0;I<TitleButtons.Num();++I){auto W=TitleButtons[I];TitleIndex=(I+1)%TitleButtons.Num();
            W->OnMouseEnter(Geo,Down);W->OnMouseButtonDown(Geo,Down);Title&=TitleIndex==I;
            W->OnMouseLeave(Leave);W->OnMouseButtonUp(Geo,Up);Title&=!W->IsPressed();
            W->OnMouseButtonDoubleClick(Geo,Down);Title&=!W->IsPressed();++Titles;
        }
        bool Enabled=true;int Checked=0;
        for(const FString Profile:{TEXT("limp"),TEXT("shield")}){
            R.StartPursuitPractice(Profile);auto& P=R.PursuitPractice.GetValue();
            for(int State=0;State<4;++State){P.Paused=State==1||State==3;P.Run.Result=State>=2?EResult::HullHit:EResult::Pursuing;RefreshStructure();
                for(const auto& Pair:AuditButtons)if(Pair.Key==TEXT("practice:balance")||Pair.Key==TEXT("practice:fullthrust")||Pair.Key==TEXT("practice:turnaft")||Pair.Key==TEXT("practice:turnside"))if(auto W=Pair.Value.Pin()){Enabled&=W->IsEnabled()==(State==0);++Checked;}
            }R.EndPursuitPractice();
        }
        R.Game->Started=Started;R.Game->Paused=Paused;TitleIndex=0;Rebuild();bool Preserved=Saved==Json(R.Game->Session.Data());
        return Make({{"passed",Negative&&Guard&&Title&&Titles>=5&&Enabled&&Checked==16&&Preserved},{"unfixedDoubleArmsButton",Negative},{"fixedDoubleDoesNotArm",Guard},{"titlePressSelectsOutlineAndCancels",Title},{"titleButtons",Titles},{"practiceEnabledStates",Enabled},{"checkedActions",Checked},{"campaignPreserved",Preserved}});
    }
