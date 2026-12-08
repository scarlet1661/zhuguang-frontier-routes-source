    // Inserted at the actual emergency return's haven berth, before continuing
    // the same signed agri->mine consignment. Separate branches never touch F.
    const auto Docked401=Clone(F.D());
    const auto Output401=FPlatformMisc::GetEnvironmentVariable(TEXT("WF401_OUT"));
    FFileHelper::SaveStringToFile(Json(Docked401),*(Output401/TEXT("yard-seed.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    auto Quote401=[](FRun& R,bool Port=true,bool Right=true){return WFYard::Preview(R.D(),Right,Port);};
    auto Cost401=[](FRun& R,const WFYard::FPreview& Q){return I(WFYard::Quote(R.D(),Q),"total");};
    const auto Q401=Quote401(F);const int Cost=Cost401(F,Q401),Money=I(F.D(),"credits"),Stock=WFEconomy::Stock(F.E(),TEXT("haven"),TEXT("parts"));
    const auto HullBefore401=Clone(M(F.D(),"ship_drive"));
    Check(TEXT("yard pricing is one side, 80 labour plus actual local parts price"),Cost==80+WFEconomy::TradeTotal(F.E(),TEXT("haven"),TEXT("parts"),1,true)&&B(WFYard::Quote(F.D(),Q401),"ok"));
    const auto Saved401=Read(F.Store->Path());const int Count401=F.Writes;
    F.WriteOk=false;const auto Rejected401=F.G->Session.RepairAtYard(Q401);F.WriteOk=true;
    Check(TEXT("yard rejected write preserves money materials hull ledger and exact disk"),!Rejected401.Ok&&Json(F.D())==Json(Docked401)&&Read(F.Store->Path())==Saved401&&F.Writes==Count401+1&&WFYard::Current(F.D(),Q401));
    {
        FRun Own(Root/TEXT("save_yard_own"));
        Check(TEXT("cabinet branch buys a real kit"),Own.Seed(Docked401)&&Own.G->Session.BuyRepairKit(Own.G->Session.RepairKitQuote()).Ok);
        const auto OwnQ=Quote401(Own,false);const int Funds=I(Own.D(),"credits"),Parts=WFEconomy::Stock(Own.E(),TEXT("haven"),TEXT("parts"));
        Check(TEXT("own repair charges only labour and consumes exactly one cabinet kit"),Cost401(Own,OwnQ)==80&&Own.G->Session.RepairAtYard(OwnQ).Ok&&I(Own.D(),"credits")==Funds-80&&I(Own.E(),"repair_kits")==0&&WFEconomy::Stock(Own.E(),TEXT("haven"),TEXT("parts"))==Parts&&Own.Reload());
        FRun Hand(Root/TEXT("save_yard_hand"));
        Check(TEXT("issued repair consumes held part without charging it twice"),Hand.Seed(Docked401)&&Hand.G->Session.BuyRepairKit(Hand.G->Session.RepairKitQuote()).Ok&&Hand.G->Session.MoveRepairKit(true).Ok&&Hand.G->Session.RepairAtYard(Quote401(Hand,false)).Ok&&!B(Hand.E(),"kit_issued")&&Hand.Reload());
        FRun Poor(Root/TEXT("save_yard_poor"));auto Low=Clone(Docked401);Set(Low,"credits",0);Set(M(Low,"economy"),"opening",0);Set(M(Low,"economy"),"legacy_paid",Array());Set(Low,"paid",Array());
        Check(TEXT("insufficient cash and missing own part have no write or debit"),Poor.Seed(Low)&&!Poor.G->Session.RepairAtYard(Quote401(Poor)).Ok&&!Poor.G->Session.RepairAtYard(Quote401(Poor,false)).Ok&&Json(Poor.D())==Json(Low));
        FRun Stale(Root/TEXT("save_yard_stale"));Stale.Seed(Docked401);const auto Old=Quote401(Stale);
        Check(TEXT("stock change expires confirmation instead of silently repricing"),Stale.G->Session.BuyRepairKit(Stale.G->Session.RepairKitQuote()).Ok&&!Stale.G->Session.RepairAtYard(Old).Ok);
        auto Both=Clone(Docked401);Set(M(M(Both,"ship_drive"),"port_drive"),"capacity",.8);Set(M(M(Both,"ship_drive"),"port_drive"),"breached",true);
        FRun Single(Root/TEXT("save_yard_single"));const auto Left=Json(M(M(Both,"ship_drive"),"port_drive"));
        Check(TEXT("one quote repairs one side and leaves second wound untouched"),Single.Seed(Both)&&Single.G->Session.RepairAtYard(Quote401(Single)).Ok&&Json(M(M(Single.D(),"ship_drive"),"port_drive"))==Left);
    }
    if(!Check(TEXT("retry yard commit restores full output clears breach and charges once"),F.G->Session.RepairAtYard(Q401).Ok&&I(F.D(),"credits")==Money-Cost&&WFEconomy::Stock(F.E(),TEXT("haven"),TEXT("parts"))==Stock-1&&WFDriveDamage::Capacity(F.D(),true)==1.&&!B(M(M(F.D(),"ship_drive"),"starboard_drive"),"breached")&&Json(M(M(F.D(),"ship_drive"),"port_drive"))==Json(M(HullBefore401,"port_drive"))))return Finish();
    const auto Repaired=Clone(F.D());
    Check(TEXT("duplicate quote cannot debit again and repaired state survives reload"),!F.G->Session.RepairAtYard(Q401).Ok&&Json(F.D())==Json(Repaired)&&F.Reload());
    Check(TEXT("new save envelope preserves older campaign backup"),I(Parse(Read(F.Store->Path())),"version")==21);
    TArray<FString> Originals;IFileManager::Get().FindFiles(Originals,*(F.Store->Path()+TEXT(".upgrade-v*-*")),true,false);
    bool Found=false;for(const auto& Name:Originals)Found|=Read(FPaths::GetPath(F.Store->Path())/Name)==Saved401;
    Check(TEXT("yard promotion retains the exact pre-repair file"),Found);
    for(const char* Key:{"labour","material","delta","side","source","quote_id"}){
        auto YardBad401=Clone(Repaired);const auto Entry=A(M(YardBad401,"economy"),"ledger").Last()->AsObject();
        if(In(FString(Key),{"labour","material","delta"}))Set(Entry,Key,I(Entry,Key)+1);else Set(Entry,Key,"invalid");
        Check(TEXT("yard ledger rejects altered field ")+FString(Key),!FWayfarerSession::Valid(YardBad401));
    }
    {
        auto YardBad401=Clone(Repaired);Add(M(YardBad401,"economy"),"ledger",Clone(A(M(YardBad401,"economy"),"ledger").Last()->AsObject()));
        Check(TEXT("duplicate yard identity cannot replay"),!FWayfarerSession::Valid(YardBad401));
        Set(M(YardBad401,"ship_drive"),"yard_rules",2);Check(TEXT("future yard revision is protected"),WFCatalog::UnsupportedState(YardBad401));
    }
    Set(Stats,"yardCost",Cost);Set(Stats,"yardBalance",I(F.D(),"credits"));
    FFileHelper::SaveStringToFile(Json(Repaired),*(Output401/TEXT("repaired-seed.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
