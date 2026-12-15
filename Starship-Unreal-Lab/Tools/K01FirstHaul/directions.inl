        const auto Tasks=A(D,"taskLinks");
        // Separate what can actually travel to the pinned port from
        // everything else. A remote pickup is never a local departure.
        TArray<Map> Direct,Elsewhere;
        const auto Economy=M(G.Session.Data(),"economy");
        for(const auto& V:Tasks){
            const auto Task=V->AsObject();
            const auto Stage=S(Task,"stage");
            if(Stage==TEXT("settled"))continue;
            const bool Herebound=Stage!=TEXT("remote")&&S(M(Task,"offer"),"destination")==Target;
            (Herebound?Direct:Elsewhere).Add(Task);
        }
        const bool Both=Direct.Num()&&Elsewhere.Num();
        const bool OtherPage=!Direct.Num()||(Both&&BrowseAway580);
        const auto& Rows=OtherPage?Elsewhere:Direct;
        constexpr int32 BatchSize=6;
        const int32 PageCount=FMath::DivideAndRoundUp(Rows.Num(),BatchSize);
        const int32 PageIndex=FMath::Clamp(RoutePage580,0,FMath::Max(PageCount-1,0));
        auto Section=SNew(SHorizontalBox);
        if(Both){
            for(bool Away:{false,true}){
                const auto LabelHere=FString::Printf(TEXT("%s   %d"),Away?TEXT("其他委托"):TEXT("送往此地"),Away?Elsewhere.Num():Direct.Num());
                Section->AddSlot().AutoWidth().Padding(0,0,9,0)[BenchButton(Away?TEXT("routes:other"):TEXT("routes:here"),LabelHere,
                    [this,Away](){BrowseAway580=Away;RoutePage580=0;Rebuild();},
                    true,Away==OtherPage,false,false,EBenchControl::Tab,18,false)];
            }
        }else if(Rows.Num()){
            const auto Kind=S(Rows[0],"stage");
            const TCHAR* Band=Kind==TEXT("loaded")||Kind==TEXT("accepted")?TEXT("在手委托"):
                OtherPage?TEXT("其他委托"):TEXT("送往此地");
            Section->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(Band,18,WFBenchColor::Secondary)];
        }
        if(PageCount>1){
            const auto PageName=FString::Printf(TEXT("翻页   %d / %d"),PageIndex+1,PageCount);
            Section->AddSlot().FillWidth(1).HAlign(HAlign_Right)[BenchButton(TEXT("routes:page"),PageName,
                [this,PageIndex,PageCount](){RoutePage580=(PageIndex+1)%PageCount;Rebuild();},
                true,false,false,false,EBenchControl::Tab,17,false)];
        }
        if(Rows.Num())Right->AddSlot().AutoHeight().Padding(0,3,0,6)[Section];
        for(int32 Index=PageIndex*BatchSize;Index<FMath::Min(Rows.Num(),(PageIndex+1)*BatchSize);++Index){
            const auto Task=Rows[Index];
            const auto Stage=S(Task,"stage");
            auto Id=S(Task,"id"),Action=S(Task,"nextAction");
            const auto Offer=M(Task,"offer");
            const auto Caption=S(Task,"name");
            const auto Port=WFEconomy::PortName(S(Task,"targetId"));
            const FString Amount=FString::Printf(TEXT("%d U"),I(Offer,"units"));
            const bool Remote=Stage==TEXT("remote");
            FString Place,Status;
            if(Remote){
                Place=S(Task,"targetId").IsEmpty()?TEXT("异地"):Port;
                Status=TEXT("取货");
            }else{
                if(OtherPage)Place=WFEconomy::PortName(S(Offer,"destination"));
                Status=Stage==TEXT("loaded")?(G.Cargo.Busy()?G.Cargo.PendingUnits()>0?TEXT("装货中"):TEXT("搬运车归位中"):TEXT("已装船")):
                    Stage==TEXT("accepted")?TEXT("已接单"):Amount;
            }
            if(Id==TEXT("meadow_return")&&(Remote||Stage==TEXT("local"))){
                const auto Why=PortOfferAmount(Economy,Offer,false);
                if(!Why.IsEmpty()&&!FChar::IsDigit(Why[0]))Status=Why;
            }else if(Stage==TEXT("local")&&I(Offer,"shortfall")>0)Status=FString::Printf(TEXT("缺 %d U 舱位"),I(Offer,"shortfall"));
            const bool Pressed=NavigationTask580==Id;
            const bool Active=Action==TEXT("preview")||(Action==TEXT("orders")&&UI.Docked);
            auto Row=SNew(SHorizontalBox);
            Row->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(Caption,19,Pressed?WFBenchColor::Amber:Active?WFBenchColor::Text:WFBenchColor::Muted)];
            if(!Place.IsEmpty())Row->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(5,0,14,0)[WatchLabel(Place,17,WFBenchColor::Secondary)];
            Row->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(Status,17,WFBenchColor::Secondary)];
            auto Item=SNew(SButton).ButtonStyle(&WFBenchColor::Style(EBenchControl::Row,Pressed,false,false)).IsEnabled(Active).IsFocusable(false).HAlign(HAlign_Fill)
                .ContentPadding(0).OnClicked_Lambda([this,Id](){if(!BlockSeatCommand())NavigationTaskClick580(Id);return FReply::Handled();})
                [SelectedContent(SNew(SBox).Padding(FMargin(12,4))[Row],Pressed,EBenchControl::Row)];
            Item->SetOnMouseDoubleClick(FPointerEventHandler::CreateLambda([](const FGeometry&,const FPointerEvent&){return FReply::Handled();}));
            if(WFPackageAudit::Requested()||IsRunningCommandlet()){
                AuditButtons.Add(TEXT("map:task:")+Id,Item);
                AuditButtons.Add(Caption,Item);
            }
            Right->AddSlot().AutoHeight().Padding(0,0,0,2)[SNew(SBox).HeightOverride(49)[Item]];
        }
