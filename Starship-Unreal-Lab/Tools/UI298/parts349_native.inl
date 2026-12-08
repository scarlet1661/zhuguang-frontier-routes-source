    auto SavedInitial=Initial;
    auto OrderTrip=[&]()->Map{
        FString Input;
        if(!FFileHelper::LoadFileToString(Input,*FPlatformMisc::GetEnvironmentVariable(TEXT("WF349_INPUT"))))return {};
        Initial=FWayfarerSaveStore::Decode(Input);
        if(!FWayfarerSession::Valid(Initial)||!Fixture(TEXT("processing349")))return {};
        auto& G=*R.Game;
        auto Fail=[&](const TCHAR* At)->Map{
            UE_LOG(LogTemp,Display,TEXT("PARTS349 %s: dock=%s stage=%s hint=%s flight=%s busy=%d"),At,*G.Session.Dock(),*G.Session.Stage(),*G.Message,*G.Flight.Notice,int(G.Cargo.Busy()));
            return {};
        };
        if(!R.ConfigureSurfaceNavigation())return Fail(TEXT("surface-configuration"));
        auto Credits=[&](){return I(G.Session.Data(),"credits");};
        auto Eco=[&](){return M(G.Session.Data(),"economy");};
        auto Cycle=[&](){return I(M(Eco(),"market"),"cycle");};
        auto Status=[&](){return WFProcessing::Status(G.Session.Data());};
        auto Parts=[&](){return M(M(Eco(),"hold"),"parts");};
        if(Cycle()!=4||Credits()!=3555||G.Session.Dock()!=TEXT("haven")||I(Status(),"remaining")!=2)return Fail(TEXT("initial"));
        if(!Fly(TEXT("mine_surface"))||Cycle()!=5||I(Status(),"remaining")!=1||G.CollectProcessing(1))return Fail(TEXT("stone"));
        if(!Fly(TEXT("haven"))||Cycle()!=6||!B(Status(),"canCollect"))return Fail(TEXT("haven"));
        const int Pickup=Credits();
        if(!G.CollectProcessing(1)||Credits()!=Pickup||I(Parts(),"units")!=4||I(Parts(),"cost")!=808||G.CollectProcessing(1))return Fail(TEXT("pickup"));
        for(int I0=0;I0<3000&&G.Cargo.Busy();++I0)G.TickCargo(.1f,true);
        const int Qty=FPlatformMisc::GetEnvironmentVariable(TEXT("WF349_SALE_UNITS"))==TEXT("1")?1:4;
        const auto Quotes=WFTradeRoutes::Parts(G.Session.Data(),Qty),Q=G.Session.Quote(TEXT("parts"),Qty,false);
        if(G.Cargo.Busy()||!B(Q,"ok")||!G.Trade(Q)||G.Trade(Q)||Credits()!=Pickup+I(Q,"total")||I(Parts(),"units")!=4-Qty)return Fail(TEXT("sell"));
        int Collected=0,Sold=0;
        for(auto Item:A(Eco(),"ledger")){
            auto Row=Item->AsObject();
            if(S(Row,"kind")==TEXT("processing_collect")&&I(Row,"id")==1)++Collected;
            if(S(Row,"kind")==TEXT("sell")&&S(Row,"good")==TEXT("parts"))++Sold;
        }
        FString OnDisk;
        const bool Saved=FFileHelper::LoadFileToString(OnDisk,*R.Save->Path())&&Json(FWayfarerSaveStore::Decode(OnDisk))==Json(G.Session.Data());
        return Make({{"passed",Collected==1&&Sold==1&&Saved},{"received",Collected},{"sold",Sold},{"pickupBalance",Pickup},
            {"endBalance",Credits()},{"cycle",Cycle()},{"price",I(Q,"total")},{"cost",I(Q,"cost")},{"profit",I(Q,"profit")},{"ports",Quotes},{"remainingUnits",I(Parts(),"units")},{"ledgerCost",I(WFBusiness::Summary(G.Session.Data()),"inventoryCost")},
            {"remainingMarkets",WFTradeRoutes::Parts(G.Session.Data(),4-Qty)}});
    }();
    Initial=SavedInitial;
    if(!OrderTrip||!B(OrderTrip,"passed"))return {};
