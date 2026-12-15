    // The same shortcut is legible over a sunlit hull and a night window.
    TSharedRef<SWidget> KeycapFolio(const FString& Key,bool Lit=false){
        static const FSlateRoundedBoxBrush Soft(Ink298(TEXT("192c3880")),4.f,Ink298(TEXT("c6dce099")),1.f);
        static const FSlateRoundedBoxBrush Hot(WFBenchColor::Amber,4.f);
        auto Typeface=Style(15);
        Typeface.TypefaceFontName=TEXT("Bold");
        return SNew(SBox).MinDesiredWidth(32).HeightOverride(29)
            [SNew(SBorder).BorderImage(Lit?&Hot:&Soft).HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(5,0)
             [SNew(STextBlock).Text(T(Key)).Font(Typeface).ColorAndOpacity(Lit?WFBenchColor::OnAmber:WFBenchColor::Text)]];
    }
    TSharedRef<SWidget> NavEdge(TSharedRef<SWidget> Text,WFBenchColor::ELeaf Paper=WFBenchColor::ELeaf::Action,
                                FMargin Space=FMargin(19,12)){
        return SNew(SOverlay)+SOverlay::Slot()[SNew(WFBenchColor::SPlate).Section(Paper)]
            +SOverlay::Slot().Padding(Space)[Text];
    }
    TSharedRef<SWidget> DeskButtonFace(FString Id,FString Caption,EBenchControl Role,
                                        bool Selected,bool Primary,int Point,FLinearColor Ink){
        const bool Row=Role==EBenchControl::Row;
        const bool Function=Role==EBenchControl::Tab&&Id==Caption;
        const bool Edge=Role==EBenchControl::Glance;
        FString Hot;
        if(Function||Edge||Row){
            FString LeftKey,Candidate;
            if(Caption.Split(TEXT(" "),&LeftKey,&Candidate,ESearchCase::CaseSensitive,ESearchDir::FromEnd)){
                if(Candidate.IsNumeric()||Candidate==TEXT("E")||Candidate==TEXT("X")||Candidate==TEXT("C")||
                   (Candidate.Len()==2&&Candidate[0]=='F'&&FChar::IsDigit(Candidate[1]))){
                    Hot=Candidate;Caption=LeftKey.TrimEnd();Caption.RemoveFromEnd(TEXT("·"));Caption.TrimEndInline();
                }
            }
        }
        if(Function||Edge){
            Point=17;
            if(!Selected)Ink=Ink298(TEXT("d6e4e8"));
        }
        if(Selected&&Row)Ink=WFBenchColor::Amber;
        auto TextFace=Style(Point);
        TextFace.LetterSpacing=Primary?64:Function||Row?66:13;
        auto Letters=SNew(STextBlock).Text(T(Caption)).Font(TextFace).ColorAndOpacity(Ink);
        if(Edge||Function){
            Letters->SetShadowColorAndOpacity(Ink298(TEXT("000408ba")));
            Letters->SetShadowOffset(FVector2D(0,1));
        }
        auto Pair=SNew(SHorizontalBox);
        if(!Hot.IsEmpty()&&!Row){
            Pair->AddSlot().AutoWidth().Padding(0,0,10,0).VAlign(VAlign_Center)[KeycapFolio(Hot,Selected)];
        }
        Pair->AddSlot().FillWidth(1).VAlign(VAlign_Center)[Letters];
        if(!Hot.IsEmpty()&&Row)
            Pair->AddSlot().AutoWidth().Padding(7,0,0,0).VAlign(VAlign_Center)
                [WatchLabel(Hot,17,Selected?WFBenchColor::Amber:WFBenchColor::Secondary,true)];
        auto Pad=Primary?FMargin(20,12):Row?FMargin(17,11):Function?FMargin(14,9):Edge?FMargin(12,9):FMargin(14,8);
        return SNew(SBox).Padding(Pad)[Pair];
    }
