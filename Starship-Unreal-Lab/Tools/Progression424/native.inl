    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF424_OUT"));
    const auto Dump=[&](const TCHAR* Name){FFileHelper::SaveStringToFile(Json(F.D()),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF424_PHASE"))==TEXT("reopen")){
        const auto Expected=Parse(Read(Out/TEXT("final-state.json")));
        Check(TEXT("second process recovers exact settled freight and retained progression"),F.G->Session.IsValid()&&Json(F.D())==Json(Expected)&&WFContractProgression::Completed(F.E())==4);
        Check(TEXT("delivered contract cannot pay twice after process restart"),!F.G->Act(TEXT("deliver"))&&Json(F.D())==Json(Expected));
        Check(TEXT("repeat order is available after returning to pickup port"),F.G->ChooseDestination(TEXT("haven"))&&F.Fly(TEXT("haven"))&&B(F.G->Session.OrderOffer(TEXT("industrial_bulk")),"acceptable"));
        return Finish();
    }
    FString CatalogError;
    Check(TEXT("append-only catalogue and all existing contract definitions remain valid"),WFCatalog::Validate(CatalogError));
    const auto Initial=Json(F.D());const int BeforeWrites=F.Writes;
    for(int J=0;J<10;++J)F.G->Session.OrderOffer(TEXT("industrial_bulk"));
    Check(TEXT("progression query is read-only and new pilot cannot select gated freight"),WFContractProgression::Completed(F.E())==0&&F.Writes==BeforeWrites&&Json(F.D())==Initial&&!F.G->SelectOrder(TEXT("industrial_bulk")));
    // Actual existing operations create the history; no fabricated contract rows.
    for(int Trip=0;Trip<3;++Trip){
        const FString Target=Trip==1?TEXT("haven"):TEXT("relay");
        if(F.G->Session.Stage()==TEXT("settled"))F.G->Act(TEXT("next"));
        if(!Check(FString::Printf(TEXT("delivery %d accepted loaded flown and committed"),Trip+1),
            F.G->ChooseDestination(Target)&&F.G->SelectOrder(TEXT("bulk"))&&F.G->Act(TEXT("accept"))&&F.G->Act(TEXT("load"))&&F.Drain()&&F.Fly(Target)&&F.G->Act(TEXT("deliver"))&&F.Drain()&&F.Reload()&&WFContractProgression::Completed(F.E())==Trip+1))return Finish();
        if(Trip==1){Dump(TEXT("two-deliveries-seed.json"));Check(TEXT("two paid deliveries do not unlock third-tier freight"),!WFContractProgression::AdmissionReason(F.E(),TEXT("industrial_bulk")).IsEmpty());}
    }
    if(!Check(TEXT("return to origin exposes unlocked offer with four-unit capacity shortfall"),F.G->ChooseDestination(TEXT("haven"))&&F.Fly(TEXT("haven"))&&
        B(F.G->Session.OrderOffer(TEXT("industrial_bulk")),"selectable")&&!B(F.G->Session.OrderOffer(TEXT("industrial_bulk")),"acceptable")&&I(F.G->Session.OrderOffer(TEXT("industrial_bulk")),"shortfall")==4))return Finish();
    Dump(TEXT("unlocked-seed.json"));
    const auto BeforeUpgrade=Json(F.D()),DiskUpgrade=Read(F.Store->Path());auto Upgrade=F.G->Session.UpgradeQuote(TEXT("hold"));
    F.WriteOk=false;Check(TEXT("failed expansion preserves balance capacity and durable progression"),!F.G->Upgrade(Upgrade)&&Json(F.D())==BeforeUpgrade&&Read(F.Store->Path())==DiskUpgrade);F.WriteOk=true;
    if(!Check(TEXT("existing level-one expansion unlocks actual 28-unit capacity"),F.G->Upgrade(Upgrade)&&WFEconomy::Capacity(F.E())==28&&F.Reload()))return Finish();
    Check(TEXT("duplicate expansion quote cannot buy the second tier"),!F.G->Upgrade(Upgrade)&&WFEconomy::Capacity(F.E())==28);
    if(!Check(TEXT("own cargo still competes with the new contract capacity"),F.G->Trade(F.G->Session.Quote(TEXT("water"),1,true))&&F.Drain()&&I(F.G->Session.OrderOffer(TEXT("industrial_bulk")),"shortfall")==1&&!B(F.G->Session.OrderOffer(TEXT("industrial_bulk")),"acceptable")&&F.G->Trade(F.G->Session.Quote(TEXT("water"),1,false))&&F.Drain()))return Finish();
    const auto BeforeSelect=Json(F.D());F.WriteOk=false;
    Check(TEXT("failed selection does not install an order or reserve cargo"),!F.G->SelectOrder(TEXT("industrial_bulk"))&&Json(F.D())==BeforeSelect);F.WriteOk=true;
    if(!Check(TEXT("selected progression freight uses existing signed terms and risk premium"),F.G->SelectOrder(TEXT("industrial_bulk"))&&I(M(F.G->Session.OrderOffer(TEXT("industrial_bulk")),"invoice"),"net")==2667))return Finish();
    const auto BeforeAccept=Json(F.D()),DiskAccept=Read(F.Store->Path());F.WriteOk=false;
    Check(TEXT("failed acceptance changes neither order state nor disk"),!F.G->Act(TEXT("accept"))&&Json(F.D())==BeforeAccept&&Read(F.Store->Path())==DiskAccept);F.WriteOk=true;
    if(!Check(TEXT("accept retries once and cannot duplicate reservation"),F.G->Act(TEXT("accept"))&&!F.G->Act(TEXT("accept"))&&WFEconomy::Reserved(F.D())==28&&F.Reload()))return Finish();
    if(!Check(TEXT("seven batches use existing lower bays plus one upper shelf"),F.G->Act(TEXT("load"))&&!F.G->Travel()&&F.Drain()))return Finish();
    int Units=0;const auto Bays=FWayfarerCargo::Plan(F.D());for(const auto& Bay:Bays)Units+=Bay.Units;
    Check(TEXT("physical manifest is 8+8+4+8 with no overflow or missing cargo"),Units==28&&Bays[0].Units==8&&Bays[1].Units==8&&Bays[2].Units==4&&Bays[3].Units==8&&Bays[4].Units==0&&F.Reload());
    Dump(TEXT("loaded-seed.json"));
    if(!Check(TEXT("expanded contract completes actual navigation after in-flight reopen"),F.Fly(TEXT("relay"))))return Finish();
    const auto BeforeDelivery=Json(F.D()),DiskDelivery=Read(F.Store->Path());const int Credits=I(F.D(),"credits");F.WriteOk=false;
    Check(TEXT("failed delivery retains all 28 units and pays nothing"),!F.G->Act(TEXT("deliver"))&&Json(F.D())==BeforeDelivery&&Read(F.Store->Path())==DiskDelivery&&!F.Cargo.Busy());F.WriteOk=true;
    if(!Check(TEXT("retry delivers once pays locked 2667 and unloads exactly 28 units"),F.G->Act(TEXT("deliver"))&&!F.G->Act(TEXT("deliver"))&&I(F.D(),"credits")==Credits+2667&&F.Drain()&&F.Cargo.ReceivedThisBatch()==28&&WFContractProgression::Completed(F.E())==4&&F.Reload()))return Finish();
    Check(TEXT("final campaign passes existing durable ledger validation"),FWayfarerSession::Valid(F.D())&&FWayfarerSaveStore::Decode(Read(F.Store->Path())).IsValid());
    // Isolated query inputs verify accounting categories do not unlock gameplay.
    auto OnlyTrades=Make({{"ledger",Array({Make({{"kind","sell"},{"id","x"}}),Make({{"kind","processing_collect"},{"id","y"}})})}});
    Check(TEXT("trade manufacturing and repeated UI reads do not count as deliveries"),WFContractProgression::Completed(OnlyTrades)==0);
    auto Duplicate=Clone(F.E());Add(Duplicate,"ledger",Clone(A(Duplicate,"ledger").Last()->AsObject()));
    Check(TEXT("same committed invoice identity counts only once"),WFContractProgression::Completed(Duplicate)==4);
    Dump(TEXT("final-state.json"));
    // CORE424
    return Finish();
