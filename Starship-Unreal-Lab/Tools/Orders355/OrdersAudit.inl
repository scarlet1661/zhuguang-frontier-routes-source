// Isolated Shipping audit only; production gameplay and layouts are unchanged.
Map Ledger354(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
    auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
    if(!HUD)return {};
    const bool Relief=FParse::Param(FCommandLine::Get(),TEXT("WayfarerOrders355Relief"));
    const FString Order=Relief?TEXT("relief"):TEXT("meadow_return");
    const int Units=Relief?12:8;
    static int Screen=0,Warm=0;static bool Pending=false;static List Images;
    auto Click=[&](const TCHAR* Id){return HUD->ClickAuditButton(Id);};
    auto Until=[&](TFunctionRef<bool()> Reached){for(int N=0;N<5000&&!Reached();++N)R.Simulate(.05f);return Reached();};
    auto Accept=[&](){return Click(Relief?TEXT("order:relief"):TEXT("order:meadow_return"))&&Click(TEXT("act:accept"))&&
        !Click(TEXT("act:accept"))&&G.Session.Stage()==TEXT("loading")&&G.Session.DeliveryPort()==TEXT("haven")&&
        I(G.Session.OrderOffer(Order),"units")==Units;};
    auto Onboard=[&](){int Count=0;for(int Index=0;Index<5;++Index)Count+=G.Cargo.BayUnitsOnBoard(Index);return Count;};
    auto Result=[&](bool StagePassed){return Make({{"passed",StagePassed},{"samples",Images},
        {"offer",G.Session.OrderOffer(Order)},{"stage",G.Session.Stage()},
        {"credits",I(G.Session.Data(),"credits")},{"port",G.Session.Dock()}});};
    if(!ActionsDone){
        if(!Check(TEXT("orders355 exact saved campaign"),Click(TEXT("title:resume"))&&
            G.Session.Dock()==TEXT("meadow")&&G.Session.Stage()==TEXT("available")&&I(G.Session.Data(),"credits")==3961&&
            I(M(M(G.Session.Data(),"economy"),"market"),"cycle")==8&&I(WFBusiness::Summary(G.Session.Data()),"inventoryCost")==0))return Result(false);
        Pilot.SetExternal(false);
        Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
        Pilot.ToggleSeat();G.SetPresentationView(false,Pilot.Seated);R.RefreshInput();
        if(!Check(TEXT("actual F2 ledger to local orders"),Pilot.Seated&&Press(Pilot,EKeys::F2)&&Click(TEXT("ledger"))&&Click(TEXT("orders"))))return Result(false);
        if(Relief){if(!Check(TEXT("accept relief once"),Accept()))return Result(false);Screen=2;}
        ActionsDone=true;return {};
    }
    if(++Warm<20)return {};
    const TCHAR* Names[]={TEXT("nx-orders-a"),TEXT("nx-orders-b"),TEXT("nx-taken"),TEXT("nx-loading"),TEXT("nx-ready"),TEXT("nx-departed")};
    const FString Name=Names[Screen];
    if(!Pending){
        const auto View=HUD->AuditRepair();List Texts;
        for(auto Value:A(View,"texts"))Texts.Add(V(S(Value->AsObject(),"text")).Data);
        bool Ok=Pilot.Seated&&I(G.Session.Data(),"credits")==3961;
        if(Screen<2)Ok &= G.Session.Stage()==TEXT("available")&&Contains(Texts,TEXT("本港委托"))&&Contains(Texts,TEXT("异地机会"))&&Contains(Texts,TEXT("净收入上限"));
        if(Screen==2)Ok &= G.Session.Stage()==TEXT("loading")&&S(G.Session.Data(),"order_key")==Order&&Contains(Texts,TEXT("已接单"))&&Contains(Texts,TEXT("一键装货"));
        if(Screen==3)Ok &= G.Cargo.Busy()&&Contains(Texts,TEXT("本次装货"))&&G.Flight.State.Dock==TEXT("meadow");
        if(Screen==4)Ok &= !G.Cargo.Busy()&&Onboard()==Units&&Contains(Texts,TEXT("已归位"))&&G.Flight.CanTravel;
        if(Screen==5)Ok &= G.Flight.Cruise&&G.Flight.State.Dock.IsEmpty()&&Onboard()==Units&&Contains(Texts,TEXT("航线与船务"));
        if(!Ok&&Warm<100)return {};
        if(!Check(Name+TEXT(" current UI"),Ok))return Result(false);
        ShotPath=Directory/(Name+TEXT(".png"));
        List Bays;for(int Index=0;Index<5;++Index)Bays.Add(V(G.Cargo.BayUnitsOnBoard(Index)).Data);
        Images.Add(V(Make({{"file",FPaths::GetCleanFilename(ShotPath)},{"ui",View},{"cockpit",true},
            {"bayUnits",Bays},{"pendingUnits",G.Cargo.PendingUnits()},
            {"instrument0",WFView::Instrument(G,0)},{"instrument2",WFView::Instrument(G,2)}})).Data);
        FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
    }
    if(IFileManager::Get().FileSize(*ShotPath)<=1024){
        if(Warm<200)return {};
        Check(TEXT("orders screenshot timeout"),false);return Result(false);
    }
    bool Ok=true;
    switch(Screen){
        case 0:Ok=Click(TEXT("order:relief"));break;
        case 1:Ok=Accept();break;
        case 2:Ok=Click(TEXT("act:load"))&&G.Cargo.Busy()&&!Click(TEXT("act:load"));break;
        case 3:
            Ok=Press(Pilot,EKeys::C)&&G.Flight.State.Dock==TEXT("meadow")&&!G.Flight.Cruise&&
                Until([&](){return !G.Cargo.Busy();});break;
        case 4:Ok=Press(Pilot,EKeys::C)&&G.Flight.Cruise&&G.Flight.State.Dock.IsEmpty();break;
        case 5:return Result(true);
    }
    if(!Check(Name+TEXT(" player action"),Ok))return Result(false);
    ++Screen;Warm=0;Pending=false;return {};
}
