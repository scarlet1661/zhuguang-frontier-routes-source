// Only reachable through the explicit synthetic package audit flag.
Map Progression424(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot){
    auto& G=*R.Game;auto& S0=G.Session;auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Stage=0,Warm=0;static bool Pending=false,Recovery=false,Handoff=false;
    static Map Loaded;static List Images;static FString Name;static HANDLE Lock=INVALID_HANDLE_VALUE;
    auto Click=[&](const TCHAR* Id){return HUD->ClickAuditButton(Id);};
    auto Until=[&](TFunctionRef<bool()> Reached){for(int J=0;J<30000&&!Reached()&&!G.Flight.SaveFailed;++J)R.Simulate(.05f);return Reached()&&!G.Flight.SaveFailed;};
    auto End=[&](bool OK){if(Lock!=INVALID_HANDLE_VALUE){CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;}
        return Make({{"passed",OK},{"normalEntry",ActionsDone},{"samples",Images},{"loadedState",Loaded},{"finalState",Clone(S0.Data())},
            {"transactionRecovery",Recovery},{"flightHandoff",Handoff},{"simulationAccelerated",true},{"manualHelmTest",false}});};
    auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
    if(!ActionsDone){
        Loaded=Clone(S0.Data());if(!Click(TEXT("title:resume")))return Fail(TEXT("resume independent ordinary campaign"));
        ActionsDone=true;Pilot.SetExternal(false);Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
        Pilot.ToggleSeat();G.SetPresentationView(false,Pilot.Seated);R.RefreshInput();
        if(!Pilot.Seated)return Fail(TEXT("existing cockpit observer"));
        if(Phase==126){
            if(S(S0.Data(),"order_key")!=TEXT("industrial_bulk")||S0.Dock()!=TEXT("")||I(S0.Data(),"loaded")!=7||!Press(Pilot,EKeys::C))return Fail(TEXT("same loaded freight resumes across processes"));
            Stage=10;return {};
        }
        if(S0.Dock()!=TEXT("haven")||!Press(Pilot,EKeys::F2)||!Click(TEXT("orders"))||!Click(TEXT("order:industrial_bulk"))||I(S0.OrderOffer(TEXT("industrial_bulk")),"shortfall")!=4)return Fail(TEXT("unlocked contract retains existing expansion exit"));
        Name=TEXT("bulk-capacity");Stage=1;return {};
    }
    R.Simulate(0);R.Cabin->Apply(G,0,R.Ship->GetExtension());R.RefreshInput();
    if(Stage==2){
        if(!Click(TEXT("order:refit"))||!Click(TEXT("upgrade:confirm"))||WFEconomy::Capacity(M(S0.Data(),"economy"))!=28||!Click(TEXT("order:return")))return Fail(TEXT("existing expansion and return path"));
        if(!Click(TEXT("act:accept"))||!Click(TEXT("act:load"))||!G.Cargo.Busy()||!Press(Pilot,EKeys::C)||S0.Dock()!=TEXT("haven"))return Fail(TEXT("real order buttons start loading and block premature departure"));
        if(!Until([&](){return !G.Cargo.Busy();}))return Fail(TEXT("expanded freight finishes all existing transfers"));
        int Total=0;for(int J=0;J<5;++J)Total+=G.Cargo.BayUnitsOnBoard(J);
        if(Total!=28||!G.Flight.CanTravel||!Press(Pilot,EKeys::F3))return Fail(TEXT("twenty-eight units in real cargo manifest"));
        Name=TEXT("bulk-loaded");Stage=3;Warm=0;return {};
    }
    if(Stage==4){
        if(!Press(Pilot,EKeys::C)||!S0.Dock().IsEmpty())return Fail(TEXT("start signed freight from ordinary workbench"));
        for(int J=0;J<20;++J)R.Simulate(.05f);
        if(!Press(Pilot,EKeys::X)||!Press(Pilot,EKeys::C))return Fail(TEXT("existing manual-navigation handoff"));
        G.Pause();const auto Held=Json(S0.Data());R.Simulate(.1f);if(Json(S0.Data())!=Held)return Fail(TEXT("pause preserves loaded freight"));G.Resume();Handoff=true;
        if(!G.PrepareExit())return Fail(TEXT("persist loaded voyage for second process"));return End(true);
    }
    if(Stage==10){
        if(!Until([&](){return !S0.Dock().IsEmpty();})||S0.Dock()!=TEXT("relay"))return Fail(TEXT("same freight reaches contracted destination"));
        if(!Press(Pilot,EKeys::F3)||!G.CheckpointNavigation())return Fail(TEXT("arrived workbench and checkpoint"));
        const auto Before=Json(S0.Data());
        Lock=CreateFileW(*(R.Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
        if(Lock==INVALID_HANDLE_VALUE||!Click(TEXT("act:deliver"))||Json(S0.Data())!=Before||G.Cargo.Busy())return Fail(TEXT("failed delivery leaves money and 28-unit cargo unchanged"));
        Name=TEXT("bulk-delivery-failed");Stage=11;Warm=0;return {};
    }
    if(Stage==12){
        CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;const int Money=I(S0.Data(),"credits");
        if(!Click(TEXT("act:deliver"))||I(S0.Data(),"credits")!=Money+2667||S0.Stage()!=TEXT("settled")||G.Act(TEXT("deliver")))return Fail(TEXT("original delivery retries once at locked invoice"));
        if(!Until([&](){return !G.Cargo.Busy();})||G.Cargo.ReceivedThisBatch()!=28||!G.PrepareExit())return Fail(TEXT("all expanded cargo reaches warehouse once"));
        Recovery=Handoff=true;return End(true);
    }
    if(Stage==1||Stage==3||Stage==11){
        if(++Warm<25)return {};
        if(!Pending){
            if(!B(HUD->AuditLayout(),"passed"))return Fail(TEXT("current viewport layout bounds"));
            Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(S0.Data())},{"ui",HUD->AuditRepair()}})).Data);
            ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<220)return {};return Fail(TEXT("ordinary screenshot completion"));}
        Pending=false;Warm=0;Stage++;return {};
    }
    return {};
}
