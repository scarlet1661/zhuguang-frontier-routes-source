    List Saves,Frames;
    for(int J=0;J<32;++J){
        if(!Fixture(FString::Printf(TEXT("timing_%d"),J)))return {};
        auto& G=*R.Game;const auto Q=G.Session.Quote(TEXT("parts"),4,false);
        Writes.Reset();const double Start=FPlatformTime::Seconds();
        if(!G.Trade(Q))return {};
        const double TotalMs=(FPlatformTime::Seconds()-Start)*1000.;
        if(Writes.Num()!=1||!G.Cargo.Busy()||G.Cargo.PendingUnits()!=4||I(G.Session.Data(),"credits")!=2662)return {};
        Saves.Add(V(Make({{"persistMs",Writes[0]},{"tradeAndEnqueueMs",TotalMs}})).Data);
    }
    if(!Fixture(TEXT("helm")))return {};
    auto& G=*R.Game;G.SetPresentationView(false,true);G.Session.SmoothFlightCandidate=true;
    if(!G.ChooseDestination(TEXT("relay"))||!G.Travel())return {};
    bool Found=false;
    for(int J=0;J<12000&&G.Session.Dock().IsEmpty();++J){
        G.TickNavigation(.05f,true);
        const auto S0=WFUI225::Read(G);
        if(!G.Flight.State.StellarTransfer&&S0.Auto&&!G.Flight.Docking&&S0.Speed>=12&&G.Flight.State.SceneContext==TEXT("relay")){Found=true;break;}
    }
    if(!Found){UE_LOG(LogTemp,Error,TEXT("MAIN301 no local auto approach"));return {};}
    auto Capture=[&](const char* Event){
        const auto S0=WFUI225::Read(G);const FString Before=Json(G.Session.Data());
        Frames.Add(V(Make({{"frame",Event},{"modeId",S0.ModeId},{"mode",S0.Mode},{"auto",S0.Auto},{"docked",S0.Docked},{"dynamicVisible",S0.DynamicVisible},
            {"segment",S0.Segment},{"destination",S0.Destination},{"distance",S0.Distance},{"eta",S0.Eta},{"speedMps",S0.Speed},
            {"bearingValid",S0.Guide.Valid},{"rightDeg",S0.Guide.RightDegrees},{"upDeg",S0.Guide.UpDegrees},{"adviceId",S0.Approach.AdviceId},
            {"readout",WFFlightGuidance::Readout(S0)},{"exterior",FWayfarerUIPresentation().ExteriorReadout(S0)}})).Data);
        return Before==Json(G.Session.Data());
    };
    if(!Capture("autoApproach"))return {};
    const double Previous=WFUI225::Read(G).Speed;G.Stop();
    if(!Capture("brakeEdge"))return {};
    for(int J=0;J<12;++J)G.TickNavigation(.05f,true);
    if(WFUI225::Read(G).Auto||WFUI225::Read(G).Speed>=Previous||!Capture("manualAfter600ms"))return {};
    if(!G.Travel()||!WFUI225::Read(G).Auto||!Capture("navigatorResumed"))return {};
    G.Pause();if(WFUI225::Read(G).DynamicVisible||!Capture("paused"))return {};
    return Make({{"passed",true},{"readOnlyProjection",true},{"receipts",Frames},{"timing",Saves},{"clock","platform monotonic, milliseconds"}});
}
