    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF467_OUT"));
    auto Export=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    const auto Snow=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF467_SNOW"))));
    auto Reload=[&](FRun& R){if(!R.G->Session.Flush())return false;const FString Before=Json(R.D());R.G.Reset();R.Open();++R.Reopens;return !R.Store->ReadOnly&&Json(R.D())==Before;};
    auto Sync=[&](FRun& R){R.G->Flight.State=FWayfarerSession::FlightFrom(R.D());};
    auto InstallCount=[&](const Map& D){int Count=0;for(auto Entry:A(M(D,"economy"),"ledger"))if(S(Entry->AsObject(),"kind")==TEXT("pump_install"))++Count;return Count;};
    if(!Check(TEXT("seed actual accepted independent C03 campaign"),Snow&&FWayfarerSession::Valid(Snow)&&F.Seed(Snow)&&WFFleet::Model(F.E())==TEXT("snowowl_c03")))return Finish();
    if(!Check(TEXT("procure one pump core then accept and load actual12U cold contract"),F.G->Session.BuyPumpCore(F.G->Session.PumpCoreQuote()).Ok&&F.G->Session.SelectOrder(TEXT("cold_bulk")).Ok&&F.G->Session.Act(TEXT("accept")).Ok&&F.G->Session.Act(TEXT("load")).Ok))return Finish();
    const int PaidCredits=I(F.D(),"credits"),Schema=I(F.D(),"state_schema");
    Check(TEXT("initial configuration remains at dock without standby"),!WFCold::Standby(F.D())&&WFCold::Status(F.D())==TEXT("站点供冷"));
    auto Air=Clone(M(F.D(),"flight"));Set(Air,"dock","");
    if(!Check(TEXT("persist local departure through existing session save boundary"),F.G->Session.SaveFlight(Air)))return Finish();
    Sync(F);const auto BeforeFault=Clone(F.D());
    for(int J=0;J<362;J++)F.G->Session.AdvanceVoyage(.05);
    auto V0=M(F.D(),"voyage");
    if(!Check(TEXT("native fault trigger automatically engages independent standby without resolving pump"),S(V0,"event")==TEXT("pump")&&WFCold::Standby(F.D())&&WFCold::Broken(F.D())&&!B(V0,"resolved")&&I(V0,"step")==0&&N(V0,"quality")==100))return Finish();
    List Timeline;
    for(int J=0;J<=3600;J++){
        if(J%200==0){const auto UI=WFUI225::Read(*F.G);Timeline.Add(V(Make({{"seconds",J*.05},{"temperatureC",N(M(F.D(),"voyage"),"temperature")},{"quality",N(M(F.D(),"voyage"),"quality")},{"emergencySeconds",N(M(F.D(),"voyage"),"backup_left")},{"cooling",UI.Cooling},{"lossIn",UI.LossIn},{"invoice",WFEconomy::Invoice(F.D())}})).Data);}
        if(J==3600)break;F.G->Session.AdvanceVoyage(.05);
    }
    V0=M(F.D(),"voyage");auto UI=WFUI225::Read(*F.G);
    Check(TEXT("180 seconds remain below8C with no new loss or90-second battery use"),N(V0,"temperature")==6&&N(V0,"quality")==100&&N(V0,"backup_left")==90&&!B(V0,"backup_on")&&I(WFEconomy::Invoice(F.D()),"net")==1830);
    Check(TEXT("presentation names standby with fault preserved and no false loss countdown"),UI.Cold&&UI.Fault&&UI.Cooling.StartsWith(TEXT("备用冷却"))&&UI.LossIn<0&&UI.Backup==0&&WFCold::Status(F.D())==TEXT("备用冷却运行"));
    Check(TEXT("no redundant emergency or bypass action, repair remains available"),!F.G->Session.Allowed(TEXT("backup"))&&!F.G->Session.Allowed(TEXT("cold_bypass"))&&F.G->Session.Allowed(TEXT("diagnose"))&&S(WFRepairUI::Action(*F.G,TEXT("backup"),TEXT("cargo")),"reasonId")==TEXT("standby"));
    const auto Unrepaired=Clone(F.D());Export(TEXT("standby-unrepaired.json"),Unrepaired);
    Check(TEXT("existing save schema reload derives same standby and unresolved fault"),Reload(F)&&I(F.D(),"state_schema")==Schema&&WFCold::Standby(F.D())&&WFCold::Broken(F.D())&&N(M(F.D(),"voyage"),"backup_left")==90);
    auto Deferred=F.G->Session.Act(TEXT("defer_cooling"));
    Check(TEXT("defer states continued standby rather than impending warming"),Deferred.Ok&&Deferred.Message==TEXT("维修已暂缓，备用冷却保持运行。")&&S(WFRepairUI::Action(*F.G,TEXT("defer_cooling"),TEXT("engineering")),"effectCopyId")==TEXT("effect.defer.standby"));
    if(!Check(TEXT("existing diagnose isolate and issued-owned-pump path still works"),F.G->Session.Act(TEXT("diagnose")).Ok&&F.G->Session.Act(TEXT("isolate")).Ok&&F.G->Session.Act(TEXT("spare")).Ok&&WFCold::Standby(F.D())&&B(F.D(),"spare")))return Finish();
    const auto BeforeReplace=Json(F.D()),DiskBefore=Read(F.Store->Path());const int Installs=InstallCount(F.D());
    F.WriteOk=false;const auto Failed=F.G->Session.Act(TEXT("replace"));
    Check(TEXT("replace failure retains exact money core fault standby and disk"),!Failed.Ok&&Json(F.D())==BeforeReplace&&Read(F.Store->Path())==DiskBefore&&B(F.D(),"spare")&&WFCold::Standby(F.D())&&InstallCount(F.D())==Installs);
    F.WriteOk=true;if(!Check(TEXT("reload after rejected replacement still requires original action"),Reload(F)&&B(F.D(),"spare")&&I(M(F.D(),"voyage"),"step")==2&&WFCold::Standby(F.D())))return Finish();
    if(!Check(TEXT("retry installs once without buying another core or clearing unresolved fault"),F.G->Session.Act(TEXT("replace")).Ok&&!F.G->Session.Act(TEXT("replace")).Ok&&InstallCount(F.D())==Installs+1&&I(F.D(),"credits")==PaidCredits&&!B(F.D(),"spare")&&WFCold::Standby(F.D())))return Finish();
    if(!Check(TEXT("retest returns primary, retains historical fault and survives reload"),F.G->Session.Act(TEXT("retest")).Ok&&!WFCold::Standby(F.D())&&!WFCold::Broken(F.D())&&WFCold::Status(F.D())==TEXT("主冷却正常")&&Reload(F)))return Finish();
    F.G->Session.AdvanceVoyage(10);Check(TEXT("primary cools back to4C and cannot repeat a paid repair"),N(M(F.D(),"voyage"),"temperature")==4&&N(M(F.D(),"voyage"),"quality")==100&&I(F.D(),"credits")==PaidCredits&&InstallCount(F.D())==Installs+1&&!F.G->Session.Allowed(TEXT("retest"))&&FWayfarerSession::Valid(F.D()));
    Export(TEXT("repaired.json"),F.D());
    {
        auto Hot=Clone(Unrepaired);Set(M(Hot,"voyage"),"temperature",12.);Set(M(Hot,"voyage"),"quality",80.);
        FRun H(Root/TEXT("save_hot"));if(!Check(TEXT("hot-cargo boundary is a valid independent save"),H.Seed(Hot)))return Finish();
        const auto Before=WFUI225::Read(*H.G);double Last=80;
        bool Monotonic=true;for(int J=0;J<400;J++){H.G->Session.AdvanceVoyage(.05);double Q=N(M(H.D(),"voyage"),"quality");Monotonic&=Q<=Last;Last=Q;}
        Check(TEXT("hot cargo keeps real overtemperature warning, cools, never heals lost quality"),Before.AlertId==TEXT("cold_overtemp")&&Before.LossIn<0&&Monotonic&&Last<80&&Last>77&&N(M(H.D(),"voyage"),"temperature")==6);
        Export(TEXT("hot-after.json"),H.D());
    }
    {
        auto Fan=Clone(Unrepaired);Set(M(Fan,"voyage"),"plan","fan");Set(M(Fan,"voyage"),"event","fan");
        FRun H(Root/TEXT("save_fan"));if(!Check(TEXT("single fan failure also has standby and existing reset exit"),H.Seed(Fan)&&WFCold::Standby(H.D())&&H.G->Session.Act(TEXT("diagnose")).Ok&&H.G->Session.Act(TEXT("restart_fan")).Ok&&!WFCold::Standby(H.D())&&Reload(H)))return Finish();
    }
    {
        auto OldEmergency=Clone(Unrepaired);Set(M(OldEmergency,"voyage"),"backup_on",true);Set(M(OldEmergency,"voyage"),"backup_left",1.);
        Check(TEXT("old C03 emergency-save boundary accepted"),FWayfarerSession::Valid(OldEmergency));
        WFCold::Advance(OldEmergency,2.);
        Check(TEXT("loaded emergency budget does not expire while standby owns cooling"),N(M(OldEmergency,"voyage"),"backup_left")==1&&WFCold::Status(OldEmergency)==TEXT("备用冷却运行")&&WFCold::Valid(OldEmergency));
        auto Dock=Clone(Unrepaired);Set(M(Dock,"flight"),"dock","haven");const auto Before=Json(Dock);WFCold::Advance(Dock,60);
        Check(TEXT("station cooling bypasses standby simulation"),!WFCold::Standby(Dock)&&WFCold::Status(Dock)==TEXT("站点供冷")&&Json(Dock)==Before);
    }
    // One unchanged K01 control reuses MAIN466's measured expectation, not a new baseline.
    auto K=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF467_COLD"))));
    Set(K,"stage","rendezvous");Set(K,"order_key","cold_bulk");Set(K,"loaded",3);Set(K,"contract_terms",WFCatalog::Snapshot(*WFCatalog::FindContract(TEXT("cold_bulk")),TEXT("THERMAL467"),TEXT("haven"),TEXT("relay")));
    auto KV=WFCold::Initial();Set(K,"voyage",KV);Set(M(K,"flight"),"dock","");Set(KV,"plan","pump");Set(KV,"event","pump");Set(KV,"elapsed",18.);Set(KV,"prepared",true);
    for(int J=0;J<3600;J++)WFCold::Advance(K,.05);
    const auto Prior=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF467_BASELINE"))));Map Expected;
    for(auto Row:A(Prior,"outcomes")){auto X=Row->AsObject();if(S(X,"ship")==TEXT("K01-cold-max")&&S(X,"response")==TEXT("none"))Expected=X;}
    Check(TEXT("unchanged K01 control matches accepted180-second thermal and invoice result"),Expected&&!WFCold::Standby(K)&&Equal(V(WFEconomy::Invoice(K)).Data,Get(Expected,"finalBill"))&&FMath::Abs(N(KV,"quality")-N(A(Expected,"timeline").Last()->AsObject(),"quality"))<1e-8);
    Export(TEXT("result.json"),Make({{"passed",Passed},{"timeline",Timeline},{"creditsAfterPumpPurchase",PaidCredits},{"schema",Schema},{"repaired",F.D()},{"oldK01Invoice",WFEconomy::Invoice(K)},{"scope","Isolated native standby candidate, synthetic local exposure and actual owned-core repair/save transactions. No route travel, rendering, speed penalty or final price implemented."}}));
    return Finish();
