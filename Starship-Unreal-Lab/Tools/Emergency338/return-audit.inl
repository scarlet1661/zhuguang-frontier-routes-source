    if (FPlatformMisc::GetEnvironmentVariable(TEXT("WF336_PHASE"))==TEXT("reopen")) {
        Check(TEXT("signed cargo, contact and destination survive separate process"),
            !F.Store->ReadOnly && F.G->Session.IsValid() && F.G->Session.DeliveryPort()==TEXT("mine_surface") &&
            WFSecurity::Phase(F.D())==TEXT("decision") && I(M(M(F.D(),"contract_terms"),"security"),"tier")==3);
        return Finish();
    }
    auto TestArrival=[&](const FString& Dock,const FString& Signed,bool Saved,const TCHAR* Expected) {
        FWayfarerFlight Flight;
        Flight.State.Dock.Empty(); Flight.Destination=Dock; Flight.DeliveryPort=Signed;
        const bool Surface=WFCatalog::IsSurface(Dock);
        if(!Flight.ConfigureSurfacePort(WFSurface::MiningProfile(),[](FVector3f,FVector3f){return true;})) return false;
        Flight.Cruise=Flight.Docking=true; Flight.Leg=TEXT("arrive");
        Flight.State.Position=Flight.Port(Dock)+(Surface?FVector3f(0,.01f,0):FVector3f(0,0,.01f));
        Flight.Persist=[Saved](const FWayfarerFlightSnapshot&,bool){return Saved;};
        for(int J=0;J<10 && !Flight.SaveFailed && Flight.State.Dock.IsEmpty();++J) Flight.Tick(.1f,true);
        return Saved ? Flight.State.Dock==Dock && Flight.Notice==Expected :
            Flight.State.Dock.IsEmpty() && Flight.SaveFailed && !Flight.Notice.Contains(TEXT("委托未交付"));
    };
    Check(TEXT("free docking has no settlement promise"),TestArrival(TEXT("relay"),TEXT(""),true,TEXT("已停靠")));
    Check(TEXT("station stopover retains contract notice"),TestArrival(TEXT("relay"),TEXT("mine_surface"),true,TEXT("已停靠 · 委托未交付")));
    Check(TEXT("surface stopover retains contract notice"),TestArrival(TEXT("mine_surface"),TEXT("relay"),true,TEXT("已着陆 · 委托未交付")));
    Check(TEXT("signed station docking and surface landing retain delivery notice"),
        TestArrival(TEXT("relay"),TEXT("relay"),true,TEXT("已停靠，可一键卸货结算。")) &&
        TestArrival(TEXT("mine_surface"),TEXT("mine_surface"),true,TEXT("已着陆，可一键卸货结算。")));
    Check(TEXT("failed docking checkpoint leaves ship undocked without success notice"),
        TestArrival(TEXT("relay"),TEXT("mine_surface"),false,TEXT("")));
    int Yards=0;
    for(const auto& Port:WFCatalog::Places()) if(Port.HasRepairYard) ++Yards;
    Check(TEXT("only haven has a shipyard"),Yards==1 && WFCatalog::FindPlace(TEXT("haven"))->HasRepairYard);
    const auto Route=WFStellar::Plan(TEXT("agri_surface"),TEXT("mine_surface"),true);
    auto Measure=[&](const char* Key,FVector3d Position){
        Map Distances=Make(); FString Nearest; double Best=TNumericLimits<double>::Max();
        for(const auto& Place:WFStellar::Locations()){
            const double D=(Position-Place.Frame.Origin).Size(); Distances->SetNumberField(Place.Id,D);
            if(D<Best){Best=D;Nearest=Place.Id;}
        }
        Set(Stats,Key,Make({{"straightLineMetres",Distances},{"nearestGeometric",Nearest}})); return Nearest;
    };
    if(!Check(TEXT("midpoint of catalogued stellar route is closest to relay by distance"),
        Route.Valid && Measure("nominalMidpoint",WFStellar::Along(Route,.5))==TEXT("relay")))return Finish();
    F.G->Session.DriveDamageCandidate=true;
    if(!Check(TEXT("free flight reaches food contract origin"),F.G->Session.DeliveryPort().IsEmpty() &&
        F.G->ChooseDestination(TEXT("agri_surface")) && F.Fly(TEXT("agri_surface"))))return Finish();
    if(!Check(TEXT("sign and load eight units to the mining port"),F.G->ChooseDestination(TEXT("mine_surface")) &&
        F.G->SelectOrder(TEXT("mine_food")) && F.G->Act(TEXT("accept")) && F.G->Session.DeliveryPort()==TEXT("mine_surface") &&
        F.G->Session.BatchCount()==2 && F.G->Act(TEXT("load")) && F.Drain() && F.G->Travel()))return Finish();
    for(int T=0;T<20000 && WFSecurity::Phase(F.D())!=TEXT("decision") && !F.G->Flight.SaveFailed;++T)F.G->TickNavigation(.05f,true);
    WFTransit::FPlan Plan; WFTransit::FState State;
    const auto Contact=M(M(M(F.D(),"voyage"),"interception"),"contact");
    if(!Check(TEXT("real signed food voyage contacts at the destination approach"),
        WFSecurity::Phase(F.D())==TEXT("decision") && WFTransit::Restore(Contact,Plan,State) &&
        Measure("installedContact",WFTransit::Position(Plan,State))==TEXT("mine_surface")))return Finish();
    Check(TEXT("contact snapshot retains signed endpoints and no delivery in flight"),
        Plan.Route.Origin==TEXT("agri_surface") && Plan.Route.Destination==F.G->Session.DeliveryPort() &&
        !F.G->Session.Allowed(TEXT("deliver")) && F.Reload());
    return Finish();
