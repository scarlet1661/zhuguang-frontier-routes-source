    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF425_OUT"));
    auto Dump=[&](const TCHAR* Name){FFileHelper::SaveStringToFile(Json(F.D()),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF425_PHASE"))==TEXT("reopen")){
        auto Expected=Parse(Read(Out/TEXT("final-state.json")));
        Check(TEXT("separate process recovers outer-region balance inventory and invoice exactly"),F.G->Session.IsValid()&&Json(F.D())==Json(Expected)&&F.G->Session.Dock()==TEXT("outer_hub"));
        Check(TEXT("recovery reward cannot be collected twice"),!F.G->Act(TEXT("deliver"))&&Json(F.D())==Json(Expected));
        Check(TEXT("old core remains reachable after outer-region save"),F.G->ChooseDestination(TEXT("haven"))&&F.Fly(TEXT("haven"))&&F.Reload());
        return Finish();
    }
    FString Error;Check(TEXT("catalogue and all 56 directed stellar routes validate"),WFCatalog::Validate(Error)&&WFStellar::Validate(Error));
    bool Routes=true;for(const auto& A:WFStellar::Locations())for(const auto& B:WFStellar::Locations())if(A.Id!=B.Id){auto Route=WFStellar::Plan(A.Id,B.Id,true);Routes&=Route.Valid&&Route.CruiseSeconds>=15&&Route.CruiseSeconds<=28;}
    Check(TEXT("noncoplanar new locations keep bounded travel time"),Routes&&WFStellar::Find(TEXT("outer_hub"))->Frame.Origin.Y!=WFStellar::Find(TEXT("belt_mine"))->Frame.Origin.Y);
    const auto Old=Json(F.D()),OldDisk=Read(F.Store->Path());const int OldWrites=F.Writes;
    for(const auto& C:WFCatalog::Contracts())F.G->Session.OrderOffer(C.Id);
    Check(TEXT("browsing expansion does not migrate legacy state or touch money"),Json(F.D())==Old&&F.Writes==OldWrites&&!Has(F.E(),"outer_market"));
    F.WriteOk=false;
    Check(TEXT("refused new-region selection preserves old save bytes and schema"),!F.G->SelectOrder(TEXT("outer_supply"))&&Json(F.D())==Old&&Read(F.Store->Path())==OldDisk);F.WriteOk=true;
    if(!Check(TEXT("explicit selection upgrades once to schema15 and seeds only supply-station market"),F.G->SelectOrder(TEXT("outer_supply"))&&I(F.D(),"state_schema")==15&&WFEconomy::Stations(F.E()).Num()==4&&F.Reload()))return Finish();
    Check(TEXT("unmanned sites never offer one-credit phantom market stock"),!WFEconomy::CanTrade(F.E(),TEXT("belt_mine"),TEXT("parts"),true)&&!WFEconomy::CanTrade(F.E(),TEXT("silent_relay"),TEXT("water"),false)&&WFEconomy::TradeTotal(F.E(),TEXT("belt_mine"),TEXT("water"),4,true)==0);
    Dump(TEXT("start-seed.json"));
    auto Job=[&](const TCHAR* Id,const TCHAR* Destination){
        if(F.G->Session.Stage()==TEXT("settled"))F.G->Act(TEXT("next"));
        return F.G->SelectOrder(Id)&&F.G->Act(TEXT("accept"))&&F.G->Act(TEXT("load"))&&F.Drain()&&F.Fly(Destination)&&F.G->Act(TEXT("deliver"))&&F.Drain()&&F.Reload();
    };
    if(!Check(TEXT("leave core and deliver eight supply units to new station"),Job(TEXT("outer_supply"),TEXT("outer_hub"))))return Finish();Dump(TEXT("hub-seed.json"));
    auto Buy=F.G->Session.Quote(TEXT("water"),1,true);const int Money=I(F.D(),"credits");
    if(!Check(TEXT("supply station supports existing trade loading unloading and durable stock"),B(Buy,"ok")&&F.G->Trade(Buy)&&F.Drain()&&F.Reload()&&I(F.D(),"credits")==Money-I(Buy,"total")&&F.G->Trade(F.G->Session.Quote(TEXT("water"),1,false))&&F.Drain()))return Finish();
    if(!Check(TEXT("mining supply travels through outer region and unloads at extraction site"),Job(TEXT("belt_supply"),TEXT("belt_mine"))))return Finish();Dump(TEXT("mine-seed.json"));
    F.G->Act(TEXT("next"));Check(TEXT("remote industrial site exposes only its real originating contract"),!B(F.G->Session.OrderOffer(TEXT("relief")),"selectable")&&B(F.G->Session.OrderOffer(TEXT("belt_ore")),"acceptable"));
    if(!Check(TEXT("twelve ore units return along same persistent region network"),Job(TEXT("belt_ore"),TEXT("outer_hub"))))return Finish();
    if(!Check(TEXT("player can independently choose and reach abandoned relay"),F.G->ChooseDestination(TEXT("silent_relay"))&&F.Fly(TEXT("silent_relay"))&&F.Reload()))return Finish();Dump(TEXT("relay-seed.json"));
    if(!Check(TEXT("recover existing cargo container from abandoned site"),F.G->SelectOrder(TEXT("relay_recovery"))&&F.G->Act(TEXT("accept"))&&F.G->Act(TEXT("load"))&&F.Drain()&&F.Reload()&&F.Fly(TEXT("outer_hub"))))return Finish();
    const auto Before=Json(F.D()),Disk=Read(F.Store->Path());const int Pay=I(WFEconomy::Invoice(F.D()),"net"),Credits=I(F.D(),"credits");
    F.WriteOk=false;Check(TEXT("refused recovery payout retains recovered equipment money and durable record"),!F.G->Act(TEXT("deliver"))&&Json(F.D())==Before&&Read(F.Store->Path())==Disk);F.WriteOk=true;
    Check(TEXT("recovery retry pays signed reward once and completes physical unloading"),F.G->Act(TEXT("deliver"))&&!F.G->Act(TEXT("deliver"))&&I(F.D(),"credits")==Credits+Pay&&F.Drain()&&F.Reload());
    Check(TEXT("new envelope prevents old readers interpreting expanded location state"),I(Parse(Read(F.Store->Path())),"version")==24&&FWayfarerSaveStore::Decode(Read(F.Store->Path())).IsValid());
    auto Corrupt=Clone(F.D());M(Corrupt,"economy")->RemoveField(TEXT("outer_market"));Check(TEXT("ledger cannot silently lose outer market admission"),!FWayfarerSession::Valid(Corrupt));
    Dump(TEXT("final-state.json"));
    // CORE425
    return Finish();
