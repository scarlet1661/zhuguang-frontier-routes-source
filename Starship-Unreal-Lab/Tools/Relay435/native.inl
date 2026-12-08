    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF435_OUT"));
    auto Dump=[&](const TCHAR* Name){FFileHelper::SaveStringToFile(Json(F.D()),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    auto Project=[&](){return WFRelayProject::Status(F.D());};
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF435_PHASE"))==TEXT("reopen")){
        Check(TEXT("separate process retains online relay exact stock balance ledger and original campaign"),F.G->Session.IsValid()&&Json(F.D())==Read(Out/TEXT("final-state.json"))&&B(Project(),"online")&&I(Project(),"stock")==23);
        Check(TEXT("restored project cannot consume another batch after reopening"),!B(F.G->Session.RelayQuote(),"ok"));
        return Finish();
    }
    const auto Legacy=Json(F.D()),LegacyDisk=Read(F.Store->Path());
    Check(TEXT("legacy project queries are read only and do not unlock before recovery"),!B(F.G->Session.RelayQuote(),"ok")&&!WFRelayProject::Online(F.E())&&Json(F.D())==Legacy&&Read(F.Store->Path())==LegacyDisk);
    auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF435_SEED"))));
    if(!Check(TEXT("known synthetic recovery campaign opens without upgrading schema15"),Seed&&F.Seed(Seed)&&I(F.D(),"state_schema")==15&&WFRelayProject::Recovered(F.E())&&!Has(F.E(),"relay_project")))return Finish();
    const auto Saved15=Read(F.Store->Path());const int Writes=F.Writes;
    for(int I0=0;I0<10;++I0){Project();F.G->Session.RelayQuote();F.G->Session.OrderOffer(TEXT("relay_supply"));}
    Check(TEXT("recovered legacy campaign is eligible but not silently restored"),F.Writes==Writes&&Read(F.Store->Path())==Saved15&&S(Project(),"phase")==TEXT("materials")&&!B(F.G->Session.OrderOffer(TEXT("relay_supply")),"acceptable"));
    auto Go=[&](const TCHAR* Port){return F.G->ChooseDestination(Port)&&F.Fly(Port)&&F.Drain();};
    auto Job=[&](const TCHAR* Id,const TCHAR* Port){
        if(F.G->Session.Stage()==TEXT("settled")&&!F.G->Act(TEXT("next")))return false;
        return F.G->SelectOrder(Id)&&F.G->Act(TEXT("accept"))&&F.G->Act(TEXT("load"))&&F.Drain()&&F.Fly(Port)&&F.G->Act(TEXT("deliver"))&&F.Drain();
    };
    // Produce the restoration materials through the existing real mine and factory transactions.
    if(!Check(TEXT("earned recovery proceeds fund mining and actual four unit ore procurement"),Go(TEXT("haven"))&&Job(TEXT("mine_supply"),TEXT("mine_surface"))&&F.G->Trade(F.G->Session.Quote(TEXT("ore"),4,true))&&F.Drain()&&Go(TEXT("haven"))))return Finish();
    const auto Processing=F.G->Session.ProcessingQuote();const int InputCost=I(M(Processing,"event"),"input_cost"),JobId=I(M(Processing,"event"),"id");
    if(!Check(TEXT("existing factory converts owned ore to four parts over two physical voyages"),F.G->StartProcessing(Processing)&&F.Drain()&&Go(TEXT("relay"))&&Go(TEXT("haven"))&&F.G->CollectProcessing(JobId)&&F.Drain()&&I(F.Held("parts"),"units")==4&&I(F.Held("parts"),"cost")==InputCost+80))return Finish();
    Check(TEXT("parts cannot be installed at a different port"),!B(F.G->Session.RelayQuote(),"ok"));
    if(!Check(TEXT("player transports manufactured material to abandoned relay"),Go(TEXT("silent_relay"))))return Finish();
    Dump(TEXT("before-install.json"));const auto Q=F.G->Session.RelayQuote(),Before=Clone(F.D());const FString Disk=Read(F.Store->Path());
    if(!Check(TEXT("installation quote exposes four units and full manufactured cost"),B(Q,"ok")&&I(M(Q,"event"),"qty")==4&&I(M(Q,"event"),"cost")==InputCost+80))return Finish();
    F.WriteOk=false;Check(TEXT("failed installation retains money material project schema disk and cargo queue"),!F.G->RestoreRelay(Q)&&Json(F.D())==Json(Before)&&Read(F.Store->Path())==Disk&&!F.Cargo.Busy());F.WriteOk=true;
    auto Forged=Clone(Q);Set(M(Forged,"event"),"cost",0);Check(TEXT("tampered contribution cost cannot confirm"),!F.G->RestoreRelay(Forged)&&Json(F.D())==Json(Before));
    if(!Check(TEXT("retry commits one installation with unloading and no additional cash charge"),F.G->RestoreRelay(Q)&&I(F.D(),"state_schema")==16&&I(F.D(),"credits")==I(Before,"credits")&&I(F.Held("parts"),"units")==0&&S(Project(),"phase")==TEXT("installing")&&F.Cargo.Busy()&&!F.G->RestoreRelay(Q)))return Finish();
    TArray<FString> Archives;IFileManager::Get().FindFiles(Archives,*(F.Store->Path()+TEXT(".upgrade-v24-*")),true,false);bool Exact=false;
    for(auto N:Archives)Exact|=Read(FPaths::GetPath(F.Store->Path())/N)==Disk;
    Check(TEXT("opt in v25 keeps exact previous v24 envelope for rollback"),Exact&&I(Parse(Read(F.Store->Path())),"version")==25);
    Check(TEXT("material contribution is accounted once as regional cost not cash"),N(M(WFBusiness::Summary(F.D()),"ongoing"),"regionCost")==InputCost+80);
    Check(TEXT("pending cargo blocks launch and reopening preserves a single installation"),!F.G->Travel()&&F.Reload()&&F.Drain()&&S(Project(),"phase")==TEXT("installing"));
    const auto Idle=Json(F.D());for(int J=0;J<60;++J)F.G->TickNavigation(.1f,true);
    Check(TEXT("idle and same dock checkpoints cannot accelerate installation or create stock"),Json(F.D())==Idle&&F.G->Session.SaveFlight(FWayfarerSession::FlightData(F.G->Flight.State))&&S(Project(),"phase")==TEXT("installing")&&I(Project(),"stock")==0);
    auto Corrupt=Clone(F.D());Set(M(M(Corrupt,"economy"),"relay_project"),"phase","online");Check(TEXT("forged online flag rejected by ledger replay"),!FWayfarerSession::Valid(Corrupt));
    if(!Check(TEXT("next different port activates relay and unlocks supply order durably"),Go(TEXT("outer_hub"))&&F.Reload()&&B(Project(),"online")&&B(F.G->Session.OrderOffer(TEXT("relay_supply")),"acceptable")))return Finish();
    Dump(TEXT("online-at-hub.json"));
    if(!Check(TEXT("first supply contract reaches relay and increases only delivered stock"),Job(TEXT("relay_supply"),TEXT("silent_relay"))&&I(Project(),"stock")==8&&!F.G->Act(TEXT("deliver"))&&F.Reload()))return Finish();
    const auto Buy=F.G->Session.RepairKitQuote();const auto BeforeBuy=Json(F.D()),BuyDisk=Read(F.Store->Path());
    F.WriteOk=false;Check(TEXT("depot kit purchase refusal leaves delivered stock and wallet unchanged"),!F.G->Session.BuyRepairKit(Buy).Ok&&Json(F.D())==BeforeBuy&&Read(F.Store->Path())==BuyDisk);F.WriteOk=true;
    if(!Check(TEXT("existing repair supply consumes one actual depot unit only once"),F.G->Session.BuyRepairKit(Buy).Ok&&!F.G->Session.BuyRepairKit(Buy).Ok&&I(Project(),"stock")==7&&F.Reload()))return Finish();
    Check(TEXT("relay sells only parts and kits without inventing full trade or yard services"),WFEconomy::CanTrade(F.E(),TEXT("silent_relay"),TEXT("parts"),true)&&!WFEconomy::CanTrade(F.E(),TEXT("silent_relay"),TEXT("parts"),false)&&!WFEconomy::CanTrade(F.E(),TEXT("silent_relay"),TEXT("food"),true)&&!WFCatalog::FindPlace(TEXT("silent_relay"))->HasRepairYard);
    if(!Check(TEXT("two further supply voyages retain capacity and never auto restock depot"),Go(TEXT("outer_hub"))&&I(Project(),"stock")==7&&Job(TEXT("relay_supply"),TEXT("silent_relay"))&&I(Project(),"stock")==15&&Go(TEXT("outer_hub"))&&Job(TEXT("relay_supply"),TEXT("silent_relay"))&&I(Project(),"stock")==23&&Go(TEXT("outer_hub"))&&!B(F.G->Session.OrderOffer(TEXT("relay_supply")),"acceptable")))return Finish();
    Corrupt=Clone(F.D());Set(M(M(M(Corrupt,"economy"),"relay_project"),"stock"),"parts",24);Check(TEXT("fabricated depot inventory rejected"),!FWayfarerSession::Valid(Corrupt));
    Corrupt=Clone(F.D());Set(Corrupt,"state_schema",15);Check(TEXT("new project cannot be disguised as old schema"),!FWayfarerSession::Valid(Corrupt));
    Corrupt=Clone(F.D());Set(M(M(Corrupt,"economy"),"relay_project"),"rules",2);Check(TEXT("future project rules are protected"),WFCatalog::UnsupportedState(Corrupt));
    if(!Check(TEXT("complete recovery manufacture construction supply chain survives durable reopening"),F.Reload()&&FWayfarerSession::Valid(F.D())))return Finish();
    Dump(TEXT("final-state.json"));
    return Finish();
