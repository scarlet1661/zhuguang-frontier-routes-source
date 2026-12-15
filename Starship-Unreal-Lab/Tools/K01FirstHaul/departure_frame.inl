// The five canvases retain the original departure animation. A single set of
// keyboard bindings drives the title, navigation, pointer hover and audit IDs.
TStrongObjectPtr<UTexture2D> DepartureFace;
FSlateBrush DepartureType[3];
void DrawTitle(const WFStartMenu::FSnapshot& State){
    using namespace WFBenchColor;
    if(!TitleStyled){
        FSlateColorBrush Clear(FLinearColor::Transparent);
        VisorButton.SetNormal(Clear).SetHovered(Clear).SetPressed(Clear).SetNormalPadding(0).SetPressedPadding(0);
        // Use the same drawn logotype and subtitle as the first plate.
        // Three UV windows on one typographic sheet. No duplicate bitmap.
        DepartureFace.Reset(FImageUtils::ImportFileAsTexture2D(
            FPaths::ProjectContentDir()/TEXT("Slate/SessionEntry/lettering.png")));
        if(DepartureFace.IsValid()){
            auto Print=[this](int Index,float X,float Y,float W,float H){
                FSlateBrush& Face=DepartureType[Index];
                Face.SetResourceObject(DepartureFace.Get());
                Face.DrawAs=ESlateBrushDrawType::Image;
                Face.SetUVRegion(FBox2f(FVector2f(X/540.f,Y/810.f),FVector2f((X+W)/540.f,(Y+H)/810.f)));
                Face.ImageSize=FVector2f(W,H);
            };
            Print(0,96,212,51,48);
            Print(1,89,274,254,139);
            Print(2,97,434,205,48);
        }
        TitleStyled=true;
    }
    TitleActions.Reset();TitleButtons.Reset();
    auto Sheet=SNew(SOverlay);
    for(auto& Canvas:VisorLayers)Sheet->AddSlot()[SAssignNew(Canvas,SCanvas).Visibility(EVisibility::SelfHitTestInvisible)];
    auto Place=[&](int Layer,float X,float Y,float W,float H,TSharedRef<SWidget> Body){
        VisorLayers[Layer]->AddSlot().Position(FVector2D(X,Y)).Size(FVector2D(W,H))[Body];
    };
    auto Engrave=[this](int Size,int Track){
        auto Face=Style(Size);Face.LetterSpacing=Track;return Face;
    };
    auto Legend=[&](int L,float X,float Y,float W,float H,const FString& Copy,int Size,int Track,FLinearColor Ink){
        Place(L,X,Y,W,H,SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)
            [SNew(STextBlock).Text(T(Copy)).Font(Engrave(Size,Track)).ColorAndOpacity(Ink).Justification(ETextJustify::Center)
            .ShadowOffset(FVector2D(0,2)).ShadowColorAndOpacity(SRGB(TEXT("00071298")))]);
    };
    const bool Main=!TitleCredits&&!TitleSettings&&!TitleMore;
    Place(0,0,0,1920,1080,SNew(SPlate).Section(ELeaf::Veil));
    Place(0,0,0,1920,1080,SNew(SPlate).Section(ELeaf::Edge));
    if(Main||TitleSettings)Place(2,0,180,294,640,SNew(SPlate).Section(ELeaf::West));
    if(Main||TitleMore||TitleCredits)Place(3,1626,180,294,640,SNew(SPlate).Section(ELeaf::East));
    if(DepartureFace.IsValid()){
        auto Stamp=[&](int I,float Y,float SizeX,float SizeY){
            Place(1,960.f-SizeX*.5f,Y,SizeX,SizeY,SNew(SImage).Image(&DepartureType[I])
                  .Visibility(EVisibility::HitTestInvisible));
        };
        Stamp(0,28,46,43);
        Stamp(1,87,191,104);
        Stamp(2,205,164,38);
    }else{
        Legend(1,460,89,1000,104,TEXT("逐光"),65,142,WFBenchColor::Text);
        Legend(1,465,199,990,49,TEXT("边境航线"),22,410,WFBenchColor::Text);
    }
    Place(2,60,991,500,46,SNew(SBox).HAlign(HAlign_Left).VAlign(VAlign_Center)
        [SNew(STextBlock).Text(T(WAYFARER_PUBLIC_VERSION TEXT("    /    ") WAYFARER_UPDATE_NAME))
            .Font(Engrave(16,64)).ColorAndOpacity(Secondary)]);
    auto Item=[&](FString Id,FString Caption,int L,float X,float Y,float W,float H,int Size){
        const int32 Index=TitleActions.Add(Id);
        const bool Resume=Id==TEXT("resume");
        const bool West=L==2,East=L==3;
        auto Picked=[this,Index](){return TitleIndex==Index;};
        auto Mark=SNew(SImage).Image(FCoreStyle::Get().GetBrush("WhiteBrush")).ColorAndOpacity_Lambda([Picked,Resume](){
            return FSlateColor(Picked()?Amber:SRGB(Resume?TEXT("f1c18177"):TEXT("f1c18100")));});
        auto Letter=SNew(STextBlock).Text(T(Caption)).Font(Engrave(Size,Resume?148:60))
            .ShadowOffset(FVector2D(0,2)).ShadowColorAndOpacity(SRGB(TEXT("000918ae")))
            .ColorAndOpacity_Lambda([Picked](){return FSlateColor(Picked()?Amber:WFBenchColor::Text);});
        auto Row=SNew(SOverlay);
        if(Resume){
            Row->AddSlot().HAlign(HAlign_Center).VAlign(VAlign_Bottom)[SNew(SBox).WidthOverride(274.f).HeightOverride(2.f)[Mark]];

        }else{
            Row->AddSlot().HAlign(West?HAlign_Left:East?HAlign_Right:HAlign_Center).VAlign(VAlign_Center)
                [SNew(SBox).WidthOverride(3.f).HeightOverride(24.f)[Mark]];
        }
        Row->AddSlot().HAlign(West?HAlign_Left:East?HAlign_Right:HAlign_Center).VAlign(VAlign_Center).Padding(22,0)[Letter];
        auto Widget=SNew(SButton).ButtonStyle(&VisorButton).ContentPadding(0).HAlign(HAlign_Fill).VAlign(VAlign_Fill)
            .OnHovered_Lambda([this,Index](){TitleIndex=Index;})
            .OnPressed_Lambda([this,Index](){TitleIndex=Index;})
            .OnClicked_Lambda([this,Id](){SelectTitle(Id);return FReply::Handled();})[Row];
        TitleButtons.Add(Widget);Place(L,X,Y,W,H,Widget);
        if(WFPackageAudit::Requested()){AuditButtons.Add(TEXT("title:")+Id,Widget);AuditButtons.Add(Caption,Widget);
            if(Id==TEXT("resume")){AuditButtons.Add(TEXT("进入游戏"),Widget);AuditButtons.Add(Id,Widget);}}
    };
    if(Main){
        if(State.DefaultToExit)Item(TEXT("quit"),TEXT("退出游戏"),3,1605,509,241,66,19);
        Item(TEXT("resume"),State.Action,4,789,916,342,89,30);
        Item(TEXT("settings"),TEXT("设置"),2,74,425,241,66,19);
        Item(TEXT("practice:start"),TEXT("追逐演练"),2,74,509,241,66,19);
        Item(TEXT("more"),TEXT("更多"),3,1605,425,241,66,19);
        if(!State.DefaultToExit)Item(TEXT("quit"),TEXT("退出游戏"),3,1605,509,241,66,19);
        FString Status=Runtime->Player&&Runtime->Player->Seated?TEXT("驾驶座   /   等待接管"):State.ResumeLine;
        if(Status.IsEmpty())Status=TEXT("等待接管");
        Legend(4,430,863,1060,51,Status,17,98,WFBenchColor::Text);
        if(!State.Warning.IsEmpty())Legend(4,284,795,1352,63,State.Warning,19,12,Amber);
    }else if(TitleSettings){
        // The switch stays on the same side as the entry. The player and
        // the saved seat remain visible between the two arcs.
        Place(2,96,337,410,51,WatchLabel(TEXT("设置"),20,Amber));
        Item(TEXT("motion"),Motion->Reduced?TEXT("减少动态效果　开"):TEXT("减少动态效果　关"),2,74,425,426,66,20);
        Item(TEXT("back"),TEXT("返回"),2,74,509,241,66,19);
    }else if(TitleCredits){
        Place(3,1170,349,654,50,SNew(SBox).HAlign(HAlign_Right)[WatchLabel(TEXT("制作信息"),20,Amber)]);
        Place(3,1170,435,654,124,SNew(SBox).HAlign(HAlign_Right)
            [SNew(STextBlock).Text(T(TEXT("HarmonyOS Sans\nCopyright 2021 Huawei Device Co., Ltd.")))
             .Font(Engrave(18,0)).ColorAndOpacity(WFBenchColor::Text).Justification(ETextJustify::Right)
             .ShadowOffset(FVector2D(0,1)).ShadowColorAndOpacity(FLinearColor::Black)]);
        Item(TEXT("back"),TEXT("返回"),3,1605,572,241,66,19);
    }else{
        Place(3,1460,337,364,51,SNew(SBox).HAlign(HAlign_Right)[WatchLabel(TEXT("更多"),20,Amber)]);
        Item(TEXT("credits"),TEXT("制作信息"),3,1496,425,350,66,19);
        Item(TEXT("report"),TEXT("报告问题"),3,1496,509,350,66,19);
        Item(TEXT("back"),TEXT("返回"),3,1605,593,241,66,19);
    }
    TitleIndex=FMath::Clamp(TitleIndex,0,TitleButtons.Num()-1);TitlePendingFocus=true;
    auto Frame=SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SBox).WidthOverride(1920).HeightOverride(1080)[Sheet]];
    TitleSurface=Frame;Root->AddSlot()[Frame];
}
