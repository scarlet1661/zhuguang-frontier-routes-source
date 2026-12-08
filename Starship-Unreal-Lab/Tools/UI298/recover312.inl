// Linked only in the test host. The enclosing commandlet starts a fresh game world each time.
WFData::Map RunOutlets293(AWayfarerGameRuntime& R,bool){
    auto& G=*R.Game;const int Phase=FCString::Atoi(*FPlatformMisc::GetEnvironmentVariable(TEXT("WF312_PHASE")));
    const auto Start=Clone(G.Session.Data());List Checks,Milestones;bool Passed=true;
    auto Check=[&](bool Ok,const TCHAR* What){
        Passed&=Ok;Checks.Add(V(Make({{"name",FString(What)},{"pass",Ok}})).Data);
        if(!Ok)UE_LOG(LogTemp,Error,TEXT("WF312 %d: %s / %s"),Phase,What,*G.Message);
        return Ok;
    };
    auto State=[&](const TCHAR* Event){
        const auto D=G.Session.Data(),Voy=M(D,"voyage"),Job=M(M(D,"engineer"),"job");const auto UI=WFRepairUI::Read(G);
        return Make({{"event",FString(Event)},{"cash",I(D,"credits")},{"material",I(Voy,"parts")},{"spare",B(D,"spare")},
            {"step",I(Voy,"step")},{"broken",WFCold::Broken(D)},{"held",B(Job,"held")},{"progress",N(Job,"progress")},
            {"action",Get(UI.Plan,"canonicalActionId")},{"owner",Get(UI.Plan,"owner")},{"crewPhase",S(Job,"phase")},
            {"partsAuthorized",B(M(D,"engineer"),"parts")},{"crewSpent",I(Job,"spent")},{"dock",G.Session.Dock()}});
    };
    const auto BeforeProjection=Json(G.Session.Data());
    Milestones.Add(V(State(TEXT("loaded"))).Data);
    const bool ReadOnly=BeforeProjection==Json(G.Session.Data());
    auto Result=[&](){return Make({{"passed",Passed},{"phase",Phase},{"pid",double(FPlatformProcess::GetCurrentProcessId())},
        {"file",R.Save->Path()},{"loadKind",R.Save->LoadKind},{"checks",Checks},{"readOnlyProjection",ReadOnly},
        {"report",FPlatformMisc::GetEnvironmentVariable(TEXT("WF293_REPORT"))},{"start",Start},{"end",Clone(G.Session.Data())},
        {"events",Milestones},{"receipts",Array({Clone(M(G.Session.Data(),"receipt"))})}});};
    if(!Check(ReadOnly&&R.Save->LoadKind==TEXT("primary")&&!G.Session.ReadOnly&&G.Session.RepairEvents.Sequence()==0,TEXT("clean startup from primary without replaying a prior repair event")))return Result();
    G.StellarEnabled=true;R.Execute(TEXT("resume"));
    auto Walk=[&](FVector3f Feet){
        G.ClosePanel();R.Player->Seated=false;R.Player->SetExternal(false);G.SetPresentationView(false,false);
        G.Feet=Feet;R.Player->SetActorLocation(AWayfarerMechanisms::Unity(Feet.X,Feet.Y,Feet.Z)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
    };
    auto Terminal=[&](const FString& Id){Walk(FWayfarerGameplay::Stations().FindChecked(Id));return G.OpenPanel(Id);};
    auto Screen=[&](const FString& Action){
        const int Key=WFView::Actions(G,G.Panel).IndexOfByKey(Action);
        if(Key<0||Key>=5)return false;
        R.Execute(TEXT("screen:")+FString::FromInt(Key+1));return true;
    };
    auto Record=[&](const TCHAR* Event){Milestones.Add(V(State(Event)).Data);};
    const auto Voyage=[&](){return M(G.Session.Data(),"voyage");};
    const auto Job=[&](){return M(M(G.Session.Data(),"engineer"),"job");};
    if(Phase==0){
        G.SetPresentationView(false,true);G.Feet=FVector3f(0,0,5.9);
        if(!G.Flight.Cruise&&!Check(G.Travel(),TEXT("resume medical route")))return Result();
        Walk(FVector3f(0,0,4.3f));
        auto Until=[&](TFunctionRef<bool()> IsReady){
            for(int I=0;I<5000&&!IsReady()&&!G.EngineerSaveFailed;++I){
                R.UpdateEngineer(.05f);if(R.Engineer){auto Feet=R.Engineer->Feet();R.Ship->Advance(.05f,nullptr,&Feet);}
                G.TickNavigation(.05f,true);
            }
            return IsReady()&&!G.EngineerSaveFailed;
        };
        if(!Check(Until([&](){return S(Job(),"phase")==TEXT("permission");})&&Terminal(TEXT("crew")),TEXT("engineer waits for authorization")))return Result();
        R.Execute(TEXT("crew:parts"));Record(TEXT("authorized"));
        if(!Check(B(M(G.Session.Data(),"engineer"),"parts")&&!I(Voyage(),"parts"),TEXT("authorization spends nothing")))return Result();
        Walk(FVector3f(0,0,4.3f));
        if(!Check(Until([&](){return B(G.Session.Data(),"spare")&&S(Job(),"action")==TEXT("replace")&&N(Job(),"progress")>0&&G.RepairTelemetry.Attendance.AtStation;}),TEXT("pump in hand and physical engineer working on fitting")))return Result();
        Record(TEXT("engineer-at-pump"));
        if(!Check(Terminal(TEXT("pump")),TEXT("player opens pump during work")))return Result();
        const auto Before=Clone(G.Session.Data());FString Bytes,After;
        if(!FFileHelper::LoadFileToString(Bytes,*R.Save->Path())){Check(false,TEXT("read synthetic file"));return Result();}
        {
            TUniquePtr<IFileHandle> Lock(FPlatformFileManager::Get().GetPlatformFile().OpenWrite(*(R.Save->Path()+TEXT(".lock")),false,false));
            if(!Check(Lock.IsValid()&&Screen(TEXT("replace")),TEXT("ordinary pump control used with denied write")))return Result();
        }
        if(!Check(G.Flight.SaveFailed&&Equal(V(Before).Data,V(G.Session.Data()).Data)&&FFileHelper::LoadFileToString(After,*R.Save->Path())&&After==Bytes,
            TEXT("rejected takeover preserves owner, part, progress, money and file bytes")))return Result();
        Record(TEXT("player-write-failed"));
    }else if(Phase==1){
        if(!Check(WFCold::Broken(Start)&&B(Start,"spare")&&!B(Job(),"held")&&S(Job(),"action")==TEXT("replace")&&N(Job(),"progress")>0&&I(Voyage(),"parts")==0,
            TEXT("in-progress fitting and unspent spare restored")))return Result();
        if(!Check(Terminal(TEXT("pump"))&&Screen(TEXT("replace"))&&I(Voyage(),"step")==3&&I(Voyage(),"parts")==120&&
            !B(G.Session.Data(),"spare")&&B(Job(),"held")&&!G.Session.Allowed(TEXT("replace")),TEXT("player takes over with the terminal key and fits the only spare")))return Result();
        Record(TEXT("player-fitted"));
    }else if(Phase==2){
        if(!Check(B(Job(),"held")&&WFCold::Broken(Start)&&I(Voyage(),"step")==3&&I(Voyage(),"parts")==120&&!B(Start,"spare"),TEXT("player ownership and paid part survive restart")))return Result();
        Walk(FVector3f(0,0,4.3f));for(int I=0;I<80;++I)R.UpdateEngineer(.05f);
        if(!Check(I(Voyage(),"step")==3&&B(Job(),"held")&&Terminal(TEXT("engineering"))&&Screen(TEXT("retest"))&&!WFCold::Broken(G.Session.Data()),
            TEXT("worker cannot steal retest; player's engineering terminal clears fault")))return Result();
        Record(TEXT("player-retested"));
        G.ClosePanel();G.SetPresentationView(false,true);G.Feet=FVector3f(0,0,5.9);
        if(G.Session.Dock().IsEmpty()&&!G.Flight.Cruise&&!Check(G.Travel(),TEXT("rejoin route after repair")))return Result();
        for(int I=0;I<20000&&G.Session.Dock().IsEmpty();++I)G.TickNavigation(.05f,true);
        if(!Check(G.Session.Dock()==TEXT("relay")&&G.Act(TEXT("deliver"))&&I(M(G.Session.Data(),"receipt"),"parts")==120,
            TEXT("arrive and settle with one pump charge")))return Result();
        Record(TEXT("paid"));
    }else if(Phase==3){
        if(!Check(G.Session.Stage()==TEXT("settled")&&!G.Session.Allowed(TEXT("deliver"))&&!G.Cargo.Busy()&&I(M(Start,"receipt"),"parts")==120,TEXT("settled reload cannot pay twice")))return Result();
        Record(TEXT("paid-reopened"));
    }else{Check(false,TEXT("unknown test phase"));return Result();}
    Check(G.PrepareExit(),TEXT("normal save-exit checkpoint"));return Result();
}
