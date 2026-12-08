    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF368_OUT"));
    auto Export=[&](const FString& Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/(Name+TEXT(".json"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    auto Same=[](const Map& A0,const Map& B0){return Equal(V(A0).Data,V(B0).Data);};
    const bool Reopening=FPlatformMisc::GetEnvironmentVariable(TEXT("WF336_PHASE"))==TEXT("reopen");
    const FString ExpectedPath=Root/TEXT("cases.json");
    if(Reopening){
        const auto Expected=Parse(Read(ExpectedPath));
        for(const auto& Entry:A(Expected,"cases")){
            const auto E0=Entry->AsObject();FRun R(Root/S(E0,"fixture"));
            Check(TEXT("new process restores exact state without replaying ")+S(E0,"name"),
                !R.Store->ReadOnly&&R.G->Session.IsValid()&&Same(R.D(),M(E0,"expected")));
        }
        Check(TEXT("main campaign survives separate process"),!F.Store->ReadOnly&&F.G->Session.Dock()==TEXT("haven")&&I(F.E(),"repair_kits")==1);
        return Finish();
    }
    if(!Check(TEXT("load signed synthetic injury and navigate to actual Haven stopover"),
        F.Seed(Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF368_SEED")))))&&F.G->Travel()))return Finish();
    F.G->ReturnSelection=TEXT("haven");
    if(!Check(TEXT("confirm Haven diversion without altering original delivery"),F.G->Travel()))return Finish();
    for(int N0=0;N0<20000&&F.G->Session.Dock().IsEmpty()&&!F.G->Flight.SaveFailed;++N0)F.G->TickNavigation(.05f,true);
    F.Remote();
    if(!Check(TEXT("damaged berth reached, purchase is priced from real market"),F.G->Session.Dock()==TEXT("haven")&&
        F.G->Session.BuyRepairKit(F.G->Session.RepairKitQuote()).Ok&&I(F.E(),"repair_kits")==1&&I(F.D(),"credits")==919))return Finish();
    const auto Empty=Clone(F.D());Export(TEXT("crew-seed"),Empty);
    FRun Setup(Root/TEXT("save_setup"));
    if(!Check(TEXT("free hiring creates real durable crew policy"),Setup.Seed(Empty)&&Setup.G->EngineerCommand(TEXT("hire"))&&
        I(Setup.D(),"credits")==919&&WFEngineer::Employed(Setup.D())&&!B(M(Setup.D(),"engineer"),"assist")))return Finish();
    const auto Hired=Clone(Setup.D());
    if(!Check(TEXT("assist and pump permission remain separate from cabinet kits"),Setup.G->EngineerCommand(TEXT("assist"))&&
        Setup.G->EngineerCommand(TEXT("parts"))&&I(M(Setup.D(),"engineer"),"budget")==120&&I(Setup.E(),"repair_kits")==1))return Finish();
    const auto Policy=Clone(Setup.D());
    if(!Check(TEXT("dispatch creates a request and does not spend a kit"),Setup.G->DriveCrewCommand(TEXT("drive_send_starboard"))&&I(Setup.E(),"repair_kits")==1))return Finish();
    const auto Requested=Clone(Setup.D());
    struct FCase {const TCHAR* Id;Map Seed;bool Drive;};
    const TArray<FCase> Cases={
        {TEXT("hire"),Empty,false},{TEXT("dismiss"),Hired,false},{TEXT("assist"),Hired,false},
        {TEXT("standby"),Policy,false},{TEXT("parts"),Hired,false},{TEXT("no_parts"),Policy,false},
        {TEXT("drive_send_starboard"),Hired,true},{TEXT("drive_cancel"),Requested,true},{TEXT("drive_authorize"),Requested,true}};
    List ReopenCases,Results;
    auto Retain=[&](FRun& R,const FString& Name){ReopenCases.Add(V(Make({{"name",Name},{"fixture",FPaths::GetCleanFilename(R.Root)},{"expected",Clone(R.D())}})).Data);};
    for(const auto& C0:Cases)for(bool CommitFailure:{false,true}){
        const FString Name=FString(C0.Id)+(CommitFailure?TEXT("-commit"):TEXT("-checkpoint"));
        FRun R(Root/(TEXT("save_")+Name));
        if(!Check(TEXT("seed ")+Name,R.Seed(C0.Seed)&&R.G->CheckpointNavigation()))return Finish();
        R.G->RepairTelemetry={true,{TEXT("engineering"),true,false}}; // CPU attendance only; real route stays a GPU/Shipping check.
        const auto Before=Clone(R.D());const auto Disk=Read(R.Store->Path());
        const char* Target=C0.Drive?"ship_drive":"engineer";
        R.Reject=[&](const Map& Proposed){return !CommitFailure||!Same(M(Proposed,Target),M(Before,Target));};
        auto Command=[&](){return C0.Drive?R.G->DriveCrewCommand(C0.Id):R.G->EngineerCommand(C0.Id);};
        const bool Accepted=Command();const FString Message=R.G->Message,Notice=R.G->Flight.Notice;
        if(!Check(TEXT("refused writer preserves durable state and inventory: ")+Name,!Accepted&&R.Rejected==1&&
            Same(R.D(),Before)&&Read(R.Store->Path())==Disk&&I(R.E(),"repair_kits")==1&&I(R.D(),"credits")==919))return Finish();
        const FString Expected=CommitFailure?TEXT("保存失败，本次操作未生效。"):
            C0.Drive?TEXT("保存失败，航行已暂停。"):TEXT("保存失败，船员指令未生效。");
        if(!Check(TEXT("distinct checkpoint/transaction feedback: ")+Name,
            (C0.Drive&&!CommitFailure?Notice:Message)==Expected&&!R.G->DrivePatchSaveFailed&&!R.G->EngineerSaveFailed))return Finish();
        Results.Add(V(Make({{"name",Name},{"message",Message},{"flightNotice",Notice},{"expected",Expected},{"writes",R.Writes},{"rejected",R.Rejected}})).Data);
        R.Reject=nullptr;Retain(R,Name+TEXT("-failed-reopen"));
        FRun Retry(Root/(TEXT("save_retry_")+Name));
        if(!Check(TEXT("retry loads previous persisted state: ")+Name,Retry.Seed(R.D())))return Finish();
        Retry.G->RepairTelemetry={true,{TEXT("engineering"),true,false}};
        auto Again=[&](){return C0.Drive?Retry.G->DriveCrewCommand(C0.Id):Retry.G->EngineerCommand(C0.Id);};
        if(!Check(TEXT("original command succeeds once and repeated command cannot resubmit: ")+Name,Again()))return Finish();
        const auto After=Clone(Retry.D());const auto Saved=Read(Retry.Store->Path());const int Writes=Retry.Writes;
        if(!Check(TEXT("duplicate command leaves state file and ledger unchanged: ")+Name,!Again()&&Same(Retry.D(),After)&&Read(Retry.Store->Path())==Saved&&Writes==Retry.Writes))return Finish();
        Retain(Retry,Name+TEXT("-successful-reopen"));
    }
    // Failed dismissal is tested above; this specifically reproduces Claude's stale hired flag sequence against the real runtime.
    FRun Rehire(Root/TEXT("save_rehire"));
    if(!Check(TEXT("dismiss then rejected rehire remains genuinely vacant"),Rehire.Seed(Hired)&&Rehire.G->EngineerCommand(TEXT("dismiss"))))return Finish();
    Rehire.WriteOk=false;const auto Vacant=Clone(Rehire.D());
    Check(TEXT("failed rehire cannot resurrect former employment"),!Rehire.G->EngineerCommand(TEXT("hire"))&&!WFEngineer::Employed(Rehire.D())&&Same(Vacant,Rehire.D()));
    Rehire.WriteOk=true;Retain(Rehire,TEXT("rehire-failed"));
    Check(TEXT("explicit rehire retry commits once without recruitment fee"),Rehire.G->EngineerCommand(TEXT("hire"))&&!Rehire.G->EngineerCommand(TEXT("hire"))&&I(Rehire.D(),"credits")==919);
    // The failed-vacancy case needs its own durable file; retain successful rehire separately.
    FRun Vacancy(Root/TEXT("save_vacancy"));Check(TEXT("vacant restart fixture"),Vacancy.Seed(Vacant));
    ReopenCases.Pop();Retain(Vacancy,TEXT("rehire-failed"));Retain(Rehire,TEXT("rehire-success"));
    Set(Stats,"failures",Results);Set(Stats,"reopenCases",ReopenCases.Num());
    Check(TEXT("persist all independent restart expectations"),FFileHelper::SaveStringToFile(Json(Make({{"cases",ReopenCases}})),*ExpectedPath));
    Export(TEXT("failure-matrix"),Stats);
    return Finish();
