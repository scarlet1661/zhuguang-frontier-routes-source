// Only the existing isolated UE commandlet links this test entry.
WFData::Map RunOutlets293(AWayfarerGameRuntime& R,bool Visual){
    FString Bytes;
    if(!FFileHelper::LoadFileToString(Bytes,*FPlatformMisc::GetEnvironmentVariable(TEXT("WF293_INPUT"))))return {};
    auto Initial=M(Parse(Bytes),"finalState");
    if(!FWayfarerSession::Valid(Initial))return {};
    const bool OwnSlate=!FSlateApplication::IsInitialized();
    if(OwnSlate){
        FSlateApplication::Create(MakeShareable(FNullApplication::CreateNullApplication()));
        if(Visual)FSlateApplication::Get().InitializeRenderer(FModuleManager::LoadModuleChecked<ISlateRHIRendererModule>("SlateRHIRenderer").CreateSlateRHIRenderer());
        else FSlateApplication::Get().InitializeRenderer(FModuleManager::LoadModuleChecked<ISlateNullRendererModule>("SlateNullRenderer").CreateSlateNullRenderer());
    }
    ON_SCOPE_EXIT{if(OwnSlate)FSlateApplication::Shutdown();};
    auto Font=LoadObject<UFont>(nullptr,TEXT("/Game/Wayfarer/Runtime/FreightArt132/HarmonyOSSans.HarmonyOSSans"));
    List Trades;bool Ok=true;const auto Projection=WFTradeRoutes::Parts(Initial,4);
    auto Fixture=[&](const FString& Name){
        R.Game.Reset();R.Save=FWayfarerSaveStore::Fixture(R.FixtureDirectory/(TEXT("save_")+Name));
        if(!R.Save)return false;
        R.Save->Load();if(!R.Save->Persist(Initial))return false;
        R.Cargo->Model=FWayfarerCargo();
        R.Game=MakeUnique<FWayfarerGameplay>(Clone(Initial),R.Cargo->Model,[&R](const Map& D){return R.Save->Persist(D);},[](int Lo,int){return Lo==0?99:18;});
        R.Game->StellarEnabled=true;R.Game->Resume();R.Game->External=true;return true;
    };
    auto Fly=[&](const FString& Dest){
        auto& G=*R.Game;if(G.Session.Dock()==Dest)return true;
        if(!G.ChooseDestination(Dest)||!G.Travel())return false;
        G.External=false;
        for(int I=0;I<30000&&G.Session.Dock().IsEmpty()&&!G.Flight.SaveFailed;++I)G.TickNavigation(.04f,true);
        G.External=true;return G.Session.Dock()==Dest;
    };
    if(!Fixture(TEXT("widget")))return {};
    const FString Before=Json(R.Game->Session.Data());
    const FString Picture=Visual?FPlatformMisc::GetEnvironmentVariable(TEXT("WF293_PICTURE")):FString();
    {
        auto UI=SNew(SWayfarerClient).Runtime(&R).Font(Font);
        Ok=UI->CheckOutlets293(Picture)&&Json(R.Game->Session.Data())==Before;
    }
    if(Visual)return Make({{"passed",Ok},{"actualTradeWidget",true}});
    for(const FString Port:{FString(TEXT("haven")),FString(TEXT("relay")),FString(TEXT("meadow")),FString(TEXT("detour"))}){
        if(!Fixture(Port))return {};
        auto& G=*R.Game;const bool Later=Port==TEXT("detour");
        if(Later&&!Fly(TEXT("relay")))return {};
        const FString Buyer=Later?TEXT("meadow"):Port;
        const auto AtOrigin=WFTradeRoutes::Parts(G.Session.Data(),4);
        const auto Food=WFTradeRoutes::Food(G.Session.Data());
        Ok &= !B(Food,"available")&&!B(WFTradeRoutes::Parts(G.Session.Data(),5),"available");
        Map Expected;
        for(auto Value:A(AtOrigin,"rows")){
            auto Row=Value->AsObject();
            if(S(Row,"port")==Buyer)Expected=Row;
            if(WFCatalog::IsSurface(S(Row,"port")))Ok &= !B(Row,"canSell");
        }
        if(!Expected||!Fly(Buyer))return {};
        const auto Balance=I(G.Session.Data(),"credits"),Missing=WFEconomy::Remaining(M(G.Session.Data(),"economy"));
        const auto Q=G.Session.Quote(TEXT("parts"),4,false);
        if(!B(Q,"ok")||!G.Trade(Q))return {};
        const int32 Cash=I(G.Session.Data(),"credits")-Balance;
        const int32 Cycle=I(M(M(G.Session.Data(),"economy"),"market"),"cycle");
        const int32 Allocated=Missing-WFEconomy::Remaining(M(G.Session.Data(),"economy"));
        Ok &= I(Q,"cost")==326 && I(Expected,"total")==Cash && I(Expected,"profit")==Cash-326 && I(Expected,"supplied")==Allocated;
        Ok &= I(M(M(M(G.Session.Data(),"economy"),"hold"),"parts"),"units")==0;
        {
            auto UI=SNew(SWayfarerClient).Runtime(&R).Font(Font);Ok &= UI->NoOutlets293();
        }
        FString OnDisk;Ok &= FFileHelper::LoadFileToString(OnDisk,*R.Save->Path())&&Json(FWayfarerSaveStore::Decode(OnDisk))==Json(G.Session.Data());
        Trades.Add(V(Make({{"port",Buyer},{"viaRelay",Later},{"cycle",Cycle},{"proceeds",Cash},{"profit",I(Q,"profit")},{"cost",I(Q,"cost")},{"estimatedBeforeDeparture",I(Expected,"total")},{"greenhouseSupplied",Allocated}})).Data);
    }
    return Make({{"passed",Ok},{"actualTradeWidget",true},{"readOnlyProjection",Before==Json(Initial)},{"initialComparison",Projection},{"receipts",Trades}});
}
