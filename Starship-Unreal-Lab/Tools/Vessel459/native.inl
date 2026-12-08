    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF459_OUT"));
    auto Export=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    const auto Phase=FPlatformMisc::GetEnvironmentVariable(TEXT("WF459_PHASE"));
    if(Phase==TEXT("core")){
        Export(TEXT("core.json"),Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},
            {"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},{"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}}));
        return Finish();
    }
    auto Q=[&](const TCHAR* Target){return F.G->Session.VesselQuote(Target);};
    auto Change=[&](const TCHAR* Target){return F.G->SwitchVessel(Q(Target));};
    if(Phase==TEXT("reopen")){
        const auto Expected=Parse(Read(Out/TEXT("final.json")));
        if(!Check(TEXT("new process restores exact active K01 and parked C03"),F.G->Session.IsValid()&&Json(Expected)==Json(F.D())))return Finish();
        const int Cash=I(F.D(),"credits");
        Check(TEXT("reopened K01 retains its upgrade damage and cabinet stock"),WFEconomy::Level(F.E(),TEXT("hold"))==1&&I(F.E(),"repair_kits")==1&&I(F.E(),"pump_cores")==1&&FMath::IsNearlyEqual(WFDriveDamage::Capacity(F.D(),true),.67));
        Check(TEXT("reopened switch restores C03 own stocked kit without duplicating funds"),Change(TEXT("commissioned-1"))&&I(F.E(),"repair_kits")==1&&I(F.E(),"pump_cores")==0&&WFEconomy::Level(F.E(),TEXT("hold"))==0&&WFDriveDamage::Capacity(F.D(),true)==1&&I(F.D(),"credits")==Cash&&F.Reload());
        const auto Before=Json(F.D());
        Check(TEXT("second process duplicate target does not write a second switch"),!Change(TEXT("commissioned-1"))&&Json(F.D())==Before);
        // State-level navigation only. This harness has no C03 actor or graphics.
        Check(TEXT("current vessel survives real departure arrival and campaign Fresh"),F.G->ChooseDestination(TEXT("relay"))&&F.Fly(TEXT("relay"))&&F.Reload()&&S(WFVessel::Current(F.D()),"model")==TEXT("snowowl_c03")&&!B(Q(TEXT("legacy-kestrel-0001")),"ok"));
        Check(TEXT("C03 state completes a real freight contract and switches back after settlement"),F.G->ChooseDestination(TEXT("haven"))&&F.G->SelectOrder(TEXT("relief"))&&F.G->Act(TEXT("accept"))&&F.G->Act(TEXT("load"))&&F.Drain()&&F.Fly(TEXT("haven"))&&F.G->Act(TEXT("deliver"))&&F.Drain()&&F.G->Session.Stage()==TEXT("settled")&&Change(TEXT("legacy-kestrel-0001"))&&F.Reload()&&WFEconomy::Level(F.E(),TEXT("hold"))==1&&I(F.E(),"repair_kits")==1);
        Export(TEXT("reopened.json"),F.D());return Finish();
    }
    auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF459_SEED"))));
    if(!Check(TEXT("owned commissioning seed is valid and uses no fleet migration on load"),Seed&&FWayfarerSession::Valid(Seed)&&F.Seed(Seed)&&!Has(F.E(),"fleet")))return Finish();
    // Build the equipment fixture through existing transactions. The industrial
    // haven market does not replenish parts automatically after construction.
    if(!Check(TEXT("fixture earns equipment funds through one existing freight job"),F.G->ChooseDestination(TEXT("relay"))&&F.G->SelectOrder(TEXT("relief"))&&F.G->Act(TEXT("accept"))&&F.G->Act(TEXT("load"))&&F.Drain()&&F.Fly(TEXT("relay"))&&F.G->Act(TEXT("deliver"))&&F.Drain()))return Finish();
    if(!Check(TEXT("fixture procures original ship supplies and transports replacement stock"),F.G->Session.BuyRepairKit(F.G->Session.RepairKitQuote()).Ok&&F.G->Session.BuyPumpCore(F.G->Session.PumpCoreQuote()).Ok&&F.G->Trade(F.G->Session.Quote(TEXT("parts"),2,true))&&F.Drain()&&F.G->ChooseDestination(TEXT("haven"))&&F.Fly(TEXT("haven"))))return Finish();
    if(!Check(TEXT("fixture sells replacement stock then fits original ship hold upgrade"),F.G->Trade(F.G->Session.Quote(TEXT("parts"),2,false))&&F.Drain()&&F.G->Session.Upgrade(F.G->Session.UpgradeQuote(TEXT("hold"))).Ok&&F.Reload()))return Finish();
    auto Damaged=Clone(F.D());Set(Damaged,"ship_drive",WFDriveDamage::Healthy());
    Set(M(M(Damaged,"ship_drive"),"starboard_drive"),"capacity",.67);Set(M(M(Damaged,"ship_drive"),"starboard_drive"),"breached",true);
    if(!Check(TEXT("fixture retains funded inventory and seeded damage under full save validation"),F.Seed(Damaged)&&F.Reload()))return Finish();
    const auto Before=Clone(F.D());const FString Disk=Read(F.Store->Path());const int Cash=I(F.D(),"credits"),Writes=F.Writes;
    Export(TEXT("before.json"),Before);auto Offer=Q(TEXT("commissioned-1"));
    {auto Candidate=Clone(Before);const bool Applied=WFFleet::Apply(Candidate,M(Offer,"event"));
        Export(TEXT("switch-validation.json"),Make({{"applied",Applied},{"valid",FWayfarerSession::Valid(Candidate)},
            {"cold",WFCold::Valid(Candidate)},{"pump",WFPumpStock::Valid(Candidate)},{"economy",WFEconomy::Valid(Candidate)},
            {"hull",WFDriveDamage::ValidHull(Candidate)},{"candidate",Candidate}}));}
    Check(TEXT("viewing parked ship is pure and never makes it production playable"),B(Offer,"ok")&&F.Writes==Writes&&Read(F.Store->Path())==Disk&&!WFVessel::Find(TEXT("snowowl_c03"),1,true)&&Json(F.D())==Json(Before));
    F.G->Session.VesselCandidate=false;Check(TEXT("normal session rejects experimental handover"),!B(Q(TEXT("commissioned-1")),"ok")&&!F.G->SwitchVessel(Offer));F.G->Session.VesselCandidate=true;
    F.G->Session.ReadOnly=true;Check(TEXT("read-only rejects handover"),!F.G->SwitchVessel(Offer));F.G->Session.ReadOnly=false;
    F.G->Pause();const int PausedWrites=F.Writes;Check(TEXT("paused gameplay rejects handover"),!F.G->SwitchVessel(Offer)&&F.Writes==PausedWrites);F.G->Resume();F.Remote();
    Check(TEXT("unknown ship and unowned identity are rejected"),!B(Q(TEXT("commissioned-99")),"ok"));
    auto Forged=Clone(Offer);Set(M(Forged,"event"),"delta",1000);Check(TEXT("forged handover cannot create cash"),!F.G->SwitchVessel(Forged)&&Json(F.D())==Json(Before));
    F.WriteOk=false;const int BeforeRefusalWrites=F.Writes;
    Check(TEXT("failed write preserves ship equipment damage money schema and original bytes"),!F.G->SwitchVessel(Offer)&&F.Writes==BeforeRefusalWrites+1&&Json(F.D())==Json(Before)&&Read(F.Store->Path())==Disk&&!F.Cargo.Busy());F.WriteOk=true;
    if(!Check(TEXT("retry switches once with original damaged K01 parked intact"),F.G->SwitchVessel(Offer)&&S(WFVessel::Current(F.D()),"model")==TEXT("snowowl_c03")&&I(F.D(),"credits")==Cash&&I(F.D(),"state_schema")==20&&!F.G->SwitchVessel(Offer)))return Finish();
    auto Ships=M(WFFleet::Book(F.E()),"ships"),Parked=Ships->GetObjectField(TEXT("legacy-kestrel-0001"));
    Check(TEXT("C03 does not inherit K01 upgrades spare parts or damage"),WFEconomy::Capacity(F.E())==32&&WFEconomy::Level(F.E(),TEXT("hold"))==0&&I(F.E(),"repair_kits")==0&&I(F.E(),"pump_cores")==0&&WFDriveDamage::Capacity(F.D(),true)==1&&Equal(Get(M(Parked,"condition"),"ship_drive"),Get(Before,"ship_drive"))&&I(M(Parked,"supplies"),"repair_kits")==1&&I(M(Parked,"supplies"),"pump_cores")==1);
    TArray<FString> Archives;IFileManager::Get().FindFiles(Archives,*(F.Store->Path()+TEXT(".upgrade-v28-*")),true,false);bool Exact=false;
    for(auto Name:Archives)Exact|=Read(FPaths::GetPath(F.Store->Path())/Name)==Disk;
    Check(TEXT("first handover keeps exact schema19 envelope and new envelope29"),Exact&&I(Parse(Read(F.Store->Path())),"version")==29&&F.Reload());
    Check(TEXT("K01-only refit and module manufacturing cannot be bought on C03"),!B(F.G->Session.UpgradeQuote(TEXT("hold")),"ok")&&!B(F.G->Session.ManufacturingQuote(),"ok"));
    Export(TEXT("snowowl.json"),F.D());
    const int OldKitPrice=I(F.G->Session.RepairKitQuote(),"price");
    if(!Check(TEXT("C03 replenishment uses the real kit purchase transaction"),F.G->Session.BuyRepairKit(F.G->Session.RepairKitQuote()).Ok&&I(F.E(),"repair_kits")==1&&F.Reload()))return Finish();
    const int AfterKit=I(F.D(),"credits");(void)OldKitPrice;
    if(!Check(TEXT("switching back restores original K01 instead of repairing or cloning it"),Change(TEXT("legacy-kestrel-0001"))&&WFEconomy::Level(F.E(),TEXT("hold"))==1&&WFEconomy::Capacity(F.E())==28&&I(F.E(),"repair_kits")==1&&I(F.E(),"pump_cores")==1&&FMath::IsNearlyEqual(WFDriveDamage::Capacity(F.D(),true),.67)&&I(F.D(),"credits")==AfterKit&&F.Reload()))return Finish();
    Export(TEXT("final.json"),F.D());
    const auto Final=Clone(F.D());
    {FRun R(Root/TEXT("save_cargo"));R.Seed(Final);auto Buy=R.G->Session.Quote(TEXT("water"),1,true);
        bool Ok=R.G->Trade(Buy)&&!B(R.G->Session.VesselQuote(TEXT("commissioned-1")),"ok")&&R.Drain();
        Ok&=R.G->Trade(R.G->Session.Quote(TEXT("water"),1,false));auto Empty=R.G->Session.VesselQuote(TEXT("commissioned-1"));
        Check(TEXT("empty accounting hold cannot switch while physical unloading remains"),Ok&&R.Cargo.Busy()&&B(Empty,"ok")&&!R.G->SwitchVessel(Empty)&&R.Drain()&&R.G->SwitchVessel(Empty));}
    {FRun R(Root/TEXT("save_contract"));R.Seed(Final);const auto OfferBefore=R.G->Session.VesselQuote(TEXT("commissioned-1"));
        Check(TEXT("active contract and stale pre-contract offer block switching"),R.G->SelectOrder(TEXT("relief"))&&R.G->Act(TEXT("accept"))&&!R.G->SwitchVessel(OfferBefore)&&!B(R.G->Session.VesselQuote(TEXT("commissioned-1")),"ok"));}
    {FRun R(Root/TEXT("save_issued"));R.Seed(Final);
        Check(TEXT("issued repair kit blocks handover until actually returned"),R.G->Session.MoveRepairKit(true).Ok&&!B(R.G->Session.VesselQuote(TEXT("commissioned-1")),"ok")&&R.G->Session.MoveRepairKit(false).Ok&&B(R.G->Session.VesselQuote(TEXT("commissioned-1")),"ok"));}
    {FRun R(Root/TEXT("save_race"));R.Seed(Final);auto OfferBefore=R.G->Session.VesselQuote(TEXT("commissioned-1"));auto D=Clone(R.D());Set(M(M(D,"ship_drive"),"starboard_drive"),"capacity",.5);R.Seed(D);
        Check(TEXT("new damage invalidates old quote without changing ships"),!R.G->SwitchVessel(OfferBefore)&&WFDriveDamage::Capacity(R.D(),true)==.5);}
    {FRun R(Root/TEXT("save_writer"));R.Seed(Final);const auto OfferBefore=R.G->Session.VesselQuote(TEXT("commissioned-1"));auto Other=FWayfarerSaveStore::Fixture(R.Root);auto D=Other->Load();Journal(D,TEXT("separate synthetic writer"));const bool Wrote=Other->Persist(D);const FString Bytes=Read(Other->Path());
        Check(TEXT("concurrent save is not overwritten by stale handover"),Wrote&&!R.G->SwitchVessel(OfferBefore)&&Read(Other->Path())==Bytes&&Json(R.D())==Json(Final));}
    {bool OK=true;for(int K=0;K<3;K++){auto D=Clone(Final),Fleet=M(M(D,"economy"),"fleet");
        if(K==0)Set(Fleet,"active","unknown");if(K==1)Set(Fleet->GetObjectField(TEXT("ships"))->GetObjectField(TEXT("commissioned-1"))->GetObjectField(TEXT("supplies")),"repair_kits",2);
        if(K==2)Set(A(M(D,"economy"),"ledger").Last()->AsObject(),"to","unknown");OK&=!FWayfarerSession::Valid(D);}
        Check(TEXT("forged active ship parked supplies and ledger destination are rejected"),OK);}
    {FRun R(Root/TEXT("save_future"));R.Seed(Final);auto D=Clone(Final);Set(M(M(D,"economy"),"fleet"),"rules",2);const auto Bytes=FWayfarerSaveStore::Encode(D);FFileHelper::SaveStringToFile(Bytes,*R.Store->Path(),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);auto Guard=FWayfarerSaveStore::Fixture(R.Root);Guard->Load();
        Check(TEXT("future fleet rules protect main file instead of loading old K01 backup"),Guard->ReadOnly&&!Guard->Persist(Final)&&Read(Guard->Path())==Bytes);}
    Check(TEXT("original switch ledger row never enters trade profit or ownership cost twice"),N(WFBusiness::Summary(Final),"ownedShipCost")==8460&&N(M(WFBusiness::Summary(Final),"ongoing"),"tradeProfit")==N(M(WFBusiness::Summary(Before),"ongoing"),"tradeProfit"));
    return Finish();
