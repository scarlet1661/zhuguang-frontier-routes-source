// Explicit synthetic audit only. Uses ordinary navigation, market, cargo and saving.
Map Outer425(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot){
    auto& G=*R.Game;auto& S0=G.Session;auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Stage=0,Warm=0;static bool Pending=false,Recovery=false,Handoff=false,FixedCamera=false;
    static Map Loaded;static List Images;static FString Name;static HANDLE Lock=INVALID_HANDLE_VALUE;
    auto Click=[&](const TCHAR* Id){return HUD->ClickAuditButton(Id);};
    auto Control=[&](){Pilot.SetActorTickEnabled(true);Pilot.Camera->bUsePawnControlRotation=true;Pilot.SetExternal(true);G.SetPresentationView(true,false);G.ClosePanel();R.RefreshInput();};
    auto Until=[&](TFunctionRef<bool()> Reached){
        for(int J=0;J<32000&&!Reached()&&!G.Flight.SaveFailed;++J){
            R.Simulate(.05f);const auto Encounter=WFSecurity::Phase(S0.Data());
            if(Encounter==TEXT("decision"))R.Execute(TEXT("encounter:escape"));
            if(Encounter==TEXT("await")){R.Execute(TEXT("travel"));if(WFSecurity::Phase(S0.Data())==TEXT("await"))R.Execute(TEXT("travel"));}
        }return Reached()&&!G.Flight.SaveFailed;
    };
    auto Contact=[&](){
        if(!B(R.Stations->AuditOuterPort(S0.Dock()),"ready")||!B(R.Stations->AuditStellarContext(),"passed"))return false;
        if(!Until([&](){return R.Ship->BoardingReady();}))return false;
        FHitResult Hit;FCollisionQueryParams Query(SCENE_QUERY_STAT(Outer425Floor),false,&Pilot);
        const bool Floor=R.GetWorld()->LineTraceSingleByChannel(Hit,FVector(1200,4000,50),FVector(1200,4000,-300),ECC_Visibility,Query);
        return Floor&&Hit.GetActor()==R.Stations&&Hit.ImpactPoint.Z>=-185&&Hit.ImpactPoint.Z<=-165;
    };
    auto Flight=[&](const TCHAR* Target){Control();return G.Travel()&&Until([&](){return !S0.Dock().IsEmpty();})&&S0.Dock()==Target;};
    auto Capture=[&](const TCHAR* Label,int Next,bool Outside){
        Name=Label;Stage=Next;Warm=0;FixedCamera=Outside;Pending=false;
        if(Outside){Control();Pilot.SetActorTickEnabled(false);Pilot.Camera->bUsePawnControlRotation=false;
            const FVector Eye(-9000,-11500,6500),Target(0,3500,1500);
            Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);}
    };
    auto End=[&](bool OK){if(Lock!=INVALID_HANDLE_VALUE){CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;}Control();
        return Make({{"passed",OK},{"normalEntry",ActionsDone},{"samples",Images},{"loadedState",Loaded},{"finalState",Clone(S0.Data())},
            {"transactionRecovery",Recovery},{"flightHandoff",Handoff},{"simulationAccelerated",true},{"manualHelmTest",false},{"walkingTest",false}});};
    auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
    if(!ActionsDone){
        Loaded=Clone(S0.Data());if(!Click(TEXT("title:resume")))return Fail(TEXT("ordinary title resumes independent outer-region campaign"));ActionsDone=true;Control();
        if(Phase==126){if(S0.Dock()!=TEXT("")||S(S0.Data(),"order_key")!=TEXT("belt_supply")||!G.Travel())return Fail(TEXT("same loaded regional supply voyage resumes in separate process"));Stage=10;return {};}
        if(S0.Dock()!=TEXT("haven")||!Press(Pilot,EKeys::F2)||!Click(TEXT("orders"))||!Click(TEXT("order:outer_supply"))||!Click(TEXT("act:accept"))||!Click(TEXT("act:load")))return Fail(TEXT("new regional freight selectable through current F2 buttons"));
        if(!Until([&](){return !G.Cargo.Busy();})||!Flight(TEXT("outer_hub"))||!Contact())return Fail(TEXT("real swept navigation reaches supply station pad"));
        if(!Press(Pilot,EKeys::F3)||!Click(TEXT("act:deliver"))||!Until([&](){return !G.Cargo.Busy();})||!Press(Pilot,EKeys::F2)||!Click(TEXT("market")))return Fail(TEXT("new station delivery and trading workbench"));
        Capture(TEXT("outer-hub-trade"),1,false);return {};
    }
    if(Stage==2){
        Control();if(!G.Act(TEXT("next"))||!G.SelectOrder(TEXT("belt_supply"))||!G.Act(TEXT("accept"))||!G.Act(TEXT("load"))||!Until([&](){return !G.Cargo.Busy();})||!G.Travel())return Fail(TEXT("mining supply leaves new hub"));
        for(int J=0;J<60;++J)R.Simulate(.05f);
        G.Stop();if(!G.Travel())return Fail(TEXT("manual stop and navigation takeover preserve new route"));
        G.Pause();const auto Held=Json(S0.Data());R.Simulate(.1f);if(Json(S0.Data())!=Held)return Fail(TEXT("pause retains regional freight"));G.Resume();Handoff=true;
        if(!G.PrepareExit())return Fail(TEXT("persist region voyage for separate process"));return End(true);
    }
    if(Stage==10){
        if(!Until([&](){return !S0.Dock().IsEmpty();})||S0.Dock()!=TEXT("belt_mine")||!Contact())return Fail(TEXT("mining site context pad and boarding apparatus"));
        Control();if(!G.Act(TEXT("deliver"))||!Until([&](){return !G.Cargo.Busy();}))return Fail(TEXT("supply enters mine warehouse"));
        Capture(TEXT("belt-mine-arrival"),11,true);return {};
    }
    if(Stage==12){
        Control();if(!G.ChooseDestination(TEXT("silent_relay"))||!Flight(TEXT("silent_relay"))||!Contact())return Fail(TEXT("freely chosen abandoned relay reached with physical pad"));
        Capture(TEXT("silent-relay-arrival"),13,true);return {};
    }
    if(Stage==14){
        Control();if(!G.SelectOrder(TEXT("relay_recovery"))||!G.Act(TEXT("accept"))||!G.Act(TEXT("load"))||!Until([&](){return !G.Cargo.Busy();})||!Flight(TEXT("outer_hub")))return Fail(TEXT("recovered equipment returns from abandoned relay"));
        if(!Press(Pilot,EKeys::F3)||!G.CheckpointNavigation())return Fail(TEXT("arrival delivery action exposed"));
        const auto Before=Json(S0.Data());Lock=CreateFileW(*(R.Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
        if(Lock==INVALID_HANDLE_VALUE||!Click(TEXT("act:deliver"))||Json(S0.Data())!=Before||G.Cargo.Busy())return Fail(TEXT("save failure leaves recovered equipment and reward untouched"));
        Capture(TEXT("recovery-save-failed"),15,false);return {};
    }
    if(Stage==16){
        CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;const int Money=I(S0.Data(),"credits"),Pay=I(WFEconomy::Invoice(S0.Data()),"net");
        if(!Click(TEXT("act:deliver"))||I(S0.Data(),"credits")!=Money+Pay||G.Act(TEXT("deliver"))||!Until([&](){return !G.Cargo.Busy();})||!G.PrepareExit())return Fail(TEXT("retry pays once and unloads recovery container"));
        Recovery=Handoff=true;return End(true);
    }
    if(Stage==1||Stage==11||Stage==13||Stage==15){
        if(++Warm<45)return {};
        if(!Pending){
            if(!B(HUD->AuditLayout(),"passed"))return Fail(TEXT("viewport layout bounds"));
            Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(S0.Data())},{"context",R.Stations->AuditStellarContext()},{"fixedObserver",FixedCamera}})).Data);
            ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<220)return {};return Fail(TEXT("screenshot completion"));}
        Pending=false;Warm=0;Stage++;return {};
    }
    return {};
}
