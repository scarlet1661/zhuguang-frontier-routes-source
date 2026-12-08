// One earned synthetic campaign, three ordinary-client processes, three captures.
Map Manufacturing448(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot){
    auto& G=*R.Game;auto& S0=G.Session;auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Stage=0,Warm=0,IdleCaptures=-1;static bool Pending=false,Recovery=false,Handoff=false;
    static Map Loaded,Before;static List Images,PreviewChecks;static FString Name;static HANDLE Lock=INVALID_HANDLE_VALUE;
    auto Click=[&](const TCHAR* Id){return HUD->ClickAuditButton(Id);};
    auto Control=[&](){Pilot.SetActorTickEnabled(true);Pilot.Camera->bUsePawnControlRotation=true;Pilot.SetExternal(true);G.SetPresentationView(true,false);G.ClosePanel();R.RefreshInput();};
    auto Until=[&](TFunctionRef<bool()> Reached){for(int J=0;J<32000&&!Reached()&&!G.Flight.SaveFailed;++J){R.Simulate(.05f);
        if(WFSecurity::Phase(S0.Data())==TEXT("decision"))R.Execute(TEXT("encounter:escape"));
        if(WFSecurity::Phase(S0.Data())==TEXT("await")){R.Execute(TEXT("travel"));if(WFSecurity::Phase(S0.Data())==TEXT("await"))R.Execute(TEXT("travel"));}}
        return Reached()&&!G.Flight.SaveFailed;};
    auto Capture=[&](const TCHAR* Label,int Next){Name=Label;Stage=Next;Warm=0;Pending=false;IdleCaptures=-1;};
    auto End=[&](bool OK){if(Lock!=INVALID_HANDLE_VALUE){CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;}Control();
        return Make({{"passed",OK},{"normalEntry",ActionsDone},{"samples",Images},{"loadedState",Loaded},{"finalState",Clone(S0.Data())},
            {"transactionRecovery",Recovery},{"flightHandoff",Handoff},{"previewChecks",PreviewChecks},
            {"simulationAccelerated",true},{"manualHelmTest",false}});};
    auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
    if(!ActionsDone){
        Loaded=Clone(S0.Data());if(!Click(TEXT("title:resume")))return Fail(TEXT("ordinary title resumes manufacturing campaign"));ActionsDone=true;Control();R.Simulate(.02f);
        if(Phase==127){
            if(!WFShipProfile::OwnedCold(M(S0.Data(),"economy"))||WFManufacturing::Occupied(M(S0.Data(),"economy"))||I(WFBusiness::Summary(S0.Data()),"manufacturingCost")!=0)return Fail(TEXT("separate process retains one installed module and no factory duplicate"));
            Recovery=Handoff=true;return End(true);
        }
        if(Phase==126){
            if(!S0.Dock().IsEmpty()||!G.Travel()||!Until([&](){return S0.Dock()==S0.DeliveryPort();})||!G.Act(TEXT("deliver"))||!Until([&](){return !G.Cargo.Busy();}))return Fail(TEXT("checkpoint resumes actual freight and first manufacturing arrival"));
            if(!G.ChooseDestination(TEXT("haven"))||!G.Travel()||!Until([&](){return S0.Dock()==TEXT("haven");}))return Fail(TEXT("return to factory completes second arrival"));
            if(!B(WFManufacturing::Status(S0.Data()),"ready")||!Press(Pilot,EKeys::F2)||!Click(TEXT("factory"))||!Click(TEXT("factory:product:module")))return Fail(TEXT("ordinary factory shows completed module"));
            Recovery=Handoff=true;Capture(TEXT("module-ready"),5);return {};
        }
        if(S0.Dock()!=TEXT("haven")||WFShipProfile::OwnedCold(M(S0.Data(),"economy")))return Fail(TEXT("earned manufacturing seed unchanged"));
        if(!Press(Pilot,EKeys::F2)||!Click(TEXT("factory"))||!Click(TEXT("factory:product:module"))||!Click(TEXT("module:quote")))return Fail(TEXT("existing factory quotes actual module"));
        Before=Clone(S0.Data());
        if(!Click(TEXT("module:cancel"))||Json(S0.Data())!=Json(Before)||!Click(TEXT("module:quote")))return Fail(TEXT("cancel changes no cash materials or job"));
        Capture(TEXT("module-quote"),1);return {};
    }
    R.Simulate(FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f));R.RefreshInput();
    if(Stage==2){
        auto Preview=HUD->AuditManufacturingPreview(true);PreviewChecks.Add(V(Preview).Data);
        if(!B(Preview,"passed"))return Fail(TEXT("real Slate drag and wheel affect only preview"));
        if(!G.CheckpointNavigation())return Fail(TEXT("pre-manufacturing checkpoint"));Before=Clone(S0.Data());
        Lock=CreateFileW(*(R.Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
        if(Lock==INVALID_HANDLE_VALUE||!Click(TEXT("module:confirm"))||Json(S0.Data())!=Json(Before)||G.Cargo.Busy())return Fail(TEXT("write refusal preserves quote cash and materials"));
        Capture(TEXT("module-save-failed"),3);return {};
    }
    if(Stage==4){
        CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;const int Wallet=I(S0.Data(),"credits");
        if(!Click(TEXT("module:confirm"))||I(S0.Data(),"credits")!=Wallet-150||!WFManufacturing::Occupied(M(S0.Data(),"economy"))||!G.Cargo.Busy()||G.Travel())return Fail(TEXT("same-button retry pays once and enqueues actual materials"));
        const auto After=Json(S0.Data());Click(TEXT("module:confirm"));if(Json(S0.Data())!=After)return Fail(TEXT("repeat confirmation cannot duplicate order"));Recovery=true;
        Control();if(!Until([&](){return !G.Cargo.Busy();}))return Fail(TEXT("material unloading finishes"));
        if(S0.Stage()==TEXT("settled")&&!G.Act(TEXT("next")))return Fail(TEXT("previous settled order closes"));
        if(!Press(Pilot,EKeys::F2)||!Click(TEXT("orders"))||!Click(TEXT("order:cold_bulk"))||!Click(TEXT("act:accept"))||!Click(TEXT("act:load")))return Fail(TEXT("real next freight accepted while module is manufacturing"));
        Control();if(!Until([&](){return !G.Cargo.Busy();})||!G.Travel())return Fail(TEXT("real cargo loading and departure"));
        for(int J=0;J<50;++J)R.Simulate(.05f);G.Stop();if(!G.Travel())return Fail(TEXT("navigation takeover retains manufacturing work"));
        G.Pause();const auto Held=Json(S0.Data());R.Simulate(.1f);if(Json(S0.Data())!=Held)return Fail(TEXT("pause preserves freight and module"));G.Resume();
        if(!G.PrepareExit())return Fail(TEXT("independent flight restart checkpoint"));Handoff=true;return End(true);
    }
    if(Stage==6){
        if(!G.CheckpointNavigation())return Fail(TEXT("pre-install checkpoint"));Before=Clone(S0.Data());
        Lock=CreateFileW(*(R.Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
        if(Lock==INVALID_HANDLE_VALUE||!Click(TEXT("module:install"))||Json(S0.Data())!=Json(Before))return Fail(TEXT("install refusal retains factory product"));
        CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;
        if(!Click(TEXT("module:install"))||!WFShipProfile::OwnedCold(M(S0.Data(),"economy"))||I(S0.Data(),"credits")!=I(Before,"credits")||I(M(WFBusiness::Summary(S0.Data()),"ongoing"),"investment")!=472)return Fail(TEXT("factory product becomes one investment with no second cash charge"));
        const auto After=Json(S0.Data());Click(TEXT("module:install"));if(Json(S0.Data())!=After||!Click(TEXT("module:profile")))return Fail(TEXT("installed outlet and repeat input"));
        if(!G.PrepareExit())return Fail(TEXT("installed module saves for fresh process"));return End(true);
    }
    if(Stage==1||Stage==3||Stage==5){
        ++Warm;
        if(Warm==40){auto P=HUD->AuditManufacturingPreview(false);PreviewChecks.Add(V(P).Data);if(!B(P,"passed"))return Fail(TEXT("native model and 4:3 preview are in actual detail region"));IdleCaptures=I(P,"captures");}
        if(Warm<80)return {};
        if(!Pending){auto P=HUD->AuditManufacturingPreview(false);if(I(P,"captures")!=IdleCaptures)return Fail(TEXT("static preview stops GPU capture"));
            if(!B(HUD->AuditLayout(),"passed"))return Fail(TEXT("manufacturing page fits viewport"));
            Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(S0.Data())},{"preview",P}})).Data);
            ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<200)return {};return Fail(TEXT("manufacturing screenshot completed"));}Pending=false;Warm=0;++Stage;
    }
    return {};
}
