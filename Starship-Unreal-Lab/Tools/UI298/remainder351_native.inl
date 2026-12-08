
    // Branch the same saved one-unit sale, not the starting processing order.
    FString SaleBytes;
    if(!FFileHelper::LoadFileToString(SaleBytes,*R.Save->Path()))return {};
    const auto AfterOne=FWayfarerSaveStore::Decode(SaleBytes);
    if(!FWayfarerSession::Valid(AfterOne)||Json(AfterOne)!=Json(R.Game->Session.Data()))return {};
    const auto DepartureQuotes=WFTradeRoutes::Parts(AfterOne,3);
    List Resales;
    for(const FString Buyer:{FString(TEXT("haven")),FString(TEXT("relay"))}){
        Initial=Clone(AfterOne);
        if(!Fixture(TEXT("resale351_")+Buyer)||!R.ConfigureSurfaceNavigation())return {};
        auto& G=*R.Game;
        for(int Tick=0;Tick<3000&&G.Cargo.Busy();++Tick)G.TickCargo(.1f,true);
        if(G.Cargo.Busy()||!Fly(Buyer))return {};
        Map Expected;
        for(auto Value:A(DepartureQuotes,"rows")){
            auto Row=Value->AsObject();
            if(S(Row,"port")==Buyer)Expected=Row;
        }
        FWayfarerTradePanel Panel;
        const int Balance=I(G.Session.Data(),"credits");
        const FString Before=Json(G.Session.Data());
        Panel.Preview(G,TEXT("parts"),3,false);
        if(!Expected||!Panel.CanConfirm(G))return {};
        const int Quote=I(Panel.Quote,"total"),Cost=I(Panel.Quote,"cost");
        Panel.Clear();
        FString HeldBytes;
        const bool Cancelled=!Panel.Confirm(G)&&Json(G.Session.Data())==Before
            &&FFileHelper::LoadFileToString(HeldBytes,*R.Save->Path());
        Initial=FWayfarerSaveStore::Decode(HeldBytes);
        if(!Cancelled||!FWayfarerSession::Valid(Initial)||Json(Initial)!=Before)return {};
        if(!Fixture(TEXT("hold351_")+Buyer))return {};
        auto& Reloaded=*R.Game;
        Panel.Preview(Reloaded,TEXT("parts"),3,false);
        if(!Panel.CanConfirm(Reloaded)||I(Panel.Quote,"total")!=Quote||!Panel.Confirm(Reloaded)||Panel.Confirm(Reloaded))return {};
        const auto Final=Reloaded.Session.Data(),Economy=M(Final,"economy"),Parts=M(M(Economy,"hold"),"parts");
        int Sales=0;
        for(auto Entry:A(Economy,"ledger")){
            auto Row=Entry->AsObject();
            if(S(Row,"kind")==TEXT("sell")&&S(Row,"good")==TEXT("parts"))++Sales;
        }
        FString Finished;
        const bool Persisted=FFileHelper::LoadFileToString(Finished,*R.Save->Path())&&Json(FWayfarerSaveStore::Decode(Finished))==Json(Final);
        if(I(Parts,"units")||I(Parts,"cost")||I(WFBusiness::Summary(Final),"inventoryCost"))return {};
        Resales.Add(V(Make({{"port",Buyer},{"cycle",I(M(Economy,"market"),"cycle")},{"forecast",I(Expected,"total")},
            {"quote",Quote},{"cost",Cost},{"balanceBefore",Balance},{"balanceAfter",I(Final,"credits")},{"proceeds",I(Final,"credits")-Balance},
            {"profit",Quote-Cost},{"cancelled",Cancelled},{"persisted",Persisted},{"sales",Sales}})).Data);
    }
    Set(OrderTrip,"resale",Resales);
    Initial=SavedInitial;
