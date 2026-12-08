    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF450_OUT"));
    auto Export=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    const auto Phase=FPlatformMisc::GetEnvironmentVariable(TEXT("WF450_PHASE"));
    if(Phase==TEXT("core")){
        Export(TEXT("core.json"),Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},
            {"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},{"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}}));
        return Finish();
    }
    auto Status=[&](){return WFShipbuilding::Status(F.D());};
    auto Quote=[&](const TCHAR* A,int Q=0,int J=1){return F.G->Session.ShipbuildingQuote(A,Q,J);};
    auto Do=[&](const TCHAR* A,int Q=0,int J=1){return F.G->ConfirmShipbuilding(Quote(A,Q,J));};
    if(Phase==TEXT("reopen")){
        const auto Owned=Parse(Read(Out/TEXT("owned.json"))),OldQuote=Parse(Read(Out/TEXT("collect-quote.json")));
        const auto Before=Json(F.D());
        Check(TEXT("second process restores exactly one owned C03 and same wallet ledger"),F.G->Session.IsValid()&&Json(F.D())==Json(Owned)&&A(WFShipbuilding::Book(F.E()),"ships").Num()==1);
        Check(TEXT("second process refuses paid collection replay and keeps K01 active"),!F.G->ConfirmShipbuilding(OldQuote)&&Json(F.D())==Before&&S(WFVessel::Current(F.D()),"model")==TEXT("kestrel_k01"));
        Check(TEXT("schema19 campaign still supports actual trade unload and reload"),F.G->Trade(F.G->Session.Quote(TEXT("water"),1,true))&&F.Drain()&&F.Reload()&&F.G->Trade(F.G->Session.Quote(TEXT("water"),1,false))&&F.Drain()&&F.Reload()&&A(WFShipbuilding::Book(F.E()),"ships").Num()==1);
        Export(TEXT("reopened.json"),F.D());return Finish();
    }
    const auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF450_SEED"))));
    if(!Check(TEXT("accepted independent MAIN437 campaign seeds without new book or migration"),Seed&&FWayfarerSession::Valid(Seed)&&F.Seed(Seed)&&!Has(F.E(),"shipbuilding")&&I(F.Held("parts"),"units")==4))return Finish();
    const auto Before=Clone(F.D());const auto BeforeDisk=Read(F.Store->Path());const int BeforeMoney=I(F.D(),"credits"),BeforeCost=I(F.Held("parts"),"cost");
    const int OldEnvelope=I(Parse(BeforeDisk),"version"),Writes=F.Writes;
    auto Supply=Quote(TEXT("supply"),4,0);
    const auto Viewed=Status();
    Check(TEXT("quotes and status are pure and show only self-owned materials"),B(Supply,"ok")&&I(M(Supply,"event"),"cost")==BeforeCost&&!B(Viewed,"active")&&F.Writes==Writes&&Json(Before)==Json(F.D())&&Read(F.Store->Path())==BeforeDisk);
    F.G->Session.ShipbuildingCandidate=false;
    Check(TEXT("feature remains closed by default until actual vessel integration"),!B(Quote(TEXT("supply"),4,0),"ok")&&!F.G->ConfirmShipbuilding(Supply)&&Json(F.D())==Json(Before));
    F.G->Session.ShipbuildingCandidate=true;F.G->Session.ReadOnly=true;
    Check(TEXT("read-only session rejects all construction actions"),!F.G->ConfirmShipbuilding(Supply)&&!B(Quote(TEXT("supply"),4,0),"ok"));F.G->Session.ReadOnly=false;
    F.G->Pause();const int PauseWrites=F.Writes;Check(TEXT("paused gameplay cannot supply"),!F.G->ConfirmShipbuilding(Supply)&&F.Writes==PauseWrites);F.G->Resume();F.Remote();
    auto Fake=Clone(Supply);Set(M(Fake,"event"),"cost",0);
    Check(TEXT("forged cost and oversized supply fail without mutation"),!F.G->ConfirmShipbuilding(Fake)&&!B(Quote(TEXT("supply"),5,0),"ok")&&Json(F.D())==Json(Before));
    F.WriteOk=false;
    Check(TEXT("refused supply preserves money cargo job schema disk and queue"),!F.G->ConfirmShipbuilding(Supply)&&Json(F.D())==Json(Before)&&Read(F.Store->Path())==BeforeDisk&&!F.Cargo.Busy());F.WriteOk=true;
    if(!Check(TEXT("retry supplies first batch once and starts existing material unload"),F.G->ConfirmShipbuilding(Supply)&&F.Cargo.Busy()&&I(F.Held("parts"),"units")==0&&I(Status(),"supplied")==4&&I(F.D(),"credits")==BeforeMoney&&I(F.D(),"state_schema")==19))return Finish();
    Export(TEXT("first-batch.json"),F.D());
    TArray<FString> Archives;IFileManager::Get().FindFiles(Archives,*(F.Store->Path()+FString::Printf(TEXT(".upgrade-v%d-*"),OldEnvelope)),true,false);bool Exact=false;
    for(auto N:Archives)Exact|=Read(FPaths::GetPath(F.Store->Path())/N)==BeforeDisk;
    Check(TEXT("first commit uses envelope28 and archives exact legacy bytes"),Exact&&I(Parse(Read(F.Store->Path())),"version")==28);
    Check(TEXT("busy unloading rejects departure repeat submit and material withdrawal"),!F.G->Travel()&&!F.G->ConfirmShipbuilding(Supply)&&!Do(TEXT("return"),1));
    Check(TEXT("restart keeps four deposited units and resumes normal material queue"),F.Reload()&&F.Drain()&&I(Status(),"supplied")==4&&N(WFBusiness::Summary(F.D()),"shipbuildingCost")==BeforeCost);
    const auto Deposited=Clone(F.D());const auto DepositDisk=Read(F.Store->Path());
    auto Return=Quote(TEXT("return"),1);const int ReturnedCost=BeforeCost/4;
    F.WriteOk=false;Check(TEXT("failed withdrawal retains factory materials and ship cargo"),!F.G->ConfirmShipbuilding(Return)&&Json(F.D())==Json(Deposited)&&Read(F.Store->Path())==DepositDisk);F.WriteOk=true;
    Check(TEXT("partial withdrawal conserves exact proportional basis and zero cash"),F.G->ConfirmShipbuilding(Return)&&F.Cargo.Busy()&&I(Status(),"supplied")==3&&I(F.Held("parts"),"units")==1&&I(F.Held("parts"),"cost")==ReturnedCost&&I(Status(),"cost")+I(F.Held("parts"),"cost")==BeforeCost&&I(F.D(),"credits")==BeforeMoney&&F.Drain());
    Check(TEXT("returned part can be redeposited without cost duplication"),Do(TEXT("supply"),1)&&F.Drain()&&I(Status(),"supplied")==4&&I(Status(),"cost")==BeforeCost);
    {FRun R(Root/TEXT("save_cancel"));const bool Ok=R.Seed(Deposited)&&R.G->ConfirmShipbuilding(R.G->Session.ShipbuildingQuote(TEXT("return"),4,1))&&R.Drain();
        Check(TEXT("return-all closes unstarted order and next order has new identity"),Ok&&!B(WFShipbuilding::Status(R.D()),"active")&&I(R.Held("parts"),"units")==4&&I(R.Held("parts"),"cost")==BeforeCost&&R.G->ConfirmShipbuilding(R.G->Session.ShipbuildingQuote(TEXT("supply"),4,0))&&I(WFShipbuilding::Status(R.D()),"id")==2&&!R.G->ConfirmShipbuilding(Supply)&&R.Reload());}
    List Batches;Batches.Add(V(Make({{"units",4},{"totalSupplied",4},{"materialCost",BeforeCost},{"credits",BeforeMoney}})).Data);
    for(int Qty:{20,16}){
        auto Buy=F.G->Session.Quote(TEXT("parts"),Qty,true);
        if(!Check(FString::Printf(TEXT("procure and deliver next real %dU batch"),Qty),B(Buy,"ok")&&F.G->Trade(Buy)&&F.Drain()&&Do(TEXT("supply"),Qty)&&F.Drain()&&F.Reload()))return Finish();
        Batches.Add(V(Make({{"units",Qty},{"totalSupplied",I(Status(),"supplied")},{"materialCost",I(Status(),"cost")},{"credits",I(F.D(),"credits")}})).Data);
    }
    Export(TEXT("batches.json"),Make({{"steps",Batches},{"recipe","isolated calibration, not published balancing"}}));
    const auto Supplied=Clone(F.D());Export(TEXT("supplied.json"),Supplied);
    auto Start=Quote(TEXT("start"));const int Cost=I(Status(),"cost"),Cash=I(F.D(),"credits"),Cycle=I(M(F.E(),"market"),"cycle");
    if(!Check(TEXT("fully supplied 40U may start beyond the K01 hold capacity"),B(Start,"ok")&&WFEconomy::Units(F.E())==0&&I(Status(),"supplied")==40&&WFShipbuilding::Input>WFEconomy::Capacity(F.E())))return Finish();
    const auto SuppliedDisk=Read(F.Store->Path());F.WriteOk=false;
    Check(TEXT("failed start charges nothing and leaves all materials withdrawable"),!F.G->ConfirmShipbuilding(Start)&&Json(F.D())==Json(Supplied)&&Read(F.Store->Path())==SuppliedDisk&&B(Quote(TEXT("return"),1),"ok"));F.WriteOk=true;
    if(!Check(TEXT("start consumes one quoted fee and freezes materials into construction"),F.G->ConfirmShipbuilding(Start)&&I(F.D(),"credits")==Cash-WFShipbuilding::Fee&&I(Status(),"remaining")==4&&!Do(TEXT("start"))&&!B(Quote(TEXT("return"),1),"ok")&&!F.G->ConfirmShipbuilding(Start)))return Finish();
    Export(TEXT("started.json"),F.D());
    Check(TEXT("idle and repeated same-port saves do not advance construction"),F.Reload()&&F.G->Session.SaveFlight(FWayfarerSession::FlightData(F.G->Flight.State))&&I(Status(),"remaining")==4&&!Do(TEXT("collect")));
    List Voyages;
    for(auto Port:{TEXT("relay"),TEXT("haven"),TEXT("meadow"),TEXT("haven")}){
        if(!Check(FString(TEXT("actual ship navigation preserves order and arrives at "))+Port,F.G->ChooseDestination(Port)&&F.Fly(Port)&&F.Reload()))return Finish();
        const int Remaining=FMath::Max(0,Cycle+4-I(M(F.E(),"market"),"cycle"));
        Check(TEXT("construction advances only by actual different-port arrival"),I(Status(),"remaining")==Remaining&&(!Remaining||!Do(TEXT("collect"))));
        Voyages.Add(V(Make({{"port",FString(Port)},{"cycle",I(M(F.E(),"market"),"cycle")},{"remaining",I(Status(),"remaining")},{"credits",I(F.D(),"credits")}})).Data);
    }
    Export(TEXT("voyages.json"),Make({{"arrivals",Voyages}}));
    const auto Ready=Clone(F.D());Export(TEXT("ready.json"),Ready);const auto ReadyDisk=Read(F.Store->Path());const auto Collect=Quote(TEXT("collect"));
    Export(TEXT("collect-quote.json"),Collect);
    F.WriteOk=false;Check(TEXT("failed handover keeps ready ship and original wallet without ownership"),!F.G->ConfirmShipbuilding(Collect)&&Json(F.D())==Json(Ready)&&Read(F.Store->Path())==ReadyDisk&&A(WFShipbuilding::Book(F.E()),"ships").IsEmpty());F.WriteOk=true;
    if(!Check(TEXT("handover registers one parked ship without replacing K01 or charging twice"),F.G->ConfirmShipbuilding(Collect)&&A(WFShipbuilding::Book(F.E()),"ships").Num()==1&&!B(Status(),"active")&&I(F.D(),"credits")==I(Ready,"credits")&&S(WFVessel::Current(F.D()),"model")==TEXT("kestrel_k01")&&!F.G->ConfirmShipbuilding(Collect)))return Finish();
    const auto Summary=WFBusiness::Summary(F.D());
    Check(TEXT("material plus fee basis transfers from shipyard to unique ship asset once"),N(Summary,"shipbuildingCost")==0&&N(Summary,"ownedShipCost")==Cost+WFShipbuilding::Fee&&
        N(M(Summary,"ongoing"),"investment")==N(M(WFBusiness::Summary(Before),"ongoing"),"investment")+Cost+WFShipbuilding::Fee&&
        N(M(Summary,"ongoing"),"tradeProfit")==N(M(WFBusiness::Summary(Before),"ongoing"),"tradeProfit"));
    Check(TEXT("retained K01 equipment cargo and crew are not cloned into new ownership"),Equal(Get(Before,"ship_drive"),Get(F.D(),"ship_drive"))&&S(WFShipbuilding::Book(F.E()),"active_ship").IsEmpty()&&I(F.Held("parts"),"units")==0&&F.Reload());
    Export(TEXT("owned.json"),F.D());Export(TEXT("accounting.json"),Make({{"before",WFBusiness::Summary(Before)},{"deposited",WFBusiness::Summary(Deposited)},{"supplied",WFBusiness::Summary(Supplied)},{"ready",WFBusiness::Summary(Ready)},{"owned",Summary}}));
    {FRun R(Root/TEXT("save_conflict"));R.Seed(Ready);auto Other=FWayfarerSaveStore::Fixture(R.Root);auto D=Other->Load();Journal(D,TEXT("independent synthetic writer"));const bool Written=Other->Persist(D);const auto Bytes=Read(Other->Path());
        Check(TEXT("concurrent writer cannot be replaced by stale handover"),Written&&!R.G->ConfirmShipbuilding(R.G->Session.ShipbuildingQuote(TEXT("collect"),0,1))&&Read(Other->Path())==Bytes&&Json(R.D())==Json(Ready));}
    {FRun R(Root/TEXT("save_archive_failure"));R.Seed(Before);const auto Bytes=Read(R.Store->Path());FTCHARToUTF8 Utf(*Bytes);
        const auto Archive=R.Store->Path()+FString::Printf(TEXT(".upgrade-v%d-"),OldEnvelope)+LexToString(FBlake3::HashBuffer(Utf.Get(),Utf.Length()));IFileManager::Get().MakeDirectory(*Archive,true);
        Check(TEXT("actual archive write failure refuses first deposit"),!R.G->ConfirmShipbuilding(R.G->Session.ShipbuildingQuote(TEXT("supply"),4,0))&&Read(R.Store->Path())==Bytes&&Json(R.D())==Json(Before));}
    {bool OK=true;for(int Kind=0;Kind<3;Kind++){
        FRun R(Root/FString::Printf(TEXT("save_future_%d"),Kind));R.Seed(F.D());auto D=Clone(F.D());if(Kind==0)Set(D,"state_schema",20);else if(Kind==1)Set(M(M(D,"economy"),"shipbuilding"),"rules",2);else Set(A(M(M(D,"economy"),"shipbuilding"),"ships")[0]->AsObject(),"definition_version",2);
        const auto Bytes=FWayfarerSaveStore::Encode(D);FFileHelper::SaveStringToFile(Bytes,*R.Store->Path(),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);auto Guard=FWayfarerSaveStore::Fixture(R.Root);Guard->Load();OK&=Guard->ReadOnly&&!Guard->Persist(F.D())&&Read(Guard->Path())==Bytes;}
        Check(TEXT("future schema yard rules and ship definition protect files rather than rollback"),OK);}
    {bool OK=true;for(const char* Field:{"ship","cost","model","definition_version"}){
        auto D=Clone(F.D()),Last=A(M(D,"economy"),"ledger").Last()->AsObject();
        if(FCStringAnsi::Strcmp(Field,"ship")==0||FCStringAnsi::Strcmp(Field,"model")==0)Set(Last,Field,"forged");else Set(Last,Field,I(Last,Field)+1);
        OK&=!FWayfarerSession::Valid(D);}
        auto D=Clone(F.D());Add(M(M(D,"economy"),"shipbuilding"),"ships",A(WFShipbuilding::Book(F.E()),"ships")[0]);OK&=!FWayfarerSession::Valid(D);
        D=Clone(F.D());Set(D,"state_schema",18);OK&=!FWayfarerSaveStore::Decode(FWayfarerSaveStore::Encode(D));
        Check(TEXT("tampered cost identity model duplicate ship and old-schema disguise are rejected"),OK);}
    return Finish();
