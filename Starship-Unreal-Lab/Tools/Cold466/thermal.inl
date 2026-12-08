    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF466_OUT"));
    auto Export=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    const auto Snow=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF466_SNOW"))));
    const auto Specialist=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF466_COLD"))));
    if(!Check(TEXT("accepted independent C03 and paid K01 cold fixtures remain valid"),Snow&&Specialist&&FWayfarerSession::Valid(Snow)&&FWayfarerSession::Valid(Specialist)))return Finish();
    FRun K(Root/TEXT("save_specialist"));
    if(!Check(TEXT("configure K01 through real paid hold and insulation upgrades"),K.Seed(Specialist)))return Finish();
    for(const TCHAR* Key0:{TEXT("hold"),TEXT("insulation")})while(WFEconomy::Level(K.E(),Key0)<2){
        if(!Check(FString(TEXT("paid upgrade "))+Key0,K.G->Upgrade(K.G->Session.UpgradeQuote(Key0))))return Finish();
    }
    Check(TEXT("prepared specialist remains ledger-valid and persists"),K.Reload()&&WFEconomy::Capacity(K.E())==28&&WFShipProfile::Current(K.E())==TEXT("cold_chain"));
    Export(TEXT("specialist-configured.json"),K.D());
    if(!Check(TEXT("C03 fixture has empty32U hold and default cold equipment"),F.Seed(Snow)&&WFFleet::Model(F.E())==TEXT("snowowl_c03")&&WFEconomy::Capacity(F.E())==32))return Finish();
    const auto C03=Clone(F.D());
    F.G->Session.VesselCandidate=true; // Same opt-in as MAIN464 normal runtime.
    if(!Check(TEXT("use actual fleet transaction to select original K01"),F.G->Session.SwitchVessel(F.G->Session.VesselQuote(TEXT("legacy-kestrel-0001"))).Ok))return Finish();
    const auto Base=Clone(F.D());
    List Results;TArray<Map> Endpoints;const auto* Contract=WFCatalog::FindContract(TEXT("cold_bulk"));
    if(!Check(TEXT("comparison uses current12U cold contract with1900 gross and70 service"),Contract&&Contract->Units()==12&&Contract->Gross==1900&&Contract->Service==70))return Finish();
    auto Probe=[&](const TCHAR* Id,const Map& Source,const TCHAR* Response){
        auto D=Clone(Source),V0=WFCold::Initial();
        Set(D,"stage","rendezvous");Set(D,"order_key","cold_bulk");Set(D,"loaded",3);Set(D,"voyage",V0);
        Set(D,"contract_terms",WFCatalog::Snapshot(*Contract,TEXT("THERMAL466"),TEXT("haven"),TEXT("relay")));
        Set(M(D,"flight"),"dock","");Set(V0,"plan","pump");Set(V0,"event","pump");Set(V0,"elapsed",18.);Set(V0,"prepared",true);
        // Equal exposure experiment, not a complete route or a replacement save.
        // Financial/ship configuration comes from valid independent campaigns;
        // only the thermal starting condition and elapsed exposure are synthetic.
        if(!Check(FString(Id)+TEXT(" / ")+Response+TEXT(": cold input accepted"),WFCold::Valid(D)&&WFCold::Active(D)))return;
        List Timeline;double FirstLoss=-1.;
        for(int Step=0;Step<=3600;Step++){
            if((Step==0&&FString(Response)==TEXT("backup_now"))||(Step==600&&FString(Response)==TEXT("backup_after30"))){
                if(!Check(FString(Id)+TEXT(" / ")+Response+TEXT(": existing backup action available"),WFCold::Allowed(D,TEXT("backup"))))return;
                WFCold::Act(D,TEXT("backup"));
            }
            if(Step%200==0)Timeline.Add(V(Make({{"seconds",Step*.05},{"temperature",Get(V0,"temperature")},{"quality",Get(V0,"quality")},{"backupLeft",Get(V0,"backup_left")},{"bill",WFEconomy::Invoice(D)}})).Data);
            if(Step==3600)break;
            WFCold::Advance(D,.05);if(FirstLoss<0&&N(V0,"quality")<100.)FirstLoss=(Step+1)*.05;
        }
        auto Bill=WFEconomy::Invoice(D);
        const int Quality=FMath::FloorToInt(N(V0,"quality"));
        // Independent contract arithmetic, not calling the tested invoice again.
        const int ExpectedLoss=FMath::FloorToInt(1900.*((100-Quality)/100.)*.75);
        Check(FString(Id)+TEXT(" / ")+Response+TEXT(": loss and net agree with immutable terms"),I(Bill,"loss")==ExpectedLoss&&I(Bill,"net")==1830-ExpectedLoss&&WFCold::Valid(D));
        auto Row=Make({{"ship",FString(Id)},{"response",FString(Response)},{"capacityU",WFEconomy::Capacity(M(D,"economy"))},
            {"warmRate",WFShipProfile::WarmRate(M(D,"economy"),WFEconomy::Level(M(D,"economy"),TEXT("insulation")))},
            {"firstQualityLossSeconds",FirstLoss},{"timeline",Timeline},{"finalBill",Bill}});
        Results.Add(V(Row).Data);Endpoints.Add(Row);
    };
    for(const TCHAR* Response:{TEXT("none"),TEXT("backup_now"),TEXT("backup_after30")}){
        Probe(TEXT("C03-current"),C03,Response);Probe(TEXT("K01-current"),Base,Response);Probe(TEXT("K01-cold-max"),K.D(),Response);
    }
    if(Endpoints.Num()==9){
        Check(TEXT("current C03 has identical thermal outcome to original K01 at equal response"),Equal(Get(Endpoints[0],"timeline"),Get(Endpoints[1],"timeline"))&&Equal(Get(Endpoints[3],"timeline"),Get(Endpoints[4],"timeline"))&&Equal(Get(Endpoints[6],"timeline"),Get(Endpoints[7],"timeline")));
        Check(TEXT("max cold K01 preserves more quality than current C03 without intervention"),I(M(Endpoints[2],"finalBill"),"quality")>I(M(Endpoints[0],"finalBill"),"quality"));
    }else Check(TEXT("all three configurations and response choices recorded"),false);
    Export(TEXT("comparison.json"),Make({{"passed",Passed},{"outcomes",Results},{"scope","Unmodified native thermal and invoice functions. Same12U contract,4C start,pump fault,tick0.05s,180s exposure. Configurations are valid independent fixtures; fault exposure is synthetic. Invoice projections, not paid settlements, real route duration or GPU play."}}));
    return Finish();
