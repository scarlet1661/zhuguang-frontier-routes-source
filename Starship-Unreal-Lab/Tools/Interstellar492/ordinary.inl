// One existing synthetic campaign, normal Slate controls, three client processes.
Map Interstellar492(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot){
    auto& G=*R.Game;auto& S0=G.Session;auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Stage=0,Warm=0;static bool Pending=false,Recovery=false,Handoff=false;
    static Map Loaded,Before;static List Images;static FString Name;static HANDLE Lock=INVALID_HANDLE_VALUE;
    auto Click=[&](const FString& Id){return HUD->ClickAuditButton(Id);};
    auto Control=[&](){Pilot.SetActorTickEnabled(true);Pilot.Camera->bUsePawnControlRotation=true;Pilot.SetExternal(true);G.SetPresentationView(true,false);G.ClosePanel();HUD->WorkbenchKey(EKeys::F1);R.RefreshInput();};
    auto Until=[&](TFunctionRef<bool()> Reached){for(int J=0;J<32000&&!Reached()&&!G.Flight.SaveFailed;++J)R.Simulate(.05f);return Reached()&&!G.Flight.SaveFailed;};
    auto Drain=[&](){Control();return Until([&](){return !G.Cargo.Busy();});};
    auto Go=[&](const TCHAR* Port){Control();return G.ChooseDestination(Port)&&G.Travel()&&Until([&](){return S0.Dock()==Port;});};
    auto Page=[&](const TCHAR* Id){Control();return Press(Pilot,EKeys::F2)&&Click(Id);};
    auto Market=[&](const TCHAR* Good){return Page(TEXT("market"))&&Click(FString(TEXT("good:"))+Good);};
    auto Quantity8=[&](){for(int J=0;J<31;++J)Click(TEXT("qty:-"));for(int J=0;J<7;++J)if(!Click(TEXT("qty:+")))return false;return true;};
    auto Capture=[&](const TCHAR* Label,int Next){Name=Label;Stage=Next;Warm=0;Pending=false;};
    auto CloseLock=[&](){if(Lock!=INVALID_HANDLE_VALUE){CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;}};
    auto End=[&](bool OK){CloseLock();return Make({{"passed",OK},{"normalEntry",ActionsDone},{"samples",Images},
        {"loadedState",Loaded},{"finalState",Clone(S0.Data())},{"transactionRecovery",Recovery},{"flightHandoff",Handoff},
        {"simulationAccelerated",true},{"manualHelmTest",false}});};
    auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
    auto Crossing=[&](){WFInterstellar::FPlan P;WFInterstellar::FState S;return G.InterstellarSample(P,S)&&WFInterstellar::Phase(P,S)==WFInterstellar::EPhase::Crossing;};
    if(!ActionsDone){
        Loaded=Clone(S0.Data());if(!Click(TEXT("title:resume")))return Fail(TEXT("normal title resumes independent campaign"));ActionsDone=true;Control();R.Simulate(.02f);
        if(!S0.InterstellarCandidate)return Fail(TEXT("ordinary config enables installed-core corridors"));
        if(Phase==127){
            if(!G.Flight.State.InterstellarTransfer||!G.Travel()||!Until([&](){return S0.Dock()==TEXT("silent_relay");})||!Go(TEXT("relay")))return Fail(TEXT("reopened return carries purchased cargo into home system"));
            if(!Market(TEXT("parts"))||!Quantity8()||!Click(TEXT("trade:parts:sell"))||!Click(TEXT("trade:confirm"))||!Drain())return Fail(TEXT("existing market sells returned industrial parts and unloads"));
            if(!Page(TEXT("ledger"))||WFEconomy::Units(M(S0.Data(),"economy"))!=0)return Fail(TEXT("roundtrip ends empty with real ledger"));
            Recovery=Handoff=true;Capture(TEXT("returned-ledger"),19);return {};
        }
        if(Phase==126){
            if(!G.Flight.State.InterstellarTransfer||!G.Travel()||!Crossing())return Fail(TEXT("reopened outbound requires C and retains crossing phase"));
            Recovery=Handoff=true;Capture(TEXT("interstellar-quantum"),11);return {};
        }
        if(S0.Dock()!=TEXT("haven")||WFManufacturing::OwnedJump(M(S0.Data(),"economy"))||!Page(TEXT("factory"))||!Click(TEXT("factory:product:jump"))||!Click(TEXT("module:quote")))return Fail(TEXT("earned parts open real jump-core quote"));
        Before=Clone(S0.Data());if(!Click(TEXT("module:cancel"))||Json(S0.Data())!=Json(Before)||!Click(TEXT("module:quote")))return Fail(TEXT("core quote cancellation never spends materials"));
        Capture(TEXT("jump-core-quote"),1);return {};
    }
    R.Simulate(FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f));R.RefreshInput();
    if(Stage==2){
        if(!G.CheckpointNavigation())return Fail(TEXT("stable pre-manufacture checkpoint"));Before=Clone(S0.Data());
        Lock=CreateFileW(*(R.Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
        if(Lock==INVALID_HANDLE_VALUE||!Click(TEXT("module:confirm"))||Json(S0.Data())!=Json(Before)||G.Cargo.Busy())return Fail(TEXT("core refusal preserves materials cash and job"));
        Capture(TEXT("jump-core-save-failed"),3);return {};
    }
    if(Stage==4){
        CloseLock();const int Wallet=I(S0.Data(),"credits");
        if(!Click(TEXT("module:confirm"))||I(S0.Data(),"credits")!=Wallet-600||!WFManufacturing::Occupied(M(S0.Data(),"economy")))return Fail(TEXT("same-button core retry submits once"));
        const auto Once=Json(S0.Data());Click(TEXT("module:confirm"));if(Json(S0.Data())!=Once||!Drain()||!Go(TEXT("relay"))||!Go(TEXT("haven")))return Fail(TEXT("two real arrivals finish the core job without duplicate confirmation"));
        if(!Page(TEXT("factory"))||!Click(TEXT("factory:product:jump"))||!Click(TEXT("module:install"))||!WFManufacturing::OwnedJump(M(S0.Data(),"economy")))return Fail(TEXT("factory installs completed core on this ship"));
        const auto Fitted=Json(S0.Data());Click(TEXT("module:install"));if(Json(S0.Data())!=Fitted)return Fail(TEXT("repeat install cannot charge or fit twice"));
        Recovery=true;Capture(TEXT("jump-core-installed"),5);return {};
    }
    if(Stage==6){
        if(!Go(TEXT("meadow"))||!Market(TEXT("food"))||!Quantity8()||!Click(TEXT("trade:food:buy"))||!Click(TEXT("trade:confirm"))||!Drain()||!Go(TEXT("silent_relay")))return Fail(TEXT("real food procurement and transport reach restored relay"));
        Control();if(!Click(TEXT("services:show"))||!Click(TEXT("port:industrial_exchange"))||G.Flight.Destination!=TEXT("industrial_exchange"))return Fail(TEXT("normal route controls select foreign corridor"));
        Capture(TEXT("interstellar-route"),7);return {};
    }
    if(Stage==8){
        Control();if(!G.Travel()||!Until(Crossing))return Fail(TEXT("loaded ship enters actual outbound crossing"));
        G.Stop();if(!Crossing()||!G.Flight.Cruise)return Fail(TEXT("X cannot cancel inside corridor"));
        G.Pause();const auto Held=Json(S0.Data());R.Simulate(.1f);if(Json(S0.Data())!=Held||!G.PrepareExit())return Fail(TEXT("crossing pause and durable exit preserve all cargo"));
        Handoff=true;return End(true);
    }
    if(Stage==12){
        if(!Until([&](){return S0.Dock()==TEXT("industrial_exchange");})||!B(R.Stations->AuditStellarContext(),"passed"))return Fail(TEXT("foreign physical approach reaches separate industrial berth"));
        Control();Pilot.SetActorTickEnabled(false);Pilot.Camera->bUsePawnControlRotation=false;
        auto Root=R.Stations->Resolve(TEXT("world/industrial_exchange"));if(!Root)return Fail(TEXT("industrial world root exists"));
        const auto T=Root->GetComponentTransform();const FVector Eye=T.TransformPosition(FVector(-14000,-9000,10500)),Target=T.TransformPosition(FVector(-2000,9000,6500));
        Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);
        Capture(TEXT("industrial-port"),13);return {};
    }
    if(Stage==14){
        if(!Market(TEXT("food"))||!Quantity8()||!Click(TEXT("trade:food:sell")))return Fail(TEXT("foreign food sale uses real trade controls"));
        Capture(TEXT("industrial-trade"),15);return {};
    }
    if(Stage==16){
        if(!G.CheckpointNavigation())return Fail(TEXT("foreign trade checkpoint"));Before=Clone(S0.Data());
        Lock=CreateFileW(*(R.Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
        if(Lock==INVALID_HANDLE_VALUE||!Click(TEXT("trade:confirm"))||Json(S0.Data())!=Json(Before)||G.Cargo.Busy())return Fail(TEXT("foreign trade refusal preserves cargo wallet and stock"));
        CloseLock();if(!Click(TEXT("trade:retry"))||!Click(TEXT("trade:confirm")))return Fail(TEXT("existing re-quote retry completes sale once"));
        const auto Sold=Json(S0.Data());Click(TEXT("trade:confirm"));if(Json(S0.Data())!=Sold||!Drain()||!Market(TEXT("parts"))||!Quantity8()||!Click(TEXT("trade:parts:buy"))||!Click(TEXT("trade:confirm"))||!Drain())return Fail(TEXT("return goods purchased and loaded once"));
        Control();if(!Click(TEXT("services:show"))||!Click(TEXT("port:silent_relay")))return Fail(TEXT("industrial route offers the return corridor"));
        Control();if(!G.Travel()||!Until(Crossing))return Fail(TEXT("real return enters corridor with purchased parts"));
        G.Pause();if(!G.PrepareExit())return Fail(TEXT("return checkpoint saves for another process"));return End(true);
    }
    if(Stage==20){if(!G.PrepareExit())return Fail(TEXT("settled roundtrip checkpoint"));return End(true);}
    if(Stage==1||Stage==3||Stage==5||Stage==7||Stage==11||Stage==13||Stage==15||Stage==19){
        if(++Warm<60)return {};
        if(!Pending){if(!B(HUD->AuditLayout(),"passed"))return Fail(TEXT("actual UI fits current viewport"));
            Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(S0.Data())},{"scene",G.LocalSceneContext()},
                {"quantum",WFFlightSpace::Read(G).Transit.ShowQuantum},{"fixedObserver",Stage==13}})).Data);
            ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<180)return {};return Fail(TEXT("screenshot completion"));}++Stage;Warm=0;Pending=false;
    }
    return {};
}
