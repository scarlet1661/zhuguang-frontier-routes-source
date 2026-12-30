    // Volume, on the same sheet as the keys and reached from the same two places: the title's settings and the pause panel.
    // Lines 0 to 3 are the levels, 4 puts them back, 5 leaves.
    bool SoundDesk117=false;
    int32 SoundLine117=0;
    void ShowSound117(){FromTitle329=TitleIndex;SoundDesk117=true;SoundLine117=0;Rebuild();}
    void LeaveSound117(){
        SoundDesk117=false;TakeFocus329=false;Rebuild();
        if(TitleSettings&&TitleActions.Num()){
            TitleIndex=FMath::Clamp(FromTitle329,0,TitleActions.Num()-1);TitlePendingFocus=true;
        }
    }
    void PressSound117(int32 I){
        SoundLine117=I;
        if(I==5)LeaveSound117();
        else WFSound117::Edit(I==4?-1:I,0);
    }
    bool EditSound117(const FKeyEvent& Event){
        if(!SoundDesk117)return false;
        const auto Press=Event.GetKey();
        if(Press==EKeys::Left||Press==EKeys::Right){
            const int32 By=Press==EKeys::Right?1:-1;
            if(SoundLine117>3)return true;
            if(Event.IsRepeat())WFSound117::Slide(SoundLine117,float(WFSound117::Level(SoundLine117)+5*By));    // held down: written once, afterwards
            else WFSound117::Edit(SoundLine117,By);
            return true;
        }
        if(Event.IsRepeat())return true;
        if(Press==EKeys::Escape)LeaveSound117();
        else if(Press==EKeys::Enter||Press==EKeys::SpaceBar)PressSound117(SoundLine117);
        else if(Press==EKeys::Up||Press==EKeys::Down||Press==EKeys::Tab){
            WFSound117::Commit();
            SoundLine117=(SoundLine117+(Press==EKeys::Up||(Press==EKeys::Tab&&Event.IsShiftDown())?5:1))%6;
        }
        return true;
    }
    void DrawSound117(){
        TitlePendingFocus=false;TitleButtons.Reset();TitleActions.Reset();TakeFocus329=true;
        BenchActions.Reset();BenchEnter=nullptr;
        static const FSlateRoundedBoxBrush Ground(FLinearColor::White,5.f);
        static const FSliderStyle Rail=FSliderStyle()
            .SetNormalBarImage(FSlateRoundedBoxBrush(FLinearColor(.58f,.65f,.70f,1.f)))
            .SetHoveredBarImage(FSlateRoundedBoxBrush(FLinearColor::White))
            .SetNormalThumbImage(FSlateRoundedBoxBrush(FLinearColor::White,FVector2f(18.f,18.f)))
            .SetHoveredThumbImage(FSlateRoundedBoxBrush(FLinearColor::White,FVector2f(18.f,18.f)))
            .SetBarThickness(4.f);
        const auto* White=FCoreStyle::Get().GetBrush("WhiteBrush");
        // Grey is what cannot be heard: a muted line, and all of them under a muted first one.
        auto Tone=[](int32 I){return FSlateColor(WFSound117::Quiet(I)||WFSound117::Quiet(0)?WFBenchColor::Muted:WFBenchColor::Amber);};
        auto Name=[this](int32 I,const TCHAR* Text){
            return SNew(STextBlock).Text(FText::FromString(Text)).Font(Style(20))
                .ColorAndOpacity_Lambda([this,I](){return FSlateColor(SoundLine117==I?WFBenchColor::Amber:WFBenchColor::Text);});
        };
        auto Marked=[this,White](int32 I,TSharedRef<SWidget> Body){
            return SNew(SOverlay)+SOverlay::Slot()[Body]
                +SOverlay::Slot().HAlign(HAlign_Left)[SNew(SBox).WidthOverride(3.f)[SNew(SImage).Image(White).ColorAndOpacity(WFBenchColor::Amber)
                    .Visibility_Lambda([this,I](){return SoundLine117==I?EVisibility::HitTestInvisible:EVisibility::Collapsed;})]];
        };
        auto Press=[this](const FString& Id,TSharedRef<SWidget> Face,TFunction<void()> Do,float Wide,float High,FMargin Space=FMargin(0)){
            auto Widget=SNew(SButton).IsFocusable(false).ContentPadding(Space).HAlign(HAlign_Fill).VAlign(VAlign_Fill)
                .ButtonStyle(&WFBenchColor::Style(WFBenchColor::EControl::Action,false,false,false))
                .OnClicked_Lambda([Do](){Do();return FReply::Handled();})[Face];
            if(WFPackageAudit::Requested())AuditButtons.Add(Id,Widget);
            return SNew(SBox).WidthOverride(Wide).HeightOverride(High)[Widget];
        };
        auto Sign=[this](const TCHAR* Text){return SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)[WatchLabel(Text,22,WFBenchColor::Text)];};
        auto Row=[&](int32 I,const FString& Id,const TCHAR* Caption){
            auto Line=SNew(SHorizontalBox);
            Line->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[Name(I,Caption)];
            Line->AddSlot().AutoWidth().VAlign(VAlign_Center)
                [Press(Id+TEXT(".minus"),Sign(TEXT("-")),[this,I](){SoundLine117=I;WFSound117::Edit(I,-1);},56,48)];
            Line->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(20,0)[SNew(SBox).WidthOverride(560).HeightOverride(48)
                [SNew(SSlider).MinValue(0.f).MaxValue(100.f).StepSize(5.f).IsFocusable(false).Style(&Rail).SliderBarColor(WFBenchColor::Secondary)
                .SliderHandleColor_Lambda([Tone,I](){return Tone(I);})
                .Value_Lambda([I](){return float(WFSound117::Level(I));})
                .OnValueChanged_Lambda([this,I](float V){SoundLine117=I;WFSound117::Slide(I,V);})
                .OnMouseCaptureEnd_Lambda([](){WFSound117::Commit();})]];
            Line->AddSlot().AutoWidth().VAlign(VAlign_Center)
                [Press(Id+TEXT(".plus"),Sign(TEXT("+")),[this,I](){SoundLine117=I;WFSound117::Edit(I,1);},56,48)];
            Line->AddSlot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(122).HAlign(HAlign_Center)
                [SNew(STextBlock).Text_Lambda([this,I](){return T(FString::Printf(TEXT("%d%%"),WFSound117::Level(I)));}).Font(Style(21))
                .ColorAndOpacity_Lambda([Tone,I](){return Tone(I);})]];
            Line->AddSlot().AutoWidth().VAlign(VAlign_Center)[Press(Id+TEXT(".mute"),
                SNew(SBorder).BorderImage(&Ground).HAlign(HAlign_Center).VAlign(VAlign_Center)
                .BorderBackgroundColor_Lambda([I](){return FSlateColor(WFSound117::Quiet(I)?WFBenchColor::Amber:FLinearColor::Transparent);})
                [SNew(STextBlock).Text_Lambda([this,I](){return T(WFSound117::Quiet(I)?TEXT("取消静音"):TEXT("静音"));}).Font(Style(19))
                .ColorAndOpacity_Lambda([I](){return FSlateColor(WFSound117::Quiet(I)?WFBenchColor::OnAmber:WFBenchColor::Text);})],
                [this,I](){PressSound117(I);},142,48)];
            return Marked(I,SNew(SBox).HeightOverride(80)[SNew(SBorder).BorderImage(&Ground).BorderBackgroundColor(Ink298(TEXT("eeedf017")))
                .Padding(FMargin(19,0)).VAlign(VAlign_Center)[Line]]);
        };
        auto Back=SNew(SHorizontalBox)+SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)[Name(5,TEXT("返回"))]
            +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(85).HeightOverride(37)[SNew(SBorder).BorderImage(White)
                .HAlign(HAlign_Center).VAlign(VAlign_Center).BorderBackgroundColor(Ink298(TEXT("293946")))[WatchLabel(TEXT("Esc"),19,WFBenchColor::Text)]]];
        auto Paper=SNew(SVerticalBox);
        Paper->AddSlot().AutoHeight().Padding(0,0,0,27)[WatchLabel(TEXT("声音"),35,WFBenchColor::Text)];
        Paper->AddSlot().AutoHeight().Padding(0,0,0,30)[Row(0,TEXT("sound.main"),TEXT("总音量"))];
        Paper->AddSlot().AutoHeight().Padding(0,0,0,12)[Row(1,TEXT("sound.air"),TEXT("环境"))];
        Paper->AddSlot().AutoHeight().Padding(0,0,0,12)[Row(2,TEXT("sound.drive"),TEXT("动力"))];
        Paper->AddSlot().AutoHeight()[Row(3,TEXT("sound.hand"),TEXT("操作音"))];
        Paper->AddSlot().FillHeight(1.f)[SNew(SBox)];
        Paper->AddSlot().AutoHeight().Padding(0,0,0,36)[SNew(SHorizontalBox)      // where the key page has its own two
            +SHorizontalBox::Slot().AutoWidth()[Marked(4,Press(TEXT("sound.reset"),SNew(SBox).VAlign(VAlign_Center)[Name(4,TEXT("恢复默认"))],[this](){PressSound117(4);},256,72,FMargin(19,9)))]
            +SHorizontalBox::Slot().FillWidth(1.f)[SNew(SBox)]
            +SHorizontalBox::Slot().AutoWidth()[Marked(5,Press(TEXT("sound.back"),Back,[this](){PressSound117(5);},214,72,FMargin(19,9)))]];
        Root->AddSlot()[SNew(SBorder).BorderImage(White).BorderBackgroundColor(Ink298(TEXT("070d15ca"))).Padding(32)
            .HAlign(HAlign_Center).VAlign(VAlign_Center)
            [SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)
            [SNew(SBox).WidthOverride(1400).HeightOverride(779)
            [NavEdge(Paper,WFBenchColor::ELeaf::Desk,FMargin(64,53))]]]];
    }
