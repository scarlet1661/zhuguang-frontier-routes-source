    // ZG-DESK-120. Whose crate this is. One small mark says it everywhere: a full bar for a client's crate, an open one for the pilot's own.
    Map Crate120;TArray<Map> Rows120;int32 Aim120=INDEX_NONE;double Due120=0;
    TSharedRef<SWidget> Owner120(TFunction<Map()> Crate){
        static const FSlateRoundedBoxBrush Full(WFBenchColor::Secondary,3.f),Open(FLinearColor::Transparent,3.f,WFBenchColor::Secondary,1.6f);
        return SNew(SBorder).Padding(FMargin(9,1,9,2)).BorderImage_Lambda([Crate]()->const FSlateBrush*{return B(Crate(),"client")?&Full:&Open;})
            [SNew(STextBlock).Text_Lambda([Crate](){return FText::FromString(S(Crate(),"owner"));}).Font(Style(16))
                .ColorAndOpacity_Lambda([Crate](){return FSlateColor(B(Crate(),"client")?Ink298(TEXT("10202b")):WFBenchColor::Text);})];
    }
    // The crate straight ahead, within an arm's length and in plain sight. Doors, seats and stations keep the first word.
    int32 Facing120() const{
        const auto& G=*Runtime->Game;
        if(!G.Started||G.Blocked()||G.Seated||G.External||!G.Panel.IsEmpty()||!G.StationService.IsEmpty()||!G.Aboard()||WFLane::Passenger420()||
           !Runtime->Player||!Runtime->Player->Camera||!IsValid(Runtime->Cargo.Get()))return INDEX_NONE;
        const FVector Eye=Runtime->Player->Camera->GetComponentLocation(),Way=Runtime->Player->GetViewRotation().Vector();
        const FTransform Deck=Runtime->Cargo->GetActorTransform();
        double Near=160.;
        const int32 At=WFCrate::Struck(G.Cargo,Deck.InverseTransformPosition(Eye),Deck.InverseTransformVectorNoScale(Way),Near);
        if(At==INDEX_NONE||!Runtime->InteractionTarget().IsEmpty())return INDEX_NONE;
        if(Near<=15.)return At;
        // A lashing in front of the crate is no wall: the look ends 15 cm before it.
        FHitResult Hit;FCollisionQueryParams Query(SCENE_QUERY_STAT(WayfarerCrate120),false,Runtime->Player);Query.AddIgnoredActor(Runtime->Cargo.Get());
        return Runtime->GetWorld()->LineTraceSingleByChannel(Hit,Eye,Eye+Way*(Near-15.),ECC_Visibility,Query)?INDEX_NONE:At;
    }
    void Look120(double Now){
        if(!Runtime.IsValid()||!Runtime->Game)return;
        const auto& G=*Runtime->Game;const int32 At=Facing120();const bool Beat=Now>=Due120;
        if(Beat)Due120=Now+.25;
        if(At==INDEX_NONE)Crate120.Reset();
        else if(Beat||At!=Aim120||!Crate120)Crate120=WFCrate::Read(G.Cargo,At/100,At%100,G.Session.Data());
        Aim120=At;
        if(Beat&&Bench==EBench::Work)Rows120=WFCrate::Manifest(G.Cargo,G.Session.Data());
    }
    TSharedRef<SWidget> Glance120(){
        const auto Word=[this](const char* Part,const FLinearColor& Ink){
            return SNew(STextBlock).Text_Lambda([this,Part](){return FText::FromString(S(Crate120,Part));}).Font(Style(18)).ColorAndOpacity(Ink);
        };
        return SNew(SBox).Visibility_Lambda([this](){return Crate120?EVisibility::HitTestInvisible:EVisibility::Collapsed;})
            [NavEdge(SNew(SHorizontalBox)
                +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Owner120([this](){return Crate120;})]
                +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(14,0,20,0)[Word("name",WFBenchColor::Text)]
                +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Word("terms",WFBenchColor::Secondary)],
                WFBenchColor::ELeaf::Strip,FMargin(16,11))];
    }
    // Filled again from the crates that really stand there, so the page needs no rebuild while the truck works. A client's cargo has one
    // row, the five goods at most one each, what waits for the truck two more.
    void Manifest120(TSharedRef<SVerticalBox> Body){
        Rows120=WFCrate::Manifest(Runtime->Game->Cargo,Runtime->Game->Session.Data());
        for(int32 K=0;K<8;++K){
            const auto Row=[this,K](){return Rows120.IsValidIndex(K)?Rows120[K]:Map();};
            const auto Word=[this,Row](TFunction<FString(const Map&)> Read,int32 Size,const FLinearColor& Ink){
                return SNew(STextBlock).Text_Lambda([Row,Read](){return FText::FromString(Read(Row()));}).Font(Style(Size)).ColorAndOpacity(Ink);
            };
            Body->AddSlot().AutoHeight()[SNew(SVerticalBox).Visibility_Lambda([Row](){return Row()?EVisibility::HitTestInvisible:EVisibility::Collapsed;})
                +SVerticalBox::Slot().AutoHeight().Padding(0,12,0,0)[SNew(SHorizontalBox)
                    +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,12,0)[Owner120(Row)]
                    +SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[Word([](const Map& R){return S(R,"terms");},18,WFBenchColor::Text)]
                    +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Word([](const Map& R){return FString::Printf(TEXT("%d U"),I(R,"units"));},18,WFBenchColor::Text)]]
                +SVerticalBox::Slot().AutoHeight().Padding(0,5,0,0)[Word([](const Map& R){return WFCrate::Lots(R);},17,WFBenchColor::Secondary)]];
        }
    }
