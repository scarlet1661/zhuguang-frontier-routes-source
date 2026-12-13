"""Let players compare a use for their remaining capacity and look for
a return load while unloading. No auto-load, timer, navigation or save."""
def install(read,write,unit,patch,version):
    f='WayfarerSession.h'
    write(f,patch(read(f),'Map OrderOffer(const FString& Key) const;', 'TArray<Map> BerthQuotes() const;\n    Map OrderOffer(const FString& Key) const;'))
    f='WayfarerSession.cpp'
    s=patch(read(f),'Map FWayfarerSession::OrderOffer(const FString& Id) const',
        '''TArray<FWayfarerSession::Map> FWayfarerSession::BerthQuotes() const{
    TArray<Map> Rates;
    if(!State||ReadOnly||Dock().IsEmpty()||!Allowed(TEXT("next")))return Rates;
    // Fresh() deep-clones the economic state into the same unfunded,
    // unsigned projection used when opening the next order. Only query
    // that detached value. Keep persistence and the event RNG unreachable.
    FWayfarerSession Snapshot(Fresh(),[](const Map&){return false;},
                             [](int32 a,int32){return a;});
    if(!Snapshot.Data()||Snapshot.Stage()!=TEXT("available")||Snapshot.Dock()!=Dock())return Rates;
    Snapshot.DriveDamageCandidate=DriveDamageCandidate;
    for(const auto& Deal:WFCatalog::Contracts()){
        if(!Deal.FixedOrigin.IsEmpty()&&Deal.FixedOrigin!=Dock())continue;
        if(Deal.Id==TEXT("greenhouse")&&!WFEconomy::GreenhousePickupPorts().Contains(Dock()))continue;
        const auto Rate=Snapshot.OrderOffer(Deal.Id);
        if(!B(Rate,"acceptable")||S(Rate,"destination").IsEmpty())continue;
        const auto Supply=M(Rate,"supply");
        if(Supply->Values.Num()&&!B(Supply,"visible"))continue;
        if(B(Rate,"current"))Rates.Insert(Rate,0);
        else Rates.Add(Rate);
    }
    return Rates;
}

Map FWayfarerSession::OrderOffer(const FString& Id) const''')
    write(f,s)
    f='WayfarerWorkbench298.inl'
    s=read(f)
    anchor='void Orders299(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Detail){'
    s=patch(s,anchor,unit('futures.inl')+'\n'+anchor)
    s=patch(s,'if(Browsing)ChartWindow(Detail,S(Q,"destination"),TEXT("送往"));',
          'if(Browsing)ComparePumps(Mid,Offers,Q);\n        if(Browsing)ChartWindow(Detail,S(Q,"destination"),TEXT("送往"));')
    # No synthetic selection in the session. Only restore the UI focus
    # after actual successful next + rechecking admission in the live state.
    s=patch(s,'Runtime->Execute(TEXT("act:next"));','''const FString Focus=SameBerthBill()?Pencilled:FString();
        Runtime->Execute(TEXT("act:next"));''')
    s=patch(s,'AwayOrders=false;AwayPreview.Empty();OrderPreview.Empty();ReturnOrder.Empty();UpgradeQuote.Reset();',
       '''AwayOrders=false;AwayPreview.Empty();OrderPreview.Empty();ReturnOrder.Empty();UpgradeQuote.Reset();
        ReadingBerthBoard=false;Pencilled.Empty();PencilledAt.Empty();PencilledBill=-1;
        if(!Focus.IsEmpty()&&B(G.Session.OrderOffer(Focus),"acceptable"))OrderPreview=Focus;''')
    s=patch(s,'Line(Mid,TEXT("货舱"),30);BayView298(Mid);','''if(ReadingBerthBoard&&CanReadBerthBoard()&&SameBerthBill()){
        BerthBoard(Mid);
    }else{
        Line(Mid,TEXT("货舱"),30);BayView298(Mid);''')
    s=patch(s,'const auto Ticket=G.Session.Data();','}\n    const auto Ticket=G.Session.Data();')
    s=patch(s,'else if(Next==EBench::Work)RepairSection=false;',
            'else if(Next==EBench::Work){RepairSection=false;ReadingBerthBoard=false;}')
    s=patch(s,'[this,Repair](){RepairSection=Repair;Rebuild();},true,RepairSection==Repair||!UI.Docked',
            '[this,Repair](){RepairSection=Repair;ReadingBerthBoard=false;Rebuild();},true,(!ReadingBerthBoard&&RepairSection==Repair)||!UI.Docked')
    s=patch(s,'Work298(Mid,Right);','''if(!CanReadBerthBoard()||!SameBerthBill())ReadingBerthBoard=false;
            if(CanReadBerthBoard()){
                Ruling(Left,12.f);
                Left->AddSlot().AutoHeight().Padding(0,3)[BenchButton(TEXT("quay:next"),TEXT("下一趟"),[this](){BrowseReceivers();},
                    true,ReadingBerthBoard,false,false,EBenchControl::Row)];
            }
            Work298(Mid,Right);''')
    s=patch(s,'BenchAction(TEXT("act:next"),OrderStepLabel(TEXT("next")),[this](){OpenNextOrders();},CanRefresh,CanRefresh);',
         '''if(!CanRefresh&&CanReadBerthBoard()){
            if(ReadingBerthBoard)
                BenchAction(TEXT("quay:back"),TEXT("看卸货"),[this](){ReadingBerthBoard=false;Rebuild();});
            else BenchAction(TEXT("quay:browse"),TEXT("预览下一趟"),[this](){BrowseReceivers();});
        }else BenchAction(TEXT("act:next"),OrderStepLabel(TEXT("next")),[this](){OpenNextOrders();},CanRefresh,CanRefresh);''')
    write(f,s)
