// Fixed synthetic profile, ordinary Shipping executable; no OS input or windows.
Map Defense405(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot){
    auto& G=*R.Game;auto& S0=G.Session;auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Stage=0,Warm=0,Settle=0;static bool Pending=false,Recovery=false,Handoff=false,Effective=false;
    static Map Loaded;static List Images;static FString Name;static HANDLE Lock=INVALID_HANDLE_VALUE;
    auto End=[&](bool OK){if(Lock!=INVALID_HANDLE_VALUE){CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;}
        return Make({{"passed",OK},{"normalEntry",ActionsDone},{"samples",Images},{"loadedState",Loaded},{"finalState",Clone(S0.Data())},
            {"transactionRecovery",Recovery},{"flightHandoff",Handoff},{"effectiveDefense",Effective},{"manualHelmTest",false}});};
    auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
    if(!ActionsDone){
        Loaded=Clone(S0.Data());if(!HUD->ClickAuditButton(TEXT("title:resume")))return Fail(TEXT("ordinary resume into synthetic signed pursuit"));
        ActionsDone=true;Pilot.SetExternal(true);G.SetPresentationView(true,false);G.Feet=FVector3f(1.3,.08,1.4);
        if(Phase==126){
            WFFreightPursuit::FState P;
            if(!G.PursuitSample(P)||P.Run.Gun.Fired!=1||P.Run.Gun.Rounds.IsEmpty()||!P.DefenseReady)return Fail(TEXT("second process keeps spent shot and airborne projectile"));
            Stage=10;
        }
        return {};
    }
    if(Stage==0&&Settle++<60){R.Simulate(1.f/30.f);return {};}
    if(Stage==3||Stage==10||Stage==12||Stage==13)R.Simulate(1.f/30.f);else R.Simulate(0);
    R.Cabin->Apply(G,0,R.Ship->GetExtension());R.RefreshInput();Pilot.UpdateOrbit(0,true);
    WFFreightPursuit::FState P;G.PursuitSample(P);
    if(Stage!=1&&G.Flight.SaveFailed)return Fail(TEXT("unexpected defense checkpoint failure"));
    if(Stage==0){
        if(!G.CheckpointNavigation())return Fail(TEXT("save preceding command"));
        const auto Before=Json(S0.Data());
        Lock=CreateFileW(*(R.Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
        if(Lock==INVALID_HANDLE_VALUE)return Fail(TEXT("synthetic refusal lock"));
        if(!HUD->ClickAuditButton(TEXT("encounter:defend"))||!G.Flight.SaveFailed||Json(S0.Data())!=Before)return Fail(TEXT("refused explicit defense has no state effect"));
        Name=TEXT("defense-save-failed");Stage=1;Warm=0;return {};
    }
    if(Stage==2){
        if(++Warm<18)return {};
        if(!HUD->ClickAuditButton(TEXT("encounter:defend"))||!G.PursuitSample(P)||!P.Run.Gun.Authorized)return Fail(TEXT("ordinary self defense button commits permission"));
        // Existing orbit control, looking aft across the gun toward the raider.
        Pilot.ApplyLookDelta(PI/.025f,-8.f,true);Pilot.UpdateOrbit(0,true);Stage=3;return {};
    }
    if(Stage==3){
        if(P.Run.Gun.Fired==0){if(P.Elapsed>60)return Fail(TEXT("bounded aim reaches a real shot"));return {};}
        if(P.Run.Gun.Fired!=1||P.Run.Gun.Rounds.IsEmpty()||!R.PracticeGun.IsValid()||R.PracticeGun->IsHidden())return Fail(TEXT("persisted outgoing shot has a visible existing turret"));
        Name=TEXT("defense-first-shot");Stage=4;Warm=0;return {};
    }
    if(Stage==10){
        Effective|=P.Run.Gun.Breaks>0;
        if(P.Run.Gun.Fired>3)return Fail(TEXT("one request never exceeds three shots"));
        if(WFSecurity::Phase(S0.Data())!=TEXT("await"))return {};
        if(!Effective||P.Run.Gun.Fired!=3||P.Run.Gun.Authorized||P.Elapsed<=6)return Fail(TEXT("physical evasion precedes real escape endpoint"));
        Pilot.SetExternal(false);Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
        Pilot.ToggleSeat();G.SetPresentationView(false,Pilot.Seated);if(!Pilot.Seated)return Fail(TEXT("normal cockpit observer"));
        Name=TEXT("defense-safe");Stage=11;Warm=0;return {};
    }
    if(Stage==12){
        if(S0.Dock().IsEmpty())return {};
        if(S0.Dock()!=TEXT("relay")||!G.Act(TEXT("deliver")))return Fail(TEXT("same freight delivered at original port"));Stage=13;return {};
    }
    if(Stage==13){
        if(G.Cargo.Busy())return {};
        if(S0.Stage()!=TEXT("settled")||I(S0.Data(),"credits")!=2090||G.Act(TEXT("deliver"))||!G.PrepareExit())return Fail(TEXT("one settlement after self defense and restart"));
        return End(true);
    }
    if(Stage==1||Stage==4||Stage==11){
        if(++Warm<20)return {};
        if(!Pending){Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(S0.Data())},{"gun",WFFreightPursuit::Record(P)}})).Data);
            ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<200)return {};return Fail(TEXT("defense capture completion"));}
        Pending=false;Warm=0;
        if(Stage==1){
            CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;
            if(!Press(Pilot,EKeys::C)||G.Flight.SaveFailed||!G.PursuitSample(P)||P.Run.Gun.Authorized||P.Run.Gun.Fired!=0)return Fail(TEXT("retry cannot secretly execute refused defense"));
            Recovery=true;Stage=2;return {};
        }
        if(Stage==4){
            if(!Press(Pilot,EKeys::X)||!G.PursuitSample(P)||P.Auto||!Press(Pilot,EKeys::C)||!G.PursuitSample(P)||!P.Auto)return Fail(TEXT("manual and navigation keep projectile state"));
            G.Pause();const auto Held=Json(S0.Data());R.Simulate(.1f);
            if(Json(S0.Data())!=Held||G.RequestPursuitDefense(false))return Fail(TEXT("pause freezes defense and rejects commands"));G.Resume();
            Handoff=true;if(!G.PrepareExit())return Fail(TEXT("save airborne round for second process"));return End(true);
        }
        if(!Press(Pilot,EKeys::C)||WFSecurity::Phase(S0.Data())!=TEXT("resolved"))return Fail(TEXT("normal input resumes original route"));
        Handoff=true;Stage=12;return {};
    }
    return {};
}
