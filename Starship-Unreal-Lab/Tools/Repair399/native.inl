    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF399_OUT"));
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF336_PHASE"))==TEXT("reopen")){
        Check(TEXT("purchased stock and completed free replacement reopen unchanged"),F.G->Session.IsValid()&&WFPumpStock::Owned(F.D())&&I(F.E(),"pump_cores")==1&&!B(F.E(),"pump_issued"));
        const auto Cases=Parse(Read(Out/TEXT("cases.json")));
        for(const auto& It:Cases->Values){FRun R(Root/(*It.Key));Check(FString(TEXT("separate-process durable case "))+(*It.Key),R.G->Session.IsValid()&&Json(R.D())==Json(It.Value->AsObject()));}
        return Finish();
    }
    auto Seed=FWayfarerSession::Initial();List Paid;Paid.Add(V("BR-001").Data);
    Set(Seed,"serial",2);Set(Seed,"paid",Paid);Set(Seed,"credits",1010);Set(Seed,"economy",WFEconomy::Initial(1010,Paid));
    if(!Check(TEXT("valid untouched pre-inventory campaign"),F.Seed(Seed)))return Finish();
    const auto Old=Read(F.Store->Path()),Before=Json(F.D());const auto Quote=F.G->Session.PumpCoreQuote();
    Check(TEXT("quote has existing 120 CR price and never migrates on inspection"),B(Quote,"ok")&&I(Quote,"price")==120&&Read(F.Store->Path())==Old&&!WFPumpStock::Owned(F.D()));
    F.WriteOk=false;Check(TEXT("purchase refusal leaves money inventory and old file exact"),!F.G->Session.BuyPumpCore(Quote).Ok&&Json(F.D())==Before&&Read(F.Store->Path())==Old);F.WriteOk=true;
    auto Wrong=Clone(Quote);Set(Wrong,"price",1);Check(TEXT("tampered quote cannot buy"),!F.G->Session.BuyPumpCore(Wrong).Ok&&Json(F.D())==Before);
    if(!Check(TEXT("retry purchases once, new envelope and ledger"),F.G->Session.BuyPumpCore(Quote).Ok&&I(F.D(),"credits")==890&&I(F.E(),"pump_cores")==1&&I(Parse(Read(F.Store->Path())),"version")==20&&F.Reload()))return Finish();
    Check(TEXT("repeat purchase cannot charge or duplicate one-piece storage"),!F.G->Session.BuyPumpCore(Quote).Ok&&I(F.D(),"credits")==890&&I(F.E(),"pump_cores")==1);
    TArray<FString> Archives;IFileManager::Get().FindFiles(Archives,*(F.Store->Path()+TEXT(".upgrade-v1-*")),true,false);bool Exact=false;for(auto Name:Archives)Exact|=Read(FPaths::GetPath(F.Store->Path())/Name)==Old;
    Check(TEXT("first explicit procurement preserves exact old envelope"),Exact);
    const auto Stocked=Clone(F.D());auto Cases=Make();
    auto SaveCase=[&](FRun& R){Set(Cases,TCHAR_TO_UTF8(*FPaths::GetCleanFilename(R.Root)),Clone(R.D()));};
    auto Depart=[&](FRun& R){auto S0=FWayfarerSession::FlightFrom(R.D());S0.Dock.Empty();S0.Position=FWayfarerFlight::Port(TEXT("haven"));const bool Ok=R.G->Session.SaveFlight(FWayfarerSession::FlightData(S0));if(Ok)R.G->Flight.State=S0;return Ok;};
    auto Pump=[&](FRun& R){return R.G->Session.SelectOrder(TEXT("medical")).Ok&&R.G->Session.Act(TEXT("accept")).Ok&&R.G->Session.Act(TEXT("load")).Ok&&Depart(R)&&(R.G->Session.AdvanceVoyage(20),WFCold::Broken(R.D()));};
    {
        FRun R(Root/TEXT("save_player"));if(!Check(TEXT("owned core survives departure and develops real pump fault"),R.Seed(Stocked)&&Pump(R)&&I(R.E(),"pump_cores")==1))return Finish();
        if(!Check(TEXT("diagnose isolate and issue do not consume or charge"),R.G->Session.Act(TEXT("diagnose")).Ok&&R.G->Session.Act(TEXT("isolate")).Ok&&R.G->Session.Act(TEXT("spare")).Ok&&I(R.E(),"pump_cores")==0&&B(R.E(),"pump_issued")&&I(R.D(),"credits")==890&&R.Reload()))return Finish();
        const auto Snapshot=Json(R.D()),Bytes=Read(R.Store->Path());R.WriteOk=false;
        Check(TEXT("failed installation leaves held core and diagnosis durable"),!R.G->Session.Act(TEXT("replace")).Ok&&Snapshot==Json(R.D())&&Bytes==Read(R.Store->Path()));R.WriteOk=true;
        Check(TEXT("installation retry consumes one core without a fee"),R.G->Session.Act(TEXT("replace")).Ok&&!B(R.E(),"pump_issued")&&I(R.D(),"credits")==890&&I(M(R.D(),"voyage"),"parts")==0&&R.Reload());
        Check(TEXT("duplicate install rejected; retest clears fault but no second debit"),!R.G->Session.Act(TEXT("replace")).Ok&&R.G->Session.Act(TEXT("retest")).Ok&&!WFCold::Broken(R.D())&&I(WFEconomy::Invoice(R.D()),"parts")==0&&I(R.D(),"credits")==890);
        Check(TEXT("purchase counted as maintenance once"),N(M(WFBusiness::Summary(R.D()),"ongoing"),"maintenance")==120);SaveCase(R);
    }
    {
        FRun R(Root/TEXT("save_crew"));if(!Check(TEXT("crew uses same inventory with material permission but no cash budget"),R.Seed(Stocked)&&R.G->Session.HireEngineer().Ok&&R.G->Session.ConfigureEngineer(true,true,0).Ok&&Pump(R)))return Finish();
        auto Work=[&](int N0,const TCHAR* At){for(int K=0;K<N0;++K)R.G->TickEngineer(1,{At,true,false});};
        Work(4,TEXT("engineering"));Work(1,TEXT("equipment"));Work(3,TEXT("pump"));
        const auto Held=Json(R.D());R.WriteOk=false;Work(1,TEXT("pump"));
        Check(TEXT("robot failed completion retains held piece and exact state"),R.G->EngineerSaveFailed&&Held==Json(R.D())&&B(R.E(),"pump_issued"));R.WriteOk=true;
        Check(TEXT("robot retry uses one piece"),R.G->RetryEngineer());Work(1,TEXT("pump"));Work(2,TEXT("engineering"));
        Check(TEXT("robot completed with no per-use fee and no quantity left"),!WFCold::Broken(R.D())&&!B(R.E(),"pump_issued")&&I(R.E(),"pump_cores")==0&&I(M(R.D(),"voyage"),"parts")==0&&I(M(M(R.D(),"engineer"),"job"),"spent")==0&&R.Reload());SaveCase(R);
    }
    {
        FRun R(Root/TEXT("save_empty"));auto Empty=Clone(Stocked);
        WFPumpStock::Issue(Empty);WFPumpStock::Apply(M(Empty,"economy"),Make({{"kind","pump_install"},{"delta",0},{"serial",1}}));Set(Empty,"spare",false);Set(Empty,"spare_issued",false);
        Check(TEXT("empty persistent stock cannot issue phantom cores"),R.Seed(Empty)&&Pump(R)&&R.G->Session.Act(TEXT("diagnose")).Ok&&R.G->Session.Act(TEXT("isolate")).Ok&&!R.G->Session.Allowed(TEXT("spare"))&&!R.G->Session.Act(TEXT("replace")).Ok&&I(R.D(),"credits")==890);SaveCase(R);
    }
    {
        FRun R(Root/TEXT("save_zero"));
        // Exhaust the remaining 890 CR through actual market transactions, not an unbacked wallet edit.
        Check(TEXT("prepaid core repairs at zero balance"),R.Seed(Stocked)&&R.G->Session.Trade(R.G->Session.Quote(TEXT("food"),2,true)).Ok&&R.G->Session.Trade(R.G->Session.Quote(TEXT("medicine"),2,true)).Ok&&R.G->Session.Trade(R.G->Session.Quote(TEXT("parts"),4,true)).Ok&&I(R.D(),"credits")==0&&Pump(R)&&R.G->Session.Act(TEXT("diagnose")).Ok&&R.G->Session.Act(TEXT("isolate")).Ok&&R.G->Session.Act(TEXT("spare")).Ok&&R.G->Session.Act(TEXT("replace")).Ok&&R.G->Session.Act(TEXT("retest")).Ok&&R.Reload()&&I(R.D(),"credits")==0);SaveCase(R);
    }
    {
        FRun R(Root/TEXT("save_carry"));auto Carry=Clone(Stocked);WFPumpStock::Issue(Carry);
        Check(TEXT("unused held core survives new voyage preparation and reopen"),R.Seed(Carry)&&Pump(R)&&B(R.E(),"pump_issued")&&B(R.D(),"spare")&&R.G->Session.Act(TEXT("diagnose")).Ok&&R.G->Session.Act(TEXT("isolate")).Ok&&R.G->Session.Act(TEXT("replace")).Ok&&R.Reload());SaveCase(R);
        auto Forged=Clone(R.D());Set(M(Forged,"economy"),"pump_cores",1);Check(TEXT("ledger rejects invented stock"),!FWayfarerSession::Valid(Forged));
        Forged=Clone(R.D());Set(M(Forged,"voyage"),"pump_install",1);Check(TEXT("replacement must identify the consumed core entry"),!FWayfarerSession::Valid(Forged));
    }
    {
        FRun R(Root/TEXT("save_legacy_optin"));
        bool OK=R.Seed(Seed)&&Pump(R)&&!B(R.G->Session.PumpCoreQuote(),"ok")&&R.G->Session.Act(TEXT("diagnose")).Ok&&R.G->Session.Act(TEXT("isolate")).Ok&&R.G->Session.Act(TEXT("spare")).Ok&&R.G->Session.Act(TEXT("replace")).Ok&&R.G->Session.Act(TEXT("retest")).Ok;
        auto Arrival=FWayfarerSession::FlightFrom(R.D());Arrival.Dock=TEXT("relay");Arrival.SceneContext=TEXT("relay");Arrival.Position=FWayfarerFlight::Port(TEXT("relay"));
        OK=OK&&R.G->Session.SaveFlight(FWayfarerSession::FlightData(Arrival));if(OK)R.G->Flight.State=Arrival;
        OK=OK&&R.G->Session.Act(TEXT("deliver")).Ok;
        const auto Receipt=Json(M(R.D(),"receipt"));const auto Credits=I(R.D(),"credits");
        OK=OK&&I(M(R.D(),"voyage"),"parts")==120&&R.G->Session.BuyPumpCore(R.G->Session.PumpCoreQuote()).Ok&&Receipt==Json(M(R.D(),"receipt"))&&I(R.D(),"credits")==Credits-120&&!WFPumpStock::Active(R.D())&&R.Reload();
        OK=OK&&R.G->Session.Act(TEXT("next")).Ok&&WFPumpStock::Active(R.D())&&I(M(R.D(),"voyage"),"parts")==0&&I(R.E(),"pump_cores")==1&&R.Reload();
        Check(TEXT("old repair bill survives procurement; only the next voyage adopts inventory"),OK);SaveCase(R);
    }
    // Existing legacy player and robot suites use untouched pre-inventory saves.
    auto Legacy=WFRepairAudit::Run(),CrewLegacy=WFEngineerAudit::Run();
    Check(TEXT("legacy repair and robot billing remain compatible"),B(Legacy,"passed")&&B(CrewLegacy,"passed"));
    FFileHelper::SaveStringToFile(Json(Make({{"repair",Legacy},{"crew",CrewLegacy}})),*(Out/TEXT("legacy.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    auto Core=Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},{"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()}});
    const auto Baseline=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF399_BASECORE"))));
    auto Failures=[](const Map& Report){List Out0;for(const auto& C:A(Report,"checks"))if(!B(C->AsObject(),"pass"))Out0.Add(Get(C->AsObject(),"name"));return V(Out0).Data;};
    for(const auto& It:Core->Values){const auto Report=It.Value->AsObject();Check(FString(TEXT("core baseline comparison "))+(*It.Key),B(Report,"passed")||Equal(Failures(Report),Failures(M(Baseline,TCHAR_TO_UTF8(*It.Key)))));}
    FFileHelper::SaveStringToFile(Json(Core),*(Out/TEXT("core.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    FFileHelper::SaveStringToFile(Json(Cases),*(Out/TEXT("cases.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    return Finish();
