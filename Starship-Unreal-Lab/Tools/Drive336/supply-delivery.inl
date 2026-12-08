    const FString Mine=TEXT("mine_surface");
    FRun Direct(Root/TEXT("save_direct"));
    const bool Reopening=FPlatformMisc::GetEnvironmentVariable(TEXT("WF336_PHASE"))==TEXT("reopen");
    if(!Reopening){
        if(!Check(TEXT("seed both routes from the same verified Shipping voyage"),
            Direct.Seed(Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF345_DIRECT")))))&&
            F.Seed(FWayfarerSaveStore::Decode(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF345_PATCHED")))))))return Finish();
        if(!Check(TEXT("two distinct inputs confirm direct delivery without diverting"),
            Direct.G->Travel()&&Direct.G->ReturnSelection==Mine&&Direct.G->Travel()&&
            !Has(M(Direct.D(),"voyage"),"diversion")))return Finish();
    }
    auto VerifyRoute=[&](FRun& Run,bool Patched){
        if(!Reopening){
            const int Before=I(Run.D(),"credits");
            if(!Check(TEXT("signed food delivery and expected pre-payment balance"),Run.G->Session.DeliveryPort()==Mine&&
                Before==(Patched?919:1010)&&I(Run.D(),"loaded")==2))return false;
            if(!Run.G->Flight.Cruise&&!Run.G->Travel())return Check(TEXT("resume selected course to the mine"),false);
            for(int J=0;J<30000&&Run.G->Session.Dock().IsEmpty()&&!Run.G->Flight.SaveFailed;++J)Run.G->TickNavigation(.05f,true);
            Run.Remote();
            if(!Check(TEXT("land, deliver and start unloading all eight food units"),
                Run.G->Session.Dock()==Mine&&Run.G->Act(TEXT("deliver"))&&Run.Cargo.PendingUnits()==8))return false;
            // Cargo animations are transient. On reopen the signed receipt and its
            // empty hold are restored; a completed delivery must not enqueue again.
            if(Patched&&!Check(TEXT("finish unloading the repaired shipment"),Run.Drain()))return false;
            if(!Check(TEXT("reopen shows the delivered hold and a single payment"),
                Run.Reload()&&!Run.Cargo.Busy()&&Run.Cargo.PendingUnits()==0&&I(Run.D(),"credits")==Before+1617))return false;
        }
        const auto Summary=WFBusiness::Summary(Run.D()), Last=M(Summary,"completed"), Bill=M(Summary,"latest");
        int OnBoard=0;
        for(int Slot=0;Slot<5;++Slot)OnBoard+=Run.Cargo.BayUnitsOnBoard(Slot);
        Set(Stats,Patched?"afterRepair":"direct",Summary);
        return Check(TEXT("reconcile contract, kit cost, damage and final balance"),
            !Run.Store->ReadOnly&&Run.G->Session.Dock()==Mine&&Run.G->Session.Stage()==TEXT("settled")&&
            I(Bill,"gross")==1687&&I(Bill,"service")==70&&I(Last,"freightNet")==1617&&
            I(Last,"maintenance")==int(Patched)*91&&I(Last,"realized")==1617-int(Patched)*91&&
            I(Summary,"credits")==1010+I(Last,"realized")&&
            B(M(M(Run.D(),"ship_drive"),"starboard_drive"),"patched")==Patched&&
            OnBoard==0&&!Run.Cargo.Busy()&&!Run.G->Act(TEXT("deliver")));
    };
    if(VerifyRoute(Direct,false))VerifyRoute(F,true);
    return Finish();
