        if(Panel==TEXT("journal")){
            // Keep both histories intact. Match the suffix from this session,
            // in order and one-to-one. Identical messages from earlier trips
            // survive, including repeated manual saves and aborted repairs.
            TGuardValue<bool> InDesk(BuildingWorkbenchColumns,true);
            auto Archive=A(D,"journal");
            int Past=Archive.Num();
            for(int j=MessageHistory.Num()-1;j>=0&&Past>0;--j)
                if(MessageHistory[j]==Archive[Past-1]->AsString())--Past;
            auto Sheet=SNew(SVerticalBox);
            auto Bar=SNew(SHorizontalBox);
            Bar->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[WatchLabel(TEXT("航行日志"),31,WFBenchColor::Text)];
            auto Exit=SNew(SVerticalBox);
            Cmd(Exit,TEXT("返回   Esc"),TEXT("close"));
            Bar->AddSlot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(221)[Exit]];
            Sheet->AddSlot().AutoHeight()[Bar];
            Ruling(Sheet,14.f);
            auto Notes=SNew(SVerticalBox);
            auto Entry=[&](FString Clock,const FString& Message,bool Now=false){
                auto Pair=SNew(SHorizontalBox);
                Pair->AddSlot().AutoWidth().Padding(0,3,13,0)[SNew(SBox).WidthOverride(80)
                    [WatchLabel(Clock,21,Now?WFBenchColor::Amber:WFBenchColor::Secondary,true)]];
                Pair->AddSlot().FillWidth(1.f)
                    [SNew(STextBlock).AutoWrapText(true).Text(T(Message)).Font(Style(20))
                     .ColorAndOpacity(Now?WFBenchColor::Text:WFBenchColor::Secondary)];
                Notes->AddSlot().AutoHeight().Padding(0,9,21,10)[Pair];
            };
            for(int j=MessageHistory.Num()-1;j>=0;--j)
                Entry(MessageTimes.IsValidIndex(j)?MessageTimes[j]:FString(),MessageHistory[j],j==MessageHistory.Num()-1);
            if(Past&&MessageHistory.Num())Ruling(Notes,12.f);
            for(int j=Past-1;j>=0;--j)Entry(FString(),Archive[j]->AsString());
            if(!Past&&!MessageHistory.Num())Line(Notes,TEXT("暂无记录"),19);
            auto Receipts=SNew(SVerticalBox);
            const auto Summary=WFBusiness::Summary(D);
            auto Last=M(Summary,"latest");
            Row298(Receipts,TEXT("余额"),CR298(I(D,"credits")),WFBenchColor::Text,true);
            if(B(Summary,"hasSettlement")){
                Ruling(Receipts);
                Row298(Receipts,TEXT("最近结算"),S(Last,"id"));
                Line(Receipts,WFView::Receipt(G),18);
            }
            auto Columns=SNew(SHorizontalBox);
            Columns->AddSlot().FillWidth(1.65f).Padding(0,0,30,0)[SNew(SScrollBox)+SScrollBox::Slot()[Notes]];
            Columns->AddSlot().FillWidth(1.f)[WorkbenchColumn(SNew(SScrollBox)+SScrollBox::Slot()[Receipts])];
            Sheet->AddSlot().FillHeight(1).Padding(0,11,0,20)[Columns];
            Root->AddSlot().Padding(FMargin(52,52))[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
                [SNew(SBox).WidthOverride(1440).HeightOverride(825)
                [NavEdge(Sheet,WFBenchColor::ELeaf::Desk,FMargin(62,43))]]];
            return;
        }