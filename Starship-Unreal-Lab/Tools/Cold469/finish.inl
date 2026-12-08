    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF469_OUT"));
    auto Export=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    const FString Phase=FPlatformMisc::GetEnvironmentVariable(TEXT("WF469_PHASE"));
    if(Phase==TEXT("reopen")){
        const auto Expected=Parse(Read(Out/TEXT("switched.json")));
        Check(TEXT("second process restores repaired ship switch and exact durable state"),Expected&&Json(F.D())==Json(Expected)&&!F.Store->ReadOnly&&!WFCold::Broken(F.D())&&WFFleet::Model(F.E())==TEXT("kestrel_k01"));
        return Finish();
    }
    const FString Prior=FPlatformMisc::GetEnvironmentVariable(TEXT("WF469_PRIOR"));
    const auto Unrepaired=Parse(Read(Prior/TEXT("carried-available.json"))),Repaired=Parse(Read(Prior/TEXT("repaired.json")));
    auto AtHome=[&](const Map& D){auto P=Clone(D);const auto Home=FWayfarerFlight::Port(TEXT("haven"));Set(P,"flight",FWayfarerSession::FlightData({TEXT("haven"),Home,0,0,TEXT("haven")}));return P;};
    Check(TEXT("previous repair checkpoints remain valid with identical candidate"),Unrepaired&&Repaired&&FWayfarerSession::Valid(Unrepaired)&&FWayfarerSession::Valid(Repaired));
    if(!Passed)return Finish();
    // Synthetic berth only: no claim about a return flight or physical clearance.
    if(!Check(TEXT("unrepaired test berth has its required stellar scene context"),F.Seed(AtHome(Unrepaired))))return Finish();
    F.G->Session.VesselCandidate=true;
    const auto Blocked=F.G->Session.VesselQuote(TEXT("legacy-kestrel-0001"));
    Check(TEXT("existing swap guard specifically rejects unresolved cooling"),!B(Blocked,"ok")&&S(Blocked,"message")==TEXT("请先结束维修作业。")&&WFCold::Broken(F.D()));
    if(!Check(TEXT("completed repair fixture restores switch eligibility"),F.Seed(AtHome(Repaired))))return Finish();
    F.G->Session.VesselCandidate=true;
    const auto Quote=F.G->Session.VesselQuote(TEXT("legacy-kestrel-0001"));
    if(!Check(TEXT("switch after completed repair keeps money and does not transfer old cooling fault"),B(Quote,"ok")&&F.G->Session.SwitchVessel(Quote).Ok&&F.G->Session.Flush()&&WFFleet::Model(F.E())==TEXT("kestrel_k01")&&!WFCold::Broken(F.D())&&I(F.D(),"credits")==I(Repaired,"credits")))return Finish();
    Export(TEXT("switched.json"),F.D());
    const auto Settled=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF469_SETTLED"))));
    auto Fan=Clone(Settled);Set(M(Fan,"voyage"),"plan","fan");Set(M(Fan,"voyage"),"event","fan");
    FRun H(Root/TEXT("save_settled_fan"));
    Check(TEXT("settled fan fault retains free diagnose reset and reload without changing invoice"),H.Seed(Fan)&&H.G->Session.Act(TEXT("diagnose")).Ok&&H.G->Session.Act(TEXT("restart_fan")).Ok&&H.Reload()&&!WFCold::Broken(H.D())&&I(H.D(),"credits")==I(Settled,"credits")&&Json(M(H.D(),"receipt"))==Json(M(Settled,"receipt")));
    Export(TEXT("fan-repaired.json"),H.D());
    Export(TEXT("core.json"),Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},
        {"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},{"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}}));
    return Finish();
