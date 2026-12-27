"""Compare all three terms without changing a claim, registry or the cargo ledger."""

def install(change, read, unit):
    anchor="void Prospect298(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Right){"
    original='''        auto preview=l;SA::Posting delta;
        const int op=AssayPick?SA::Selective:SA::Share;
        if(!SA::operate(preview,delta,op,rock,place,at,32,cash))return;
        const bool space=free>=preview.Units&&!I(M(M(E,"hold"),"ore"),"units");
        Row298(Right,TEXT("原矿占舱"),FString::Printf(TEXT("%d / %d U"),preview.Units,free),space?WFBenchColor::Text:WFBenchColor::Loss,true);
        Row298(Right,TEXT("预估品位"),FString::Printf(TEXT("%.1f %%"),double(preview.Metal)/preview.Units/100.),WFBenchColor::Text,true);
        Row298(Right,TEXT("采掘用时"),FString::Printf(TEXT("%d s"),preview.Ready-at),WFBenchColor::Text,true);
        preview.Phase=SA::Ore;
        const int shareSale=SA::net(preview,place,at);preview.ShareBP=10000;
        Row298(Right,TEXT("分成后  /  现价"),CR298(shareSale),WFBenchColor::Text,true);
        const bool aboard=WFEconomy::Equipped(E,ZGBus::Collector);
        const bool rentShort=!aboard&&cash<b.Fee;
        if(rentShort)Row298(Right,TEXT("租机还缺"),CR298(b.Fee-cash),WFBenchColor::Secondary,true);
        else Row298(Right,aboard?TEXT("自采  /  现价"):TEXT("扣租金  /  现价"),CR298(SA::net(preview,place,at)-(aboard?0:b.Fee)),WFBenchColor::Text,true);
        if(!space)Line(Right,TEXT("空出独立货位"),17);
        if(aboard)action(AssayPick?SA::ShipSelective:SA::ShipCut,TEXT("自采"),space,true);
        else {
            action(op,rentShort&&space?TEXT("分成开采    免租 · 自留 65%"):TEXT("分成开采    自留 65%"),space,true);
            if(!rentShort)action(AssayPick?SA::LeaseSelective:SA::Hire,TEXT("租机自采  ·  ")+CR298(b.Fee),space);
        }
'''
    rows='''        const bool aboard=WFEconomy::Equipped(E,ZGBus::Collector);
        const bool occupied=I(M(M(E,"hold"),"ore"),"units")>0;
        auto offer=[&](int op){return FDrillBid347::Quote(l,op,rock,place,at,free,cash,occupied,aboard);};
        const auto split=offer(AssayPick?SA::Selective:SA::Share);
        const auto hire=offer(AssayPick?SA::LeaseSelective:SA::Hire);
        const auto ship=offer(AssayPick?SA::ShipSelective:SA::ShipCut);
        if(!split.Units||!hire.Units||!ship.Units){note(Right,TEXT("样芯已变，请重选采点"));return;}
        Row298(Right,FString::Printf(TEXT("原矿  %.1f%%   ·   %d s"),double(split.Metal)/split.Units/100.,split.Seconds),
            FString::Printf(TEXT("%d / %d U"),split.Units,free),split.Room?WFBenchColor::Text:WFBenchColor::Loss,true);
        auto labels=SNew(SHorizontalBox);
        labels->AddSlot().FillWidth(1)[WatchLabel(TEXT("方案   /   自留   /   垫付"),17,WFBenchColor::Secondary)];
        labels->AddSlot().AutoWidth()[WatchLabel(TEXT("本班预估净得"),17,WFBenchColor::Secondary)];
        Right->AddSlot().AutoHeight().Padding(0,8,0,3)[labels];
        const int scale=FMath::Max(1,ship.Net);
        auto quoteRow=[&](const TCHAR* method,const FDrillBid347& bid){
            const auto ink=!bid.CanOrder?WFBenchColor::Secondary:bid.Net<0?WFBenchColor::Loss:WFBenchColor::Good;
            const FString terms=FString::Printf(TEXT("%s    %d%%    %d CR"),method,bid.ShareBP/100,bid.Advance);
            Right->AddSlot().AutoHeight().Padding(0,5,0,2)[DataRow(terms,CR298(bid.Net),ink,true)];
            auto rail=SNew(SHorizontalBox);
            const float ratio=FMath::Clamp(float(bid.Net)/scale,0.f,1.f);
            if(ratio>0)rail->AddSlot().FillWidth(ratio)[GaugeRail(0,2,ink)];
            if(ratio<1)rail->AddSlot().FillWidth(1.f-ratio)[GaugeRail(0,2,Ink298(TEXT("243441")))];
            Right->AddSlot().AutoHeight()[rail];
        };
        quoteRow(TEXT("分成"),split);
        quoteRow(TEXT("租机"),hire);
        quoteRow(TEXT("自采"),ship);
        const bool rentShort=!aboard&&cash<hire.Advance;
        FString limits;
        if(!split.Room)limits=occupied?TEXT("原矿位已占"):FString::Printf(TEXT("货舱还缺 %d U"),split.Units-free);
        else if(rentShort)limits=FString::Printf(TEXT("租机还缺 %d CR"),hire.Advance-cash);
        if(!limits.IsEmpty())limits+=TEXT("    ·    ");
        limits+=aboard?TEXT("采集头已装"):TEXT("自采需装采集头");
        note(Right,limits);
        if(aboard)action(ship.Action,TEXT("自采"),ship.CanOrder,true);
        else {
            action(split.Action,rentShort&&split.Room?TEXT("分成开采    免租 · 自留 65%"):TEXT("分成开采    自留 65%"),split.CanOrder,true);
            if(!rentShort)action(hire.Action,TEXT("租机自采  ·  ")+CR298(hire.Advance),hire.CanOrder);
        }
'''
    change('Workbench298.inl',(anchor,unit('drill_bid347.inl')+'\n'+anchor),(original,rows))
