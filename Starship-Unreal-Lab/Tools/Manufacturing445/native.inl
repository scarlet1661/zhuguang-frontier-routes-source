    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF445_OUT"));
    auto Export=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    const FString Phase=FPlatformMisc::GetEnvironmentVariable(TEXT("WF445_PHASE"));
    if(Phase==TEXT("followup")){
        const auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF445_SEED"))));
        const FString Original=FWayfarerSaveStore::Encode(Seed);const int OldEnvelope=I(Parse(Original),"version");
        TArray<FString> Archives;IFileManager::Get().FindFiles(Archives,*(F.Store->Path()+FString::Printf(TEXT(".upgrade-v%d-*"),OldEnvelope)),true,false);bool Exact=false;for(auto N:Archives)Exact|=Read(FPaths::GetPath(F.Store->Path())/N)==Original;
        Check(TEXT("corrected archive probe uses envelope24 rather than state schema15, exact original bytes preserved"),Exact&&I(Parse(Read(F.Store->Path())),"version")==27);
        FRun R(Root/TEXT("save_ore_corrected"));
        const bool Bought=R.Seed(Seed)&&R.G->ChooseDestination(TEXT("mine_surface"))&&R.Fly(TEXT("mine_surface"))&&R.G->Trade(R.G->Session.Quote(TEXT("ore"),4,true))&&R.Drain()&&R.G->ChooseDestination(TEXT("haven"))&&R.Fly(TEXT("haven"));
        const bool Started=Bought&&R.G->StartProcessing(R.G->Session.ProcessingQuote())&&R.Drain();const auto Q=R.G->Session.ManufacturingQuote();
        Check(TEXT("corrected shared queue probe procures real stocked ore then blocks module job without consuming parts"),Started&&!B(Q,"ok")&&S(Q,"message")==TEXT("请先领取加工成品。")&&I(R.Held("parts"),"units")==4&&R.Reload());
        Export(TEXT("corrected-queue.json"),Make({{"bought",Bought},{"processingStarted",Started},{"quote",Q},{"state",R.D()}}));
        return Finish();
    }
    if(Phase==TEXT("core")){
        Export(TEXT("core.json"),Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},
            {"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},{"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}}));
        return Finish();
    }
    if(Phase==TEXT("reopen")){
        const auto Expected=Parse(Read(Out/TEXT("installed.json")));
        Check(TEXT("second process restores the exact manufactured ownership and ledger"),F.G->Session.IsValid()&&Json(F.D())==Json(Expected)&&WFShipProfile::OwnedCold(F.E())&&WFShipProfile::Current(F.E())==TEXT("cold_chain"));
        const auto Before=Json(F.D());Check(TEXT("second process cannot repeat module installation or duplicate payment"),!F.G->InstallManufacturedModule(1)&&Json(F.D())==Before&&!B(F.G->Session.ManufacturingQuote(),"ok"));
        return Finish();
    }
    const auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF445_SEED"))));
    if(!Check(TEXT("previous accepted independent parts campaign remains valid without migration"),Seed&&FWayfarerSession::Valid(Seed)&&F.Seed(Seed)&&!Has(F.E(),"manufacturing")&&!WFShipProfile::OwnedCold(F.E())&&I(F.Held("parts"),"units")==4))return Finish();
    const auto Before=Clone(F.D());const FString BeforeDisk=Read(F.Store->Path());const int Credits=I(F.D(),"credits"),Cost=I(F.Held("parts"),"cost"),OldSchema=I(Parse(BeforeDisk),"version");
    auto Q=F.G->Session.ManufacturingQuote();const int Job=I(M(Q,"event"),"id"),PriorWrites=F.Writes;
    Check(TEXT("manufacturing quote uses existing four parts plus 150 and two arrivals; reading does not write"),B(Q,"ok")&&I(Q,"price")==150&&I(M(Q,"event"),"input_cost")==Cost&&I(M(Q,"event"),"ready_cycle")-I(M(Q,"event"),"cycle")==2&&!B(WFManufacturing::Status(F.D()),"active")&&F.Writes==PriorWrites&&Read(F.Store->Path())==BeforeDisk);
    F.G->Pause();const auto PausedWrites=F.Writes;Check(TEXT("paused gameplay rejects new work"),!F.G->StartManufacturing(Q)&&F.Writes==PausedWrites);F.G->Resume();F.Remote();
    F.G->Session.ReadOnly=true;Check(TEXT("read-only campaign rejects manufacturing"),!B(F.G->Session.ManufacturingQuote(),"ok")&&!F.G->StartManufacturing(Q));F.G->Session.ReadOnly=false;
    auto Forged=Clone(Q);Set(M(Forged,"event"),"fee",0);Check(TEXT("forged quote cannot submit"),!F.G->StartManufacturing(Forged)&&Json(F.D())==Json(Before));
    F.WriteOk=false;Check(TEXT("failed payment preserves money material schema disk queue and machinery"),!F.G->StartManufacturing(Q)&&Json(F.D())==Json(Before)&&Read(F.Store->Path())==BeforeDisk&&!F.Cargo.Busy());F.WriteOk=true;
    if(!Check(TEXT("retry accepts exactly one paid job and enqueues real material unload"),F.G->StartManufacturing(Q)&&F.Cargo.Busy()&&I(F.D(),"credits")==Credits-150&&I(F.Held("parts"),"units")==0&&I(F.D(),"state_schema")==18&&B(WFManufacturing::Status(F.D()),"active")))return Finish();
    const auto Started=Clone(F.D());Export(TEXT("started.json"),Started);
    TArray<FString> Archives;IFileManager::Get().FindFiles(Archives,*(F.Store->Path()+FString::Printf(TEXT(".upgrade-v%d-*"),OldSchema)),true,false);bool Exact=false;for(auto N:Archives)Exact|=Read(FPaths::GetPath(F.Store->Path())/N)==BeforeDisk;
    Check(TEXT("first explicit commit archives exact old bytes and uses envelope27"),Exact&&I(Parse(Read(F.Store->Path())),"version")==27);
    Check(TEXT("repeat confirmation and departure are blocked while material unload is busy"),!F.G->StartManufacturing(Q)&&!F.G->Travel());
    Check(TEXT("restart retains one paid job and resumes material unload"),F.Reload()&&F.Drain()&&I(F.D(),"credits")==Credits-150&&I(WFManufacturing::Status(F.D()),"remaining")==2);
    Check(TEXT("factory owns input cost without making cargo or extra investment"),N(WFBusiness::Summary(F.D()),"manufacturingCost")==Cost+150&&WFEconomy::Units(F.E())==0&&N(M(WFBusiness::Summary(F.D()),"ongoing"),"investment")==N(M(WFBusiness::Summary(Before),"ongoing"),"investment"));
    Check(TEXT("shared factory queue and direct cold purchase cannot duplicate active module"),!B(F.G->Session.ProcessingQuote(),"ok")&&!B(F.G->Session.UpgradeQuote(TEXT("profile_cold_chain")),"ok")&&!F.G->InstallManufacturedModule(Job));
    const auto Idle=Json(F.D());for(int J=0;J<100;J++)F.G->TickNavigation(.1f,true);
    Check(TEXT("waiting and saving at one dock do not advance production"),Json(F.D())==Idle&&F.Reload()&&I(WFManufacturing::Status(F.D()),"remaining")==2);
    if(!Check(TEXT("real outbound navigation advances one cycle but other port cannot install"),F.G->ChooseDestination(TEXT("meadow"))&&F.Fly(TEXT("meadow"))&&I(WFManufacturing::Status(F.D()),"remaining")==1&&!F.G->InstallManufacturedModule(Job)))return Finish();
    if(!Check(TEXT("real return navigation completes module at haven"),F.G->ChooseDestination(TEXT("haven"))&&F.Fly(TEXT("haven"))&&B(WFManufacturing::Status(F.D()),"canInstall")&&F.Reload()))return Finish();
    const auto Ready=Clone(F.D());Export(TEXT("ready.json"),Ready);const FString ReadyDisk=Read(F.Store->Path());
    {FRun R(Root/TEXT("save_reserved"));Check(TEXT("unfinished contract cannot install while factory keeps ready component"),R.Seed(Ready)&&R.G->SelectOrder(TEXT("bulk"))&&R.G->Act(TEXT("accept"))&&!R.G->InstallManufacturedModule(Job)&&B(WFManufacturing::Status(R.D()),"ready"));}
    {FRun R(Root/TEXT("save_occupied"));Check(TEXT("own freight prevents installation and remains on ship"),R.Seed(Ready)&&R.G->Trade(R.G->Session.Quote(TEXT("parts"),1,true))&&R.Drain()&&!R.G->InstallManufacturedModule(Job)&&I(R.Held("parts"),"units")==1&&B(WFManufacturing::Status(R.D()),"ready"));}
    F.WriteOk=false;Check(TEXT("failed installation preserves ready component wallet profile ownership and disk"),!F.G->InstallManufacturedModule(Job)&&Json(F.D())==Json(Ready)&&Read(F.Store->Path())==ReadyDisk&&!WFShipProfile::OwnedCold(F.E()));F.WriteOk=true;
    Check(TEXT("wrong job identity does not install"),!F.G->InstallManufacturedModule(Job+1));
    if(!Check(TEXT("retry installs once without charging twice and creates permanent cold ownership"),F.G->InstallManufacturedModule(Job)&&WFShipProfile::OwnedCold(F.E())&&WFShipProfile::Current(F.E())==TEXT("cold_chain")&&!B(WFManufacturing::Status(F.D()),"active")&&I(F.D(),"credits")==Credits-150&&!F.G->InstallManufacturedModule(Job)))return Finish();
    const double Investment=N(M(WFBusiness::Summary(F.D()),"ongoing"),"investment");
    Check(TEXT("manufacturing basis moves to one upgrade investment and out of factory inventory"),Investment==N(M(WFBusiness::Summary(Before),"ongoing"),"investment")+Cost+150&&N(WFBusiness::Summary(F.D()),"manufacturingCost")==0);
    auto ToFreight=F.G->Session.UpgradeQuote(TEXT("profile_freight"));const int ColdCapacity=WFEconomy::Capacity(F.E());
    Check(TEXT("manufactured ownership supports existing free reversible profile change"),B(ToFreight,"ok")&&I(ToFreight,"price")==0&&F.G->Upgrade(ToFreight)&&WFEconomy::Capacity(F.E())==ColdCapacity+4&&F.Drain()&&F.G->Upgrade(F.G->Session.UpgradeQuote(TEXT("profile_cold_chain")))&&F.Drain()&&WFEconomy::Capacity(F.E())==ColdCapacity&&I(F.D(),"credits")==Credits-150&&N(M(WFBusiness::Summary(F.D()),"ongoing"),"investment")==Investment);
    Check(TEXT("installed module reload replays through schema18 and existing machinery"),F.Reload()&&F.G->Session.IsValid()&&WFShipProfile::OwnedCold(F.E())&&F.Drain());Export(TEXT("installed.json"),F.D());
    {FRun R(Root/TEXT("save_ore_busy"));Check(TEXT("existing ore processing queue blocks module manufacturing in the opposite direction"),R.Seed(Before)&&R.G->ChooseDestination(TEXT("mine_surface"))&&R.Fly(TEXT("mine_surface"))&&R.G->Trade(R.G->Session.Quote(TEXT("ore"),4,true))&&R.Drain()&&R.G->ChooseDestination(TEXT("haven"))&&R.Fly(TEXT("haven"))&&R.G->StartProcessing(R.G->Session.ProcessingQuote())&&R.Drain()&&!B(R.G->Session.ManufacturingQuote(),"ok")&&R.Reload());}
    {FRun R(Root/TEXT("save_direct"));Check(TEXT("existing direct cold assembly remains available with original 300CR price"),R.Seed(Before)&&I(R.G->Session.UpgradeQuote(TEXT("profile_cold_chain")),"price")==300&&R.G->Upgrade(R.G->Session.UpgradeQuote(TEXT("profile_cold_chain")))&&R.Drain()&&!B(R.G->Session.ManufacturingQuote(),"ok")&&R.Reload());}
    {FRun R(Root/TEXT("save_writer"));R.Seed(Ready);auto Other=FWayfarerSaveStore::Fixture(R.Root);auto D=Other->Load();Journal(D,TEXT("synthetic second writer"));const bool Written=Other->Persist(D);const auto Bytes=Read(Other->Path());Check(TEXT("concurrent save update is not overwritten by installation"),Written&&!R.G->InstallManufacturedModule(Job)&&Read(Other->Path())==Bytes&&Json(R.D())==Json(Ready));}
    {FRun R(Root/TEXT("save_future"));R.Seed(Ready);auto D=Clone(Ready);Set(M(M(D,"economy"),"manufacturing"),"rules",2);const auto Bytes=FWayfarerSaveStore::Encode(D);FFileHelper::SaveStringToFile(Bytes,*R.Store->Path(),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);auto Guard=FWayfarerSaveStore::Fixture(R.Root);Guard->Load();Check(TEXT("future manufacturing rules protect the original save instead of fallback"),Guard->ReadOnly&&!Guard->Persist(Ready)&&Read(Guard->Path())==Bytes);}
    for(const char* Field:{"fee","input_cost","ready_cycle","id"}){auto Bad=Clone(Started);auto R=A(M(Bad,"economy"),"ledger").Last()->AsObject();Set(R,Field,I(R,Field)+1);Check(TEXT("canonical manufacturing replay rejects tampered ")+Key(Field),!FWayfarerSession::Valid(Bad));}
    {auto Bad=Clone(Started);Set(M(M(M(Bad,"economy"),"manufacturing"),"job"),"ready_cycle",0);Check(TEXT("edited ready state cannot bypass canonical ledger"),!FWayfarerSession::Valid(Bad));Set(Bad,"state_schema",17);Check(TEXT("manufacturing state cannot be disguised as schema17"),!FWayfarerSaveStore::Decode(FWayfarerSaveStore::Encode(Bad)));}
    {auto Bad=Clone(F.D());auto Rows=A(M(Bad,"economy"),"ledger");for(auto X:Rows)if(S(X->AsObject(),"kind")==TEXT("module_fit")){Set(X->AsObject(),"cost",1);break;}Check(TEXT("module installation cost cannot be rewritten"),!FWayfarerSession::Valid(Bad));}
    return Finish();
