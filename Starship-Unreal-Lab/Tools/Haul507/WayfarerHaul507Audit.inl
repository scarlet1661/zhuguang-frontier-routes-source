// Independent earned two-ship campaign; real Slate transactions and travel.
Map Haul507(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot){
    auto& G=*R.Game;auto& S0=G.Session;auto PC=Cast<APlayerController>(Pilot.Controller);
    auto HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Stage=0,Warm=0;static bool Pending=false,Recovery=false,Handoff=false;static FString Name;
    static Map Loaded,Before;static List Images;static HANDLE Lock=INVALID_HANDLE_VALUE;
    const FString Target=TEXT("commissioned-1");
    auto Click=[&](const FString& Id){return HUD->ClickAuditButton(Id);};
    auto Status=[&](){return WFNpcHaul::Status(S0.Data());};
    auto Control=[&](){Pilot.SetActorTickEnabled(true);Pilot.Camera->bUsePawnControlRotation=true;Pilot.SetExternal(true);G.SetPresentationView(true,false);G.ClosePanel();HUD->WorkbenchKey(EKeys::F1);R.RefreshInput();};
    auto Until=[&](TFunctionRef<bool()> Reached){for(int J=0;J<32000&&!Reached()&&!G.Flight.SaveFailed;++J)R.Simulate(.05f);return Reached()&&!G.Flight.SaveFailed;};
    auto Page=[&](){Control();return Press(Pilot,EKeys::F2)&&Click(TEXT("yard"))&&Click(TEXT("yard:tab:fleet"))&&Click(TEXT("fleet:select:")+Target);};
    auto Capture=[&](const TCHAR* Label,int Next){Name=Label;Stage=Next;Warm=0;Pending=false;};
    auto CloseLock=[&](){if(Lock!=INVALID_HANDLE_VALUE){CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;}};
    auto End=[&](bool OK){CloseLock();return Make({{"passed",OK},{"normalEntry",ActionsDone},{"samples",Images},
        {"loadedState",Loaded},{"finalState",Clone(S0.Data())},{"transactionRecovery",Recovery},{"flightHandoff",Handoff},
        {"simulationAccelerated",true},{"manualHelmTest",false},{"haul",Status()}});};
    auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
    if(!ActionsDone){
        Loaded=Clone(S0.Data());if(!Click(TEXT("title:resume")))return Fail(TEXT("haul normal title resumes independent earned fleet"));
        ActionsDone=true;Control();R.Simulate(.02f);
        if(Phase==126){
            if(!B(Status(),"active")||!G.Flight.State.StellarTransfer||!G.Travel()||!Until([&](){return S0.Dock()==TEXT("haven");}))return Fail(TEXT("reopened player ship completes actual return with haul retained"));
            Handoff=true;
            if(S(Status(),"phase")!=TEXT("ready")||!Page()||!Click(TEXT("fleet:haul-collect"))||!G.CheckpointNavigation())return Fail(TEXT("returned idle ship exposes one existing fleet settlement action"));
            Before=Clone(S0.Data());Lock=CreateFileW(*(R.Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
            if(Lock==INVALID_HANDLE_VALUE||!Click(TEXT("shipyard:confirm"))||Json(S0.Data())!=Json(Before))return Fail(TEXT("refused settlement keeps payout and reservation"));
            Capture(TEXT("haul-settlement-refused"),3);return {};
        }
        if(S0.Dock()!=TEXT("haven")||B(Status(),"active")||!G.ChooseDestination(TEXT("relay")))return Fail(TEXT("idle earned second ship begins at haven"));
        // Actual player cargo proves the NPC job neither consumes nor duplicates it.
        if(!G.Trade(S0.Quote(TEXT("water"),1,true))||!Until([&](){return !G.Cargo.Busy();})||!Page()||!Click(TEXT("fleet:haul")))return Fail(TEXT("ordinary purchase loads player cargo before spare-ship quotation"));
        Capture(TEXT("haul-dispatch-quote"),1);return {};
    }
    R.Simulate(FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f));R.RefreshInput();
    if(Stage==2){
        Before=Clone(S0.Data());Lock=CreateFileW(*(R.Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
        if(Lock==INVALID_HANDLE_VALUE||!Click(TEXT("shipyard:confirm"))||Json(S0.Data())!=Json(Before)||B(Status(),"active"))return Fail(TEXT("dispatch refusal charges nothing and keeps spare ship free"));
        CloseLock();if(!Click(TEXT("shipyard:confirm"))||!B(Status(),"active")||I(S0.Data(),"credits")!=I(Before,"credits")-150)return Fail(TEXT("same visible retry dispatches one ship for 150"));
        const auto Once=Json(S0.Data());Click(TEXT("shipyard:confirm"));
        if(Json(S0.Data())!=Once||WFEconomy::Units(M(S0.Data(),"economy"))!=1||B(S0.VesselQuote(Target),"ok"))return Fail(TEXT("repeat input leaves assigned ship and player cargo unchanged"));
        Control();if(!G.Travel()||!Until([&](){return S0.Dock()==TEXT("relay");})||I(Status(),"remaining")!=1)return Fail(TEXT("actual first player arrival advances NPC job once"));
        if(!G.ChooseDestination(TEXT("haven"))||!G.Travel()||!Until([&](){return G.Flight.State.StellarTransfer.IsValid();}))return Fail(TEXT("return begins through original navigation"));
        G.Stop();G.Pause();if(!G.PrepareExit()||I(Status(),"remaining")!=1)return Fail(TEXT("mid-return process exit does not invent a completed arrival"));
        Recovery=Handoff=true;return End(true);
    }
    if(Stage==4){
        CloseLock();const int Cash=I(S0.Data(),"credits"),Rows=A(M(S0.Data(),"economy"),"ledger").Num();
        if(!Click(TEXT("shipyard:confirm"))||I(S0.Data(),"credits")!=Cash+650||B(Status(),"active")||A(M(S0.Data(),"economy"),"ledger").Num()!=Rows+1)return Fail(TEXT("same retry pays 650 once and releases ship in one commit"));
        const auto Once=Json(S0.Data());Click(TEXT("shipyard:confirm"));if(Json(S0.Data())!=Once||WFEconomy::Units(M(S0.Data(),"economy"))!=1)return Fail(TEXT("second click cannot pay again or alter player consignment"));
        if(!Click(TEXT("ledger"))||I(M(WFBusiness::Summary(S0.Data()),"ongoing"),"haulNet")!=500)return Fail(TEXT("ordinary ledger includes 500 NPC net income"));
        if(!Click(TEXT("展开历史流水")))return Fail(TEXT("NPC payment rows expand in existing ledger"));
        Recovery=true;Capture(TEXT("haul-settled-ledger"),5);return {};
    }
    if(Stage==6){if(!G.PrepareExit())return Fail(TEXT("settled haul saves for restart without auto-renewal"));return End(true);}
    if(Stage==1||Stage==3||Stage==5){
        if(++Warm<60)return {};
        if(!Pending){if(!B(HUD->AuditLayout(),"passed"))return Fail(TEXT("NPC fleet and ledger fit viewport"));
            Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(S0.Data())},{"scene",G.LocalSceneContext()}})).Data);
            ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<180)return {};return Fail(TEXT("haul screenshot completes"));}++Stage;Warm=0;Pending=false;
    }
    return {};
}
