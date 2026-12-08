// Same ordinary client: explicit synthetic profile, internal input, no OS input.
Map Vessel464(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot){
    auto& G=*R.Game;auto& S0=G.Session;
    auto* PC=Cast<APlayerController>(Pilot.Controller);auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
    if(!HUD)return {};
    static int Stage=0,Warm=0;static bool Pending=false,Recovery=false,Handoff=false;
    static Map Loaded;static List Images;static FString Name;static HANDLE Lock=INVALID_HANDLE_VALUE;
    auto Click=[&](const FString& Id){return HUD->ClickAuditButton(Id);};
    auto SyncView=[&](){const auto Feet=Pilot.GetActorLocation()-FVector(0,0,92);G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;G.SetPresentationView(Pilot.External,Pilot.Seated);};
    auto Control=[&](){G.ClosePanel();Pilot.SetActorTickEnabled(true);Pilot.SetExternal(true);SyncView();R.RefreshInput();Press(Pilot,EKeys::F1);};
    auto End=[&](bool OK){if(Lock!=INVALID_HANDLE_VALUE){CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;}
        return Make({{"passed",OK},{"normalEntry",ActionsDone},{"samples",Images},{"loadedState",Loaded},{"finalState",Clone(S0.Data())},
            {"transactionRecovery",Recovery},{"flightHandoff",Handoff},{"crossProcessFreight",OK&&Phase>=126},
            {"simulationAccelerated",true},{"manualHelmTest",false},{"cameraPlacement","Authored local observation points; actual E and Slate actions."}});};
    auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
    auto Until=[&](TFunctionRef<bool()> Reached){for(int J=0;J<24000&&!Reached()&&!G.Flight.SaveFailed;++J)R.Simulate(.05f);return Reached()&&!G.Flight.SaveFailed;};
    auto Capture=[&](const TCHAR* Label,int Next){Name=Label;Stage=Next;Warm=0;Pending=false;};
    auto Aim=[&](FVector LocalFeet,FVector WorldTarget){G.ClosePanel();Pilot.SetExternal(false);G.External=false;
        Pilot.SetActorLocation(R.VesselPlayerRoot->GetComponentTransform().TransformPosition(LocalFeet)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
        Pilot.Camera->bUsePawnControlRotation=true;const auto Rot=(WorldTarget-Pilot.Camera->GetComponentLocation()).Rotation();PC->SetControlRotation(Rot);Pilot.Camera->SetWorldRotation(Rot);
        G.Feet=FVector3f(Pilot.GetActorLocation().Y,Pilot.GetActorLocation().Z-92,Pilot.GetActorLocation().X)*.01f;R.RefreshInput();};
    auto Seat=[&](){Aim(FVector(830,-72,100),Pilot.VesselSeatAim());if(R.InteractionTarget()!=TEXT("seat"))return false;
        R.Interact();PC->SetControlRotation(FRotator::ZeroRotator);SyncView();R.RefreshInput();return Pilot.Seated&&!Pilot.External;};
    if(!ActionsDone){
        Loaded=Clone(S0.Data());if(!Click(TEXT("title:resume")))return Fail(TEXT("ordinary title resumes C03 campaign"));ActionsDone=true;Control();R.Simulate(.02f);
        if(!R.VesselBinding||!R.VesselBinding->IsC03()||!Pilot.HasVesselSeat())return Fail(TEXT("cooked content restores actual C03"));
        if(Phase==127){
            Recovery=Handoff=true;
            if(S0.Dock()!=TEXT("agri_surface")||WFEconomy::Units(M(S0.Data(),"economy"))!=1)return Fail(TEXT("landed C03 and carried water survive independent reopen"));
            return End(true);
        }
        if(Phase==126){
            if(!S0.Dock().IsEmpty()||!G.Travel())return Fail(TEXT("reopened C03 navigation can resume"));
            if(!Until([&](){return S0.Dock()==TEXT("agri_surface");}))return Fail(TEXT("ordinary C03 reaches selected surface port"));
            if(!Until([&](){return R.VesselBoardingReady();}))return Fail(TEXT("landing opens C03 boarding route"));
            const double Gap=R.VesselPlayerRoot->GetComponentLocation().Z-260-R.Stations->VesselFloor(TEXT("agri_surface"));
            if(FMath::Abs(Gap-2)>.02||WFEconomy::Units(M(S0.Data(),"economy"))!=1)return Fail(TEXT("landed clearance and carried cargo preserved"));
            Recovery=Handoff=true;Pilot.ResetOrbit();Control();Capture(TEXT("c03-surface-arrival"),11);return {};
        }
        if(!Press(Pilot,EKeys::F2)||!Click(TEXT("yard"))||!Click(TEXT("yard:tab:fleet")))return Fail(TEXT("ordinary F2 opens actual owned fleet"));
        Capture(TEXT("c03-fleet"),1);return {};
    }
    SyncView();const float Dt=FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f);R.Simulate(Dt);
    R.Cabin->Apply(G,Dt,R.VesselBoardingExtension());R.RefreshInput();
    if(Stage==2){
        if(!Click(TEXT("fleet:select:legacy-kestrel-0001"))||!Click(TEXT("fleet:quote")))return Fail(TEXT("fleet quotes K01 switch"));
        const auto Before=Json(S0.Data());
        Lock=CreateFileW(*(R.Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
        if(Lock==INVALID_HANDLE_VALUE||!Click(TEXT("shipyard:confirm"))||Json(S0.Data())!=Before||!R.VesselBinding->IsC03())return Fail(TEXT("actual switch rejection leaves original ship and state"));
        CloseHandle(Lock);Lock=INVALID_HANDLE_VALUE;
        if(!Click(TEXT("shipyard:confirm"))||R.VesselBinding->IsC03())return Fail(TEXT("same switch button retries to K01"));
        if(!Click(TEXT("fleet:select:commissioned-1"))||!Click(TEXT("fleet:quote"))||!Click(TEXT("shipyard:confirm"))||!R.VesselBinding->IsC03())return Fail(TEXT("same ordinary fleet switches back to C03"));
        const auto After=Json(S0.Data());Click(TEXT("shipyard:confirm"));if(Json(S0.Data())!=After)return Fail(TEXT("stale switch cannot repeat"));Recovery=true;
        Control();if(!S0.BuyRepairKit(S0.RepairKitQuote()).Ok)return Fail(TEXT("buy one real kit from the stocked test port"));
        if(!G.Trade(S0.Quote(TEXT("water"),1,true))||!Until([&](){return !G.Cargo.Busy();})||WFEconomy::Units(M(S0.Data(),"economy"))!=1)return Fail(TEXT("C03 lift loads purchased water and returns"));
        Pilot.ResetOrbit();Capture(TEXT("c03-exterior"),3);return {};
    }
    if(Stage==4){if(!Seat())return Fail(TEXT("actual reachable seat E enters C03 cockpit"));Capture(TEXT("c03-cockpit"),5);return {};}
    if(Stage==6){
        R.Interact();if(Pilot.Seated)return Fail(TEXT("actual seat E returns beside seat"));
        FVector Feet,Contact,Point,Normal;double Yaw;
        if(!R.VesselBinding->ServiceStation(TEXT("equipment"),Feet,Contact,Yaw)||!R.Cabin->ScreenSurface(TEXT("equipment"),Point,Normal))return Fail(TEXT("mounted equipment surface available"));
        const FVector Operator(Point.X,Point.Y+Normal.Y*85,Feet.Z);Aim(R.VesselBinding->LocalPoint(Operator),Point);
        if(R.InteractionTarget()!=TEXT("equipment"))return Fail(TEXT("actual cabinet is an E target"));R.Interact();
        if(G.Panel!=TEXT("equipment"))return Fail(TEXT("cabinet terminal opens"));Capture(TEXT("c03-cabinet"),7);return {};
    }
    if(Stage==8){
        auto RunKit=[&](const FString& Id){auto A0=WFView::Actions(G,G.Panel);int I0=A0.IndexOfByKey(Id);if(I0<0)return false;R.Execute(FString::Printf(TEXT("screen:%d"),I0+1));return true;};
        if(!RunKit(TEXT("kit_issue"))||!B(M(S0.Data(),"economy"),"kit_issued")||!RunKit(TEXT("kit_return"))||B(M(S0.Data(),"economy"),"kit_issued"))return Fail(TEXT("same numeric terminal issues and returns the existing kit"));
        G.ClosePanel();if(!Press(Pilot,EKeys::M)||G.Panel!=TEXT("map"))return Fail(TEXT("M opens actual C03 deck guide"));Capture(TEXT("c03-deck"),9);return {};
    }
    if(Stage==10){
        Control();if(!Seat())return Fail(TEXT("seat remains reachable after cabinet use"));
        if(!G.ChooseDestination(TEXT("agri_surface"))||!G.Travel())return Fail(TEXT("ordinary destination and travel start C03 departure"));
        for(int J=0;J<80;++J)R.Simulate(.05f);
        G.Stop();if(!G.Travel())return Fail(TEXT("manual handoff resumes C03 navigation"));
        G.Pause();const auto Held=Json(S0.Data());R.Simulate(.1f);if(Json(S0.Data())!=Held)return Fail(TEXT("paused ship preserves durable state"));G.Resume();
        if(!G.PrepareExit())return Fail(TEXT("C03 underway checkpoint saves"));Handoff=true;return End(true);
    }
    if(Stage==12){if(!G.PrepareExit())return Fail(TEXT("landed C03 checkpoint saves"));return End(true);}
    if(Stage%2==1){
        if(++Warm<50)return {};
        if(!Pending){
            if(Name==TEXT("c03-cockpit")&&(!Pilot.Seated||Pilot.External||!Pilot.Camera->GetComponentLocation().Equals(R.VesselPlayerRoot->GetComponentTransform().TransformPosition(FVector(842,0,220)),.02)))return Fail(TEXT("seated camera remains at authored eye across real frames"));
            Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(S0.Data())},{"panel",G.Panel},
                {"external",Pilot.External},{"seated",Pilot.Seated},
                {"camera",Array({Pilot.Camera->GetComponentLocation().X,Pilot.Camera->GetComponentLocation().Y,Pilot.Camera->GetComponentLocation().Z})}})).Data);
            ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<200)return {};return Fail(TEXT("C03 representative screenshot completes"));}
        Pending=false;Warm=0;++Stage;
    }
    return {};
}
