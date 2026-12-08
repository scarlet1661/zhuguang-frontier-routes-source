// Test-host only. Continue the immutable historical Drive364 takeover campaign.
Map Terminal372(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
    auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Step=0,Warm=0;static bool Applied=false,Pending=false;static List Images;
    static Map Loaded,Arrived;static FString Name,Disk;
    auto Same=[](const Map& A0,const Map& B0){return Equal(V(A0).Data,V(B0).Data);};
    auto Click=[&](const TCHAR* Id){return HUD->ClickAuditButton(Id);};
    auto Result=[&](bool Pass){return Make({{"passed",Pass},{"samples",Images},{"finalState",Clone(G.Session.Data())},{"phase",Phase},
        {"message",G.Message},{"flightNotice",G.Flight.Notice},{"cruise",G.Flight.Cruise},{"stopReason",G.Flight.StopReason},
        {"seated",Pilot.Seated},{"external",Pilot.External},{"panel",G.Panel}});};
    auto Until=[&](TFunctionRef<bool()> Reached){for(int J=0;J<30000&&!Reached()&&!G.Flight.SaveFailed;++J)R.Simulate(.05f);return Reached()&&!G.Flight.SaveFailed;};
    auto OnBoard=[&](){int Units=0;for(int J=0;J<5;++J)Units+=G.Cargo.BayUnitsOnBoard(J);return Units;};
    auto Count=[&](const TCHAR* Kind){int Num=0;for(auto E:A(M(G.Session.Data(),"economy"),"ledger"))Num+=S(E->AsObject(),"kind")==Kind;return Num;};
    auto Settled=[&](){const auto W=M(WFBusiness::Summary(G.Session.Data()),"completed");
        return G.Session.Dock()==TEXT("mine_surface")&&G.Session.Stage()==TEXT("settled")&&I(G.Session.Data(),"credits")==2456&&
            Count(TEXT("contract"))==1&&Count(TEXT("kit_install"))==1&&I(W,"crewCost")==80&&I(W,"freightNet")==1617&&
            I(W,"maintenance")==91&&I(W,"realized")==1446&&I(M(G.Session.Data(),"engineer"),"escrow")==0;};
    auto Seat=[&](){Pilot.SetExternal(false);
        if(!Pilot.Seated){Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);Pilot.ToggleSeat();}
        G.SetPresentationView(false,Pilot.Seated);R.RefreshInput();return Pilot.Seated;};
    if(!ActionsDone){
        Loaded=Clone(G.Session.Data());
        if(!Check(TEXT("session373 original BR-001 continuation"),G.Session.ContractId()==TEXT("BR-001")&&
            (Phase==109?S(M(Loaded,"contract_terms"),"destination"):G.Session.DeliveryPort())==TEXT("mine_surface")&&
            I(Loaded,"credits")== (Phase==109?2456:839)&&B(M(M(Loaded,"ship_drive"),"starboard_drive"),"patched")))return Result(false);
        if(Phase==109){FString Raw;if(!Check(TEXT("session373 exact new process reload"),FFileHelper::LoadFileToString(Raw,*(Directory/TEXT("crew368-state-108.json")))&&Same(Parse(Raw),Loaded)))return Result(false);}
        if(!Check(TEXT("session373 actual title resume"),Click(TEXT("title:resume"))))return Result(false);
        if(Phase==108){
            if(!Check(TEXT("session373 observer seat and helm"),Seat()&&Press(Pilot,EKeys::F1)))return Result(false);
            if(!G.Flight.Cruise&&!Check(TEXT("session373 explicit C resumes paused loaded voyage"),Press(Pilot,EKeys::C)&&G.Flight.Cruise))return Result(false);
            if(!Check(TEXT("session373 normal repaired voyage reaches mining berth"),
                Until([&](){return G.Session.Dock()==TEXT("mine_surface");})&&OnBoard()==8&&I(G.Session.Data(),"credits")==839))return Result(false);
            Arrived=Clone(G.Session.Data());
        }
        ActionsDone=true;return {};
    }
    if(!Applied){bool OK=true;
        if(Phase==109){Name=TEXT("mine-settled-reopen-first");OK=Settled()&&Same(Loaded,G.Session.Data())&&OnBoard()==0&&!G.Cargo.Busy();}
        else switch(Step){
        case 0:Name=TEXT("mine-landed");Pilot.SetExternal(true);G.SetPresentationView(true,Pilot.Seated);R.RefreshInput();break;
        case 1:Name=TEXT("mine-arrived");OK=Seat()&&Press(Pilot,EKeys::F1);break;
        case 2:{Name=TEXT("mine-delivery-failed");FFileHelper::LoadFileToString(Disk,*R.Save->Path());
            HANDLE Lock=CreateFileW(*(R.Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
            if(Lock==INVALID_HANDLE_VALUE)OK=false;else{OK=Click(TEXT("helm:deliver"));CloseHandle(Lock);}
            FString After;OK=OK&&G.SaveStatusCode==TEXT("failed")&&Same(Arrived,G.Session.Data())&&!G.Cargo.Busy()&&Count(TEXT("contract"))==0&&
                FFileHelper::LoadFileToString(After,*R.Save->Path())&&After==Disk;break;}
        case 3:Name=TEXT("mine-unloading");OK=Click(TEXT("helm:deliver"))&&Settled()&&G.Cargo.PendingUnits()==8&&G.Cargo.Busy()&&
            !Click(TEXT("helm:deliver"))&&Press(Pilot,EKeys::F3)&&Press(Pilot,EKeys::C)&&!G.Flight.Cruise;break;
        case 4:Name=TEXT("mine-cargo-in-transit");OK=Until([&](){return OnBoard()<8;})&&G.Cargo.PendingUnits()==8&&G.Cargo.ReceivedThisBatch()==0&&Press(Pilot,EKeys::C)&&!G.Flight.Cruise;break;
        case 5:Name=TEXT("mine-cargo-returning");OK=Until([&](){return G.Cargo.FinalReturn();})&&G.Cargo.PendingUnits()==0&&G.Cargo.ReceivedThisBatch()==8&&
            OnBoard()==0&&Press(Pilot,EKeys::C)&&!G.Flight.Cruise&&Settled();break;
        case 6:Name=TEXT("mine-unloaded-ready");OK=Until([&](){return !G.Cargo.Busy();})&&R.Ship->BoardingReady()&&Settled();break;
        case 7:Name=TEXT("mine-settlement-ledger");OK=Press(Pilot,EKeys::F2)&&Click(TEXT("ledger"));break;
        case 8:Name=TEXT("mine-BR001-receipt");OK=Click(TEXT("展开BR-001 结算单"));break;
        case 9:Name=TEXT("mine-settlement-history");OK=Click(TEXT("ledger:profit"));break;
        }
        if(!Check(FString(TEXT("session373 real action "))+Name+TEXT(": ")+G.Message,OK))return Result(false);
        Applied=true;Warm=0;R.RefreshInput();return {};
    }
    // Hold the scenario between keyframes. Render real Slate/world components;
    // only the explicit Until loops above advance cargo/navigation simulation.
    R.Cabin->Apply(G,1.f/30.f,R.Ship->GetExtension());R.RefreshInput();
    if(++Warm<16)return {};
    if(!Pending){List Bays;for(int J=0;J<5;++J)Bays.Add(V(G.Cargo.BayUnitsOnBoard(J)).Data);
        Images.Add(V(Make({{"file",Name+TEXT(".png")},{"ui",HUD->AuditRepair()},{"state",Clone(G.Session.Data())},
            {"firstScreen",Phase==109},{"bayUnits",Bays},{"pendingUnits",G.Cargo.PendingUnits()},
            {"received",G.Cargo.ReceivedThisBatch()},{"busy",G.Cargo.Busy()},{"finalReturn",G.Cargo.FinalReturn()},
            {"onBoard",OnBoard()},{"message",G.Message},{"notice",G.Flight.Notice},{"ledger",WFBusiness::Summary(G.Session.Data())},
            {"instrument0",R.Cabin->Text(TEXT("instrument0"))}})).Data);
        ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
    if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<200)return {};Check(TEXT("session373 capture timeout"),false);return Result(false);}
    if(Phase==109||Step==9){
        if(!Check(TEXT("session373 settled checkpoint no second payment"),Settled()&&G.PrepareExit()&&
            FFileHelper::SaveStringToFile(Json(G.Session.Data()),*(Directory/FString::Printf(TEXT("crew368-state-%d.json"),Phase)))))return Result(false);
        return Result(true);
    }
    ++Step;Warm=0;Applied=Pending=false;return {};
}
