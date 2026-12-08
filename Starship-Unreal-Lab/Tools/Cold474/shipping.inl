// Ordinary client, synthetic campaign only. Three views, one voyage, two reopens.
Map Cold474(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot){
    auto& G=*R.Game;auto& Session=G.Session;
    auto* PC=Cast<APlayerController>(Pilot.Controller);auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
    if(!HUD)return {};
    static int Stage=0,Warm=0,Ticks=0;static bool Pending=false,Handoff=false,Recovery=false;
    static Map Loaded;static List Images;static FString Name;static double Peak=4;
    static HANDLE Lock=INVALID_HANDLE_VALUE;
    auto Click=[&](const TCHAR* Id){return HUD->ClickAuditButton(Id);};
    auto Sync=[&](){const auto Feet=Pilot.GetActorLocation()-FVector(0,0,92);G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;G.SetPresentationView(Pilot.External,Pilot.Seated);};
    auto End=[&](bool Ok){if(Lock!=INVALID_HANDLE_VALUE){CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;}
        return Make({{"passed",Ok},{"normalEntry",ActionsDone},{"flightHandoff",Handoff},{"transactionRecovery",Recovery},
            {"crossProcessFreight",Ok&&Phase>=126},{"samples",Images},{"loadedState",Loaded},{"finalState",Clone(Session.Data())},
            {"peakTemperatureC",Peak},{"simulationAccelerated",true},{"captureTimeHeld",true},{"manualHelmTest",false}});};
    auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
    auto Sample=[&](WFSmoothFlight::EMode Mode){WFTransit::FPlan P;WFTransit::FState S0;
        return G.StellarSample(P,S0)&&S0.Smooth&&S0.Smooth->Mode==Mode;};
    auto Advance=[&](TFunctionRef<bool()> Reached){
        for(int J=0;J<50&&!Reached()&&!G.Flight.SaveFailed&&Ticks<60000;++J){R.Simulate(.02f);++Ticks;Peak=FMath::Max(Peak,N(M(Session.Data(),"voyage"),"temperature"));}
        return Reached();
    };
    auto Capture=[&](const TCHAR* Label,int Next){Name=Label;Stage=Next;Warm=0;Pending=false;};
    auto Seat=[&](){
        G.ClosePanel();Pilot.SetExternal(false);Pilot.SetActorTickEnabled(true);
        Pilot.SetActorLocation(R.VesselPlayerRoot->GetComponentTransform().TransformPosition(FVector(830,-72,100))+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
        Pilot.Camera->bUsePawnControlRotation=true;const auto Rot=(Pilot.VesselSeatAim()-Pilot.Camera->GetComponentLocation()).Rotation();
        PC->SetControlRotation(Rot);Pilot.Camera->SetWorldRotation(Rot);Sync();R.RefreshInput();
        if(R.InteractionTarget()!=TEXT("seat"))return false;R.Interact();PC->SetControlRotation(FRotator::ZeroRotator);Sync();R.RefreshInput();
        return Pilot.Seated&&!Pilot.External;
    };
    if(!ActionsDone){
        Loaded=Clone(Session.Data());if(!Click(TEXT("title:resume")))return Fail(TEXT("ordinary title opens the independent cold campaign"));ActionsDone=true;
        G.ClosePanel();Pilot.SetExternal(true);Pilot.SetActorTickEnabled(true);Sync();R.RefreshInput();Press(Pilot,EKeys::F1);R.Simulate(.02f);
        if(!R.VesselBinding||!R.VesselBinding->IsC03())return Fail(TEXT("ordinary cooked C03 binding loads"));
        if(Phase==127){
            Handoff=Recovery=true;
            const auto D=Session.Data();
            if(Session.Dock()!=TEXT("relay")||Session.Stage()!=TEXT("settled")||I(D,"credits")!=2857||WFView::CargoOnboard(G)!=0||!WFCold::Broken(D)||WFCold::DriveSpeedScale(D)!=.75)
                return Fail(TEXT("new process retains settled full-quality cargo, credits and unrepaired derating"));
            const auto Before=Json(D);G.Act(TEXT("deliver"));if(Json(Session.Data())!=Before)return Fail(TEXT("reopened delivery cannot pay twice"));
            return End(true);
        }
        if(!Seat())return Fail(TEXT("actual seat interaction enters C03 cockpit"));
        if(Phase==125){
            if(Session.Dock()!=TEXT("haven")||I(Session.Data(),"loaded")!=3||!Press(Pilot,EKeys::C))return Fail(TEXT("loaded cold contract departs with existing C action"));
            Stage=10;
        }else{
            if(!Session.Dock().IsEmpty()||!WFCold::Broken(Session.Data())||!Press(Pilot,EKeys::C))return Fail(TEXT("fresh process resumes limited navigation with C"));
            Stage=30;Handoff=true;
        }
        return {};
    }
    Sync();R.Simulate(0);R.Cabin->Apply(G,0,R.VesselBoardingExtension());R.RefreshInput();
    if(G.Flight.SaveFailed||Ticks>=60000)return Fail(TEXT("real-world navigation completes without storage failure or prolonged blockage"));
    if(Stage==10){
        const bool Ready=Advance([&](){WFTransit::FPlan P;WFTransit::FState S0;
            return WFCold::Broken(Session.Data())&&G.StellarSample(P,S0)&&S0.Smooth&&S0.Smooth->Mode==WFSmoothFlight::EMode::Auto&&
                S0.Elapsed>P.EscapeSeconds+P.Route.Duration()+.1&&S0.Smooth->RouteRate==.75;});
        if(!Ready)return {};
        const auto View=WFUI225::Read(G);WFTransit::FPlan P;WFTransit::FState S0;G.StellarSample(P,S0);
        const auto Position=S0.Smooth->Position;const double Elapsed=S0.Elapsed;
        if(View.Limit!=135||!WFCold::Standby(Session.Data())||N(M(Session.Data(),"voyage"),"quality")!=100)return Fail(TEXT("standby protects cargo and exposes the real reduced limit"));
        R.Simulate(.02f);G.StellarSample(P,S0);
        if(FMath::Abs(S0.Elapsed-Elapsed-.015)>.00001||(S0.Smooth->Position-Position).Size()<.001||FMath::Abs(G.Flight.Speed-S0.Speed)>.01)
            return Fail(TEXT("actual ordinary route position and displayed speed follow 75 percent clock"));
        Capture(TEXT("limited-conventional-auto"),11);return {};
    }
    if(Stage==12){if(!Press(Pilot,EKeys::X))return Fail(TEXT("X reaches existing brake action"));Stage=20;return {};}
    if(Stage==20){if(!Advance([&](){return Sample(WFSmoothFlight::EMode::Manual);}))return {};
        if(G.Flight.Speed>.01)return Fail(TEXT("braking reaches stationary manual control"));
        const auto Position=G.NavigationPosition();if(!Press(Pilot,EKeys::C)||(G.NavigationPosition()-Position).Size()>.01)return Fail(TEXT("C rejoins without position jump"));Stage=24;return {};
    }
    if(Stage==24){if(!Advance([&](){return Sample(WFSmoothFlight::EMode::Auto);}))return {};
        G.Pause();const auto Held=Json(Session.Data());const auto Position=G.NavigationPosition();R.Simulate(.1f);
        if(Json(Session.Data())!=Held||(G.NavigationPosition()-Position).Size()>.001)return Fail(TEXT("pause retains cold state and route position"));G.Resume();Handoff=true;
        if(G.Flight.PropulsionLimit!=135)return Fail(TEXT("resumed navigation retains derating"));
        Capture(TEXT("manual-then-auto-resumed"),25);return {};
    }
    if(Stage==26){if(!G.PrepareExit())return Fail(TEXT("actual underway save completes"));return End(true);}
    if(Stage==30){if(!Advance([&](){return Session.Dock()==TEXT("relay");}))return {};
        if(!Advance([&](){return R.VesselBoardingReady();}))return {};
        if(N(M(Session.Data(),"voyage"),"quality")!=100||Peak>6.000001||I(Session.Data(),"credits")!=1027)return Fail(TEXT("world collision and approach deliver intact cold cargo"));
        G.ClosePanel();Press(Pilot,EKeys::F1);R.RefreshInput();const auto Before=Json(Session.Data());
        Lock=CreateFileW(*(R.Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
        if(Lock==INVALID_HANDLE_VALUE||!Click(TEXT("helm:deliver"))||Json(Session.Data())!=Before||G.Cargo.Busy())return Fail(TEXT("delivery write denial preserves credits, cargo and unload queue"));
        CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;
        if(!Click(TEXT("helm:deliver"))||Session.Stage()!=TEXT("settled")||I(Session.Data(),"credits")!=2857)return Fail(TEXT("same delivery button retries exactly one full-quality settlement"));
        const auto After=Json(Session.Data());Click(TEXT("helm:deliver"));if(Json(Session.Data())!=After)return Fail(TEXT("stale delivery click cannot repeat settlement"));
        Recovery=true;Stage=42;return {};
    }
    if(Stage==42){if(!Advance([&](){return !G.Cargo.Busy();}))return {};
        if(WFView::CargoOnboard(G)!=0||!WFCold::Broken(Session.Data())||WFCold::DriveSpeedScale(Session.Data())!=.75)return Fail(TEXT("actual C03 unload leaves persistent cooling fault"));
        G.ClosePanel();if(!Press(Pilot,EKeys::F2)||!Click(TEXT("ledger")))return Fail(TEXT("actual F2 ledger opens settlement"));
        Capture(TEXT("arrival-settlement"),43);return {};
    }
    if(Stage==44){if(!G.PrepareExit())return Fail(TEXT("settled checkpoint saves for second independent reopen"));return End(true);}
    if(Stage==11||Stage==25||Stage==43){
        if(++Warm<50)return {};
        if(!Pending){const auto View=WFUI225::Read(G);
            Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(Session.Data())},{"panel",G.Panel},{"seated",Pilot.Seated},{"external",Pilot.External},
                {"mode",View.Mode},{"speed",View.Speed},{"limit",View.Limit},{"cooling",View.Cooling},{"temperatureC",View.Temperature}})).Data);
            ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<200)return {};return Fail(TEXT("planned representative screenshot completes"));}
        Pending=false;Warm=0;++Stage;
    }
    return {};
}
