    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF444_OUT"));
    const auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF444_SEED"))));
    if(!Check(TEXT("reuse valid paid module fixture, five completed deliveries, empty hold"),Seed&&F.Seed(Seed)&&FWayfarerSession::Valid(F.D())&&WFShipProfile::OwnedCold(F.E())&&WFEconomy::Units(F.E())==0&&WFContractProgression::Completed(F.E())==5))return Finish();
    const auto HoldQ=F.G->Session.UpgradeQuote(TEXT("hold"));
    if(!Check(TEXT("actual hold Mk1 purchase leaves insulation0 and cold capacity24"),F.G->Upgrade(HoldQ)&&F.Reload()&&WFEconomy::Level(F.E(),TEXT("hold"))==1&&WFEconomy::Level(F.E(),TEXT("insulation"))==0&&WFEconomy::Capacity(F.E())==24))return Finish();
    const auto Base=Clone(F.D());
    FFileHelper::SaveStringToFile(Json(Base),*(Out/TEXT("comparison-base.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    const auto Rejected=F.G->Session.OrderOffer(TEXT("industrial_bulk"));
    Check(TEXT("cold Mk1 cannot book 28U industrial order; original capacity reason reports4U"),I(Rejected,"shortfall")==4&&!B(Rejected,"acceptable")&&F.G->SelectOrder(TEXT("industrial_bulk"))&&!F.G->Act(TEXT("accept")));
    FFileHelper::SaveStringToFile(Json(Rejected),*(Out/TEXT("cold-industrial-refusal.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    List Outcomes;
    auto Journey=[&](const TCHAR* Id,const TCHAR* Profile,const TCHAR* Order){
        FRun R(Root/(FString(TEXT("save_"))+Id));
        if(!Check(FString(Id)+TEXT(": clone same paid module / no player save"),R.Seed(Base)))return;
        const int Before=I(R.D(),"credits"),LedgerBefore=A(R.E(),"ledger").Num();
        if(WFShipProfile::Current(R.E())!=Profile){
            const auto Q=R.G->Session.UpgradeQuote(TEXT("profile_freight"));
            if(!Check(FString(Id)+TEXT(": owned profile switch is free"),B(Q,"ok")&&I(Q,"price")==0&&R.G->Upgrade(Q)))return;
        }
        const auto Offer=R.G->Session.OrderOffer(Order);
        if(!Check(FString(Id)+TEXT(": actual order acceptance and full cargo load"),B(Offer,"acceptable")&&R.G->SelectOrder(Order)&&R.G->Act(TEXT("accept"))&&R.G->Act(TEXT("load"))&&R.Drain()))return;
        const int Units=I(R.D(),"loaded")*4,Capacity=WFEconomy::Capacity(R.E());
        const auto Departure=Clone(R.D());
        FFileHelper::SaveStringToFile(Json(Departure),*(Out/(FString(Id)+TEXT("-departure.json"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        if(!Check(FString(Id)+TEXT(": finish real candidate navigation without repairing cold fault"),R.Fly(R.G->Session.DeliveryPort())))return;
        const auto Arrival=Clone(R.D());
        if(!Check(FString(Id)+TEXT(": delivery unload and durable ledger"),R.G->Act(TEXT("deliver"))&&R.Drain()&&R.Reload()&&FWayfarerSession::Valid(R.D())))return;
        const auto Summary=WFBusiness::Summary(R.D()),Bill=M(Summary,"latest"),Window=M(Summary,"completed");
        int Fits=0;double Investment=0;for(auto Item:A(R.E(),"ledger")){auto Row=Item->AsObject();if(S(Row,"kind")==TEXT("ship_fit")&&B(Row,"purchase")){Fits++;Investment+=N(Row,"cost")-N(Row,"delta");}}
        Check(FString(Id)+TEXT(": paid once and original module investment stays single"),Fits==1&&Investment==622&&I(Bill,"net")==I(R.D(),"credits")-Before&&I(Window,"freightNet")==I(Bill,"net"));
        Check(FString(Id)+TEXT(": configured capacity and cargo"),Capacity==(FString(Profile)==TEXT("freight")?28:24)&&Units==(FString(Order)==TEXT("industrial_bulk")?28:12));
        auto Row=Make({{"id",FString(Id)},{"profile",FString(Profile)},{"order",FString(Order)},{"capacity",Capacity},{"cargoUnits",Units},{"creditsBefore",Before},{"creditsAfter",Get(R.D(),"credits")},
            {"net",Get(Bill,"net")},{"bill",Bill},{"businessWindow",Window},{"arrivalThermal",Clone(M(Arrival,"voyage"))},
            {"departureThermal",Clone(M(Departure,"voyage"))},{"modulePurchaseCount",Fits},{"moduleInvestment",Investment},{"ledgerBefore",LedgerBefore},{"ledgerAfter",A(R.E(),"ledger").Num()}});
        Outcomes.Add(V(Row).Data);
        FFileHelper::SaveStringToFile(Json(R.D()),*(Out/(FString(Id)+TEXT("-settled.json"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        FFileHelper::SaveStringToFile(Json(Row),*(Out/(FString(Id)+TEXT("-result.json"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    };
    Journey(TEXT("freight-industrial"),TEXT("freight"),TEXT("industrial_bulk"));
    Journey(TEXT("freight-cold"),TEXT("freight"),TEXT("cold_bulk"));
    Journey(TEXT("cold-cold"),TEXT("cold_chain"),TEXT("cold_bulk"));
    if(Outcomes.Num()==3){
        const auto Industrial=Outcomes[0]->AsObject(),Freight=Outcomes[1]->AsObject(),Cold=Outcomes[2]->AsObject();
        Check(TEXT("regular industrial cargo settles at quality100"),I(M(Industrial,"bill"),"quality")==100);
        Check(TEXT("same pump draw and equal unhandled voyage time"),S(M(Freight,"arrivalThermal"),"event")==TEXT("pump")&&S(M(Cold,"arrivalThermal"),"event")==TEXT("pump")&&FMath::Abs(N(M(Freight,"arrivalThermal"),"elapsed")-N(M(Cold,"arrivalThermal"),"elapsed"))<.001);
        Check(TEXT("cold specialization produces higher settled quality and lower loss on same journey"),I(M(Cold,"bill"),"quality")>I(M(Freight,"bill"),"quality")&&I(M(Cold,"bill"),"loss")<I(M(Freight,"bill"),"loss"));
    }else Check(TEXT("three complete business routes captured"),false);
    FFileHelper::SaveStringToFile(Json(Make({{"passed",Passed},{"outcomes",Outcomes},{"scope","Actual C++ candidate rules, deterministic pump draw, no player repairs, same starting paid module and holdMk1. NullRHI navigation with finite-position collision callback, not GPU/playability, not average profit or per-minute balance."}})),*(Out/TEXT("business-comparison.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    return Finish();
