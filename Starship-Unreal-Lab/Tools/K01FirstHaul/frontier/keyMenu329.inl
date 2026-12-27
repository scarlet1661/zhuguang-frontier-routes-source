    bool BindingDesk329=false,WaitingKey329=false,TakeFocus329=false,Problem329=false;
    int32 FromTitle329=0,Line329=0;
    FString Feedback329;
    void ShowKeys329(){
        FromTitle329=TitleIndex;
        BindingDesk329=true;WaitingKey329=false;Line329=0;Problem329=WFKeys329::InvalidLayout();
        Feedback329=Problem329?TEXT("旧按键文件无法读取，已使用默认键。"):TEXT("");
        Rebuild();
    }
    void LeaveKeys329(){
        WaitingKey329=false;BindingDesk329=false;TakeFocus329=false;Rebuild();
        if(TitleSettings&&TitleActions.Num()){
            TitleIndex=FMath::Clamp(FromTitle329,0,TitleActions.Num()-1);TitlePendingFocus=true;
        }
    }
    void SelectKey329(int32 Index){
        if(Index==13){LeaveKeys329();return;}
        Line329=Index;Problem329=false;Feedback329.Empty();WaitingKey329=Index!=12;
        if(!WaitingKey329)Problem329=!WFKeys329::Set(INDEX_NONE,EKeys::Invalid,Feedback329);
        Rebuild();
    }
    bool EditKeys329(const FKeyEvent& Event){
        if(!BindingDesk329)return false;
        const auto Press=Event.GetKey();
        if(Event.IsRepeat())return true;
        if(Press==EKeys::Escape){
            if(WaitingKey329){WaitingKey329=false;Problem329=false;Feedback329.Empty();Rebuild();}
            else LeaveKeys329();
            return true;
        }
        if(WaitingKey329){
            if(Press.IsModifierKey())return true;
            if(Event.IsAltDown()||Event.IsControlDown()||Event.IsShiftDown()||Event.IsCommandDown()){
                Feedback329=TEXT("请单独按一个键。");Problem329=true;
            }else{
                Problem329=!WFKeys329::Set(Line329,Press,Feedback329);
                WaitingKey329=Problem329;
            }
            Rebuild();return true;
        }
        if(Press==EKeys::Enter||Press==EKeys::SpaceBar){SelectKey329(Line329);return true;}
        if(Press==EKeys::Tab||Press==EKeys::Down||Press==EKeys::Up||Press==EKeys::Left||Press==EKeys::Right){
            const bool Back=Press==EKeys::Up||Press==EKeys::Left||(Press==EKeys::Tab&&Event.IsShiftDown());
            const int32 By=Press==EKeys::Left||Press==EKeys::Right?4:1;
            Line329=(Line329+14+(Back?-By:By))%14;
            Feedback329.Empty();Problem329=false;Rebuild();
        }
        return true;
    }
    void DrawKeys329(){
        TitlePendingFocus=false;TitleButtons.Reset();TitleActions.Reset();TakeFocus329=true;
        BenchActions.Reset();BenchEnter=nullptr;
        auto Paper=SNew(SVerticalBox);
        auto Fine=WFBenchColor::Secondary;
        auto Accent=WFBenchColor::Amber;
        auto Rich=WFBenchColor::Text;
        Paper->AddSlot().AutoHeight()[WatchLabel(TEXT("按键设置"),35,Rich)];
        Paper->AddSlot().AutoHeight().Padding(0,8,0,27)[WatchLabel(TEXT("选中动作，再按新键。    Esc 取消或返回"),19,Fine)];
        auto Tile=[this,Accent,Rich](int32 I,const FString& Action,const FString& Letter){
            const bool Active=Line329==I;
            const bool Armed=Active&&WaitingKey329;
            auto Row=SNew(SHorizontalBox);
            Row->AddSlot().FillWidth(1).VAlign(VAlign_Center)
                [SNew(STextBlock).Text(FText::FromString(Action)).Font(Style(20)).ColorAndOpacity(Rich)];
            if(!Letter.IsEmpty()){
                Row->AddSlot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(85).HeightOverride(37)
                    [SNew(SBorder).HAlign(HAlign_Center).VAlign(VAlign_Center)
                    .BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
                    .BorderBackgroundColor(Active?Accent:Ink298(TEXT("293946")))
                    [SNew(STextBlock).Text(FText::FromString(Armed?FString(TEXT("…")):Letter))
                    .Font(Style(19)).ColorAndOpacity(Active?WFBenchColor::OnAmber:Rich)]]];
            }
            return SNew(SBox).HeightOverride(72)
                [SNew(SButton).IsFocusable(false)
                .ButtonStyle(&WFBenchColor::Style(WFBenchColor::EControl::Action,Active,false,false))
                .ContentPadding(FMargin(19,9)).HAlign(HAlign_Fill).VAlign(VAlign_Center)
                .OnClicked_Lambda([this,I](){SelectKey329(I);return FReply::Handled();})[Row]];
        };
        auto Columns=SNew(SHorizontalBox);
        const TCHAR* GroupNames[]={TEXT("步行与舱内"),TEXT("驾驶"),TEXT("船务与联络")};
        for(int32 Column=0;Column<3;++Column){
            auto List=SNew(SVerticalBox);
            List->AddSlot().AutoHeight().Padding(0,0,0,14)[WatchLabel(GroupNames[Column],20,Accent)];
            for(int32 N=0;N<4;++N){
                int32 I=Column*4+N;
                List->AddSlot().AutoHeight().Padding(0,0,0,9)[Tile(I,WFKeys329::Title(I),WFKeys329::Bound(I))];
            }
            Columns->AddSlot().FillWidth(1).Padding(Column?14.f:0.f,0,Column==2?0.f:14.f,0)[List];
        }
        Paper->AddSlot().AutoHeight()[Columns];
        const FString Tip=!Feedback329.IsEmpty()?Feedback329:WaitingKey329?
            TEXT("请按新键    /    ")+WFKeys329::Title(Line329):
            FString(TEXT("可用字母（W A S D 除外）及 F1–F3、F5–F7。   Enter 确认    Esc 返回"));
        Paper->AddSlot().AutoHeight().Padding(0,18,0,28)
            [SNew(STextBlock).Text(FText::FromString(Tip)).Font(Style(20))
            .ColorAndOpacity(Problem329?WFBenchColor::Loss:WaitingKey329?Accent:Fine)];
        Paper->AddSlot().AutoHeight()[SNew(SHorizontalBox)
            +SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(256)[Tile(12,TEXT("恢复默认按键"),FString())]]
            +SHorizontalBox::Slot().FillWidth(1)[SNew(SBox)]
            +SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(214)[Tile(13,TEXT("返回"),TEXT("Esc"))]]];
        Root->AddSlot()[SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
            .BorderBackgroundColor(Ink298(TEXT("070d15ca"))).Padding(32)
            .HAlign(HAlign_Center).VAlign(VAlign_Center)
            [SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)
            [SNew(SBox).WidthOverride(1400).HeightOverride(779)
            [NavEdge(Paper,WFBenchColor::ELeaf::Desk,FMargin(64,53))]]]];
    }
