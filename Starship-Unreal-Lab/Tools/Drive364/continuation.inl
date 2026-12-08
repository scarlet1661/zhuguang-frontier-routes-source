    const FString Mine=TEXT("mine_surface");
    FRun Player(Root/TEXT("save_player"));
    const bool Reopening=FPlatformMisc::GetEnvironmentVariable(TEXT("WF336_PHASE"))==TEXT("reopen");
    auto Count=[](const Map& D,const FString& Kind){int Count=0;for(const auto& V0:A(M(D,"economy"),"ledger"))Count+=S(V0->AsObject(),"kind")==Kind;return Count;};
    if(!Reopening){
        if(!Check(TEXT("load separate player and robot takeover campaigns produced by current ordinary Shipping"),
            Player.Seed(FWayfarerSaveStore::Decode(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF364_PLAYER")))))&&
            F.Seed(FWayfarerSaveStore::Decode(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF364_CREW")))))))return Finish();
    }
    auto Continue=[&](FRun& Run,bool Crew){
        const char* Label=Crew?"crewTakeover":"player";
        const int Before=Crew?839:919,Final=Before+1617;
        const auto Terms=Json(M(Run.D(),"contract_terms"));
        const auto Drive=Json(M(Run.D(),"ship_drive"));
        if(!Reopening){
            if(!Check(TEXT("patched state and a single purchased then installed kit survive Shipping exit"),
                !Run.Store->ReadOnly&&Run.G->Session.DeliveryPort()==Mine&&I(Run.D(),"credits")==Before&&
                I(Run.E(),"repair_kits")==0&&Count(Run.D(),TEXT("kit_buy"))==1&&Count(Run.D(),TEXT("kit_install"))==1&&
                B(M(M(Run.D(),"ship_drive"),"starboard_drive"),"patched")&&
                B(M(M(Run.D(),"ship_drive"),"starboard_drive"),"breached")&&
                !WFDriveDamage::HasFieldJob(Run.D())))return false;
            if(!Run.G->Flight.Cruise&&!Check(TEXT("resume the original mining delivery"),Run.G->Travel()))return false;
            for(int J=0;J<30000&&Run.G->Session.Dock().IsEmpty()&&!Run.G->Flight.SaveFailed;++J)Run.G->TickNavigation(.05f,true);
            Run.Remote();
            if(!Check(TEXT("repair stopover preserves the original contract through arrival"),
                Run.G->Session.Dock()==Mine&&Json(M(Run.D(),"contract_terms"))==Terms&&
                Json(M(Run.D(),"ship_drive"))==Drive&&I(Run.D(),"credits")==Before))return false;
            const auto Arrived=Json(Run.D()),Disk=Read(Run.Store->Path());
            const int Rows=A(Run.E(),"ledger").Num();
            Run.WriteOk=false;
            if(!Check(TEXT("rejected delivery write changes no balance freight ledger or unloading"),
                !Run.G->Act(TEXT("deliver"))&&Json(Run.D())==Arrived&&Read(Run.Store->Path())==Disk&&
                !Run.Cargo.Busy()&&A(Run.E(),"ledger").Num()==Rows))return false;
            // Simulate exiting after a rejected operation without saving another state.
            Run.WriteOk=true;Run.G.Reset();Run.Open();Run.Reopens++;
            if(!Check(TEXT("reopen after rejected delivery retains the arrived campaign"),
                !Run.Store->ReadOnly&&Json(Run.D())==Arrived))return false;
            if(!Check(TEXT("explicit retry commits one receipt and enqueues all eight units"),
                Run.G->Act(TEXT("deliver"))&&Run.Cargo.Busy()&&Run.Cargo.PendingUnits()==8&&
                I(Run.D(),"credits")==Final&&Count(Run.D(),TEXT("contract"))==1))return false;
            const auto Settled=Json(Run.D());
            if(!Check(TEXT("duplicate delivery and departure during unloading cannot repeat payment"),
                !Run.G->Act(TEXT("deliver"))&&!Run.G->Travel()&&Json(Run.D())==Settled))return false;
            if(!Check(TEXT("unloading and final rover return complete without another financial transaction"),
                Run.Drain()&&Json(Run.D())==Settled&&Run.Cargo.PendingUnits()==0&&Run.Reload()))return false;
        }
        const auto Summary=WFBusiness::Summary(Run.D()),Last=M(Summary,"completed"),Bill=M(Summary,"latest");
        int OnBoard=0;for(int J=0;J<5;++J)OnBoard+=Run.Cargo.BayUnitsOnBoard(J);
        Set(Stats,Label,Make({{"summary",Summary},{"shipDrive",Clone(M(Run.D(),"ship_drive"))},
            {"crew",Clone(M(Run.D(),"engineer"))},{"kitPurchases",Count(Run.D(),TEXT("kit_buy"))},
            {"kitInstalls",Count(Run.D(),TEXT("kit_install"))},{"contractReceipts",Count(Run.D(),TEXT("contract"))},
            {"finalState",Clone(Run.D())}}));
        return Check(TEXT("settled campaign reconciles money supplies damage and crew escrow after separate process reopen"),
            !Run.Store->ReadOnly&&FWayfarerSession::Valid(Run.D())&&Run.G->Session.Dock()==Mine&&
            Run.G->Session.Stage()==TEXT("settled")&&I(Run.D(),"credits")==Final&&
            I(Bill,"gross")==1687&&I(Bill,"service")==70&&I(Last,"freightNet")==1617&&I(Last,"maintenance")==91&&
            I(Last,"crewCost")==int(Crew)*80&&I(Last,"realized")==1526-int(Crew)*80&&
            Count(Run.D(),TEXT("contract"))==1&&Count(Run.D(),TEXT("kit_buy"))==1&&Count(Run.D(),TEXT("kit_install"))==1&&
            I(M(Run.D(),"engineer"),"escrow")==0&&I(Run.E(),"repair_kits")==0&&
            B(M(M(Run.D(),"ship_drive"),"starboard_drive"),"patched")&&
            B(M(M(Run.D(),"ship_drive"),"starboard_drive"),"breached")&&
            OnBoard==0&&!Run.Cargo.Busy()&&!Run.G->Act(TEXT("deliver")));
    };
    if(Continue(Player,false))Continue(F,true);
    return Finish();
