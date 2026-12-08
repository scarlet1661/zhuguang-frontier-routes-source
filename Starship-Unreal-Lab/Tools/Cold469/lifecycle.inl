    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF469_OUT"));
    auto Export=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    auto Reload=[&](FRun& R){if(!R.G->Session.Flush())return false;const FString Before=Json(R.D());R.G.Reset();R.Open();++R.Reopens;return !R.Store->ReadOnly&&Json(R.D())==Before;};
    auto Count=[&](const Map& D,const FString& Kind){int Total=0;for(auto V0:A(M(D,"economy"),"ledger"))if(S(V0->AsObject(),"kind")==Kind)++Total;return Total;};
    const auto Settled=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF469_SETTLED"))));
    List Snapshots;
    auto Snap=[&](const TCHAR* Tag,const Map& D){Snapshots.Add(V(Make({{"tag",FString(Tag)},{"stage",S(D,"stage")},{"serial",I(D,"serial")},{"schema",I(D,"state_schema")},{"event",S(M(D,"voyage"),"event")},{"step",I(M(D,"voyage"),"step")},{"broken",WFCold::Broken(D)},{"coolingSerial",I(M(D,"voyage"),"cooling_serial")},{"credits",I(D,"credits")},{"cores",I(M(D,"economy"),"pump_cores")},{"held",B(D,"spare")},{"installs",Count(D,TEXT("pump_install"))}})).Data);};
    if(!Check(TEXT("load prior actual C03 paid voyage without automatic schema migration"),Settled&&FWayfarerSession::Valid(Settled)&&F.Seed(Settled)&&I(F.D(),"state_schema")==20&&WFCold::Broken(F.D())&&F.G->Session.Allowed(TEXT("diagnose"))))return Finish();
    Snap(TEXT("settled-unrepaired"),F.D());
    const auto Before=Json(F.D()),OldBytes=Read(F.Store->Path());const int Serial=I(F.D(),"serial");
    F.WriteOk=false;
    Check(TEXT("failed next-order commit cannot migrate clear fault or change disk"),!F.G->Session.Act(TEXT("next")).Ok&&Json(F.D())==Before&&Read(F.Store->Path())==OldBytes);
    F.WriteOk=true;
    if(!Check(TEXT("next orders carry unresolved equipment, reset voyage time and preserve fault after reopen"),Reload(F)&&F.G->Session.Act(TEXT("next")).Ok&&Reload(F)&&I(F.D(),"serial")==Serial+1&&I(F.D(),"state_schema")==21&&I(M(F.D(),"voyage"),"cooling_serial")==Serial&&WFCold::Broken(F.D())&&N(M(F.D(),"voyage"),"elapsed")==0&&N(M(F.D(),"voyage"),"quality")==100))return Finish();
    {TArray<FString> Files;IFileManager::Get().FindFiles(Files,*(F.Store->Path()+TEXT(".upgrade-v29-*")),true,false);bool Exact=false;for(const auto& N0:Files)Exact|=Read(FPaths::GetPath(F.Store->Path())/N0)==OldBytes;
        Check(TEXT("first new-format commit preserves exact v29 recovery archive and writes envelope30"),Exact&&I(Parse(Read(F.Store->Path())),"version")==30);}
    Snap(TEXT("next-orders-unrepaired"),F.D());Export(TEXT("carried-available.json"),F.D());
    auto Invalid=Clone(F.D());Set(M(Invalid,"voyage"),"cooling_serial",I(F.D(),"serial")+1);
    Check(TEXT("future fault ownership serial is rejected"),!FWayfarerSession::Valid(Invalid));
    Invalid=Clone(F.D());Set(Invalid,"state_schema",20);Check(TEXT("new carry semantics cannot be disguised as old schema"),!FWayfarerSession::Valid(Invalid));
    if(!Check(TEXT("accept and load next real contract retains old pump fault without waiting for a new trigger"),F.G->Session.SelectOrder(TEXT("cold_bulk")).Ok&&F.G->Session.Act(TEXT("accept")).Ok&&F.G->Session.Act(TEXT("load")).Ok&&Reload(F)&&WFCold::Broken(F.D())&&I(M(F.D(),"voyage"),"step")==0&&N(M(F.D(),"voyage"),"elapsed")==0))return Finish();
    Snap(TEXT("next-contract-loaded"),F.D());Export(TEXT("next-contract.json"),F.D());
    // Exercise the other destructive reset path (free departure), without
    // replaying the already-accepted long flight or pretending to validate visuals.
    {FRun R(Root/TEXT("save_free"));Check(TEXT("free departure also carries the unresolved pump fault"),R.Seed(Settled)&&R.G->Travel()&&WFCold::Broken(R.D())&&I(M(R.D(),"voyage"),"cooling_serial")==Serial&&I(R.D(),"state_schema")==21);Export(TEXT("free-departure.json"),R.D());}
    // Complete existing device actions after settlement; no new purchase rule.
    FRun R(Root/TEXT("save_post_delivery_repair"));
    if(!Check(TEXT("post-delivery repair buys one core into the existing cabinet then uses it"),R.Seed(Settled)&&WFPumpStock::Active(R.D())&&R.G->Session.BuyPumpCore(R.G->Session.PumpCoreQuote()).Ok&&R.G->Session.Act(TEXT("diagnose")).Ok&&R.G->Session.Act(TEXT("isolate")).Ok&&R.G->Session.Act(TEXT("spare")).Ok))return Finish();
    const int Credits=I(R.D(),"credits"),Installs=Count(R.D(),TEXT("pump_install"));const auto RepairBefore=Json(R.D()),RepairDisk=Read(R.Store->Path());
    R.WriteOk=false;Check(TEXT("post-delivery replacement rejection preserves core credits receipt and disk"),!R.G->Session.Act(TEXT("replace")).Ok&&Json(R.D())==RepairBefore&&Read(R.Store->Path())==RepairDisk);
    R.WriteOk=true;if(!Check(TEXT("retry after reopen installs one owned core and does not recharge settled contract"),Reload(R)&&R.G->Session.Act(TEXT("replace")).Ok&&!R.G->Session.Act(TEXT("replace")).Ok&&I(R.D(),"credits")==Credits&&Count(R.D(),TEXT("pump_install"))==Installs+1&&Json(M(R.D(),"receipt"))==Json(M(Settled,"receipt"))))return Finish();
    Snap(TEXT("installed-awaiting-retest"),R.D());
    if(!Check(TEXT("new order between replacement and retest retains exact old installation ledger link"),R.G->Session.Act(TEXT("next")).Ok&&Reload(R)&&WFCold::Broken(R.D())&&I(M(R.D(),"voyage"),"step")==3&&I(M(R.D(),"voyage"),"cooling_serial")==Serial&&R.G->Session.Allowed(TEXT("retest"))))return Finish();
    Snap(TEXT("next-orders-awaiting-retest"),R.D());
    Invalid=Clone(R.D());Set(M(Invalid,"voyage"),"cooling_serial",I(R.D(),"serial"));
    Check(TEXT("old installation cannot be claimed as a current-order pump charge"),!FWayfarerSession::Valid(Invalid));
    if(!Check(TEXT("retest resolves the retained fault once and survives independent reopen"),R.G->Session.Act(TEXT("retest")).Ok&&!R.G->Session.Act(TEXT("retest")).Ok&&Reload(R)&&!WFCold::Broken(R.D())&&I(R.D(),"credits")==Credits&&Count(R.D(),TEXT("pump_install"))==Installs+1))return Finish();
    Snap(TEXT("retested"),R.D());Export(TEXT("repaired.json"),R.D());
    // Both ships must be in the same port for a switch. This separate synthetic
    // position fixture tests the ownership guard, not a flight/clearance claim.
    auto AtHome=[&](const Map& D){auto P=Clone(D);const auto Home=FWayfarerFlight::Port(TEXT("haven"));Set(P,"flight",FWayfarerSession::FlightData({TEXT("haven"),Home,0,0,TEXT("haven")}));return P;};
    FRun S0(Root/TEXT("save_switch_guard"));
    auto Unrepaired=Parse(Read(Out/TEXT("carried-available.json")));
    if(!Check(TEXT("unresolved cold fault cannot be parked to evade repair"),S0.Seed(AtHome(Unrepaired))))return Finish();
    S0.G->Session.VesselCandidate=true;
    Check(TEXT("existing swap guard rejects unresolved ship, preserving its fault"),!B(S0.G->Session.VesselQuote(TEXT("legacy-kestrel-0001")),"ok")&&WFCold::Broken(S0.D()));
    if(!Check(TEXT("repair restores the existing ship-switch exit without moving damage to the other hull"),S0.Seed(AtHome(R.D()))))return Finish();
    S0.G->Session.VesselCandidate=true;
    const auto Q=S0.G->Session.VesselQuote(TEXT("legacy-kestrel-0001"));
    Check(TEXT("switch after completed repair succeeds and reopens healthy cold equipment"),B(Q,"ok")&&S0.G->Session.SwitchVessel(Q).Ok&&Reload(S0)&&WFFleet::Model(S0.E())==TEXT("kestrel_k01")&&!WFCold::Broken(S0.D()));
    Export(TEXT("switched.json"),S0.D());
    // A settled fan fault uses the existing free reset, without buying a core.
    {auto Fan=Clone(Settled);Set(M(Fan,"voyage"),"plan","fan");Set(M(Fan,"voyage"),"event","fan");FRun H(Root/TEXT("save_settled_fan"));
        Check(TEXT("settled fan fault preserves free diagnose/reset exit and unchanged balance"),H.Seed(Fan)&&H.G->Session.Act(TEXT("diagnose")).Ok&&H.G->Session.Act(TEXT("restart_fan")).Ok&&Reload(H)&&!WFCold::Broken(H.D())&&I(H.D(),"credits")==I(Settled,"credits"));}
    Export(TEXT("result.json"),Make({{"passed",Passed},{"snapshots",Snapshots},{"repairCredits",Credits},{"repairCoreInstalls",Count(R.D(),TEXT("pump_install"))-Installs},{"scope","Isolated native state lifecycle, post-settlement owned-core actions and existing ship-switch guard. Optional cooling_serial uses schema21/envelope30 and exact old-format archive. No new prices/speed, physical path, GPU or production install."}}));
    return Finish();
