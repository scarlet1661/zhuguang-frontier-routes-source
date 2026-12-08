    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF470_OUT"));
    auto Export=[&](const FString& Name,const Map& Data){return FFileHelper::SaveStringToFile(Json(Data),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF470_PHASE"))==TEXT("reopen")){
        FRun R(Root/TEXT("save_limits"));const auto Expected=Parse(Read(Out/TEXT("repaired.json")));
        Check(TEXT("fresh process reopens actual repaired C03 at full propulsion"),Expected&&Json(R.D())==Json(Expected)&&!WFCold::Broken(R.D())&&R.G->Flight.PropulsionLimit==180);
        return Finish();
    }
    const auto Settled=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF470_SETTLED"))));
    const auto Snow=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF470_SNOW"))));
    const auto Cold=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF470_COLD"))));
    FRun Limited(Root/TEXT("save_limits"));
    if(!Check(TEXT("persisted unresolved C03 fault limits conventional drive even after unloading"),Limited.Seed(Settled)&&Limited.G->Flight.PropulsionLimit==135&&WFCold::DriveSpeedScale(Limited.D())==.75))return Finish();
    Check(TEXT("primary instrument explains standby limit rather than claiming a bypass"),WFUI225::Read(*Limited.G).Limit==135&&WFUI225::Read(*Limited.G).Limits.Contains(TEXT("备用冷却")));
    // Isolated native physics probes: actual public Tick, no world/clearance claim.
    auto ManualSpeed=[&](double Limit){
        FWayfarerFlight F;F.PropulsionLimit=Limit;F.State.Dock.Empty();F.State.Position=FWayfarerFlight::Port(TEXT("haven"))+FVector3f(0,800,-5000);F.State.SceneContext=TEXT("haven");
        F.CanTravel=true;F.Persist=[](const FWayfarerFlightSnapshot&,bool){return true;};
        for(int J=0;J<240;++J)F.Tick(.05f,true,FVector3f(0,0,1),true);
        return F.Speed;
    };
    const double Slow=ManualSpeed(Limited.G->Flight.PropulsionLimit),Fast=ManualSpeed(180);
    if(!Check(TEXT("actual local manual acceleration reaches 135 instead of 180 m/s"),FMath::Abs(Slow-135)<.01&&FMath::Abs(Fast-180)<.01))return Finish();
    auto Plan=WFTransit::Plan(TEXT("haven"),TEXT("relay"),FVector3d(0,0,-300),false,true);
    WFTransit::FState Initial,Contact;
    if(!Check(TEXT("existing formal pursuit contact fixture admitted"),WFSmoothFlight::Enable(Plan,Initial,20.)&&WFFreightPursuit::Contact(Plan,Contact)))return Finish();
    List Pursuit;
    for(double Load:{0.,1.}){
        WFFreightPursuit::FState R;bool OK=WFFreightPursuit::Begin(Plan,Contact,Load,1.,1.,R);
        // A completed harmless shot preserves the formal encounter invariant.
        // Disable no required fields; this probe measures propulsion, not attacks.
        R.Run.Incoming.Fired=true;R.Run.TwinDrive->FirstShot=WFPursuit::EResult::ClearPass;
        for(int I=0;OK&&I<500;++I)OK=WFFreightPursuit::Advance(R,.1,{},0,true,false,WFCold::DriveSpeedScale(Limited.D()));
        const double Target=Load==0?112.5:90.;
        Check(FString::Printf(TEXT("formal pursuit load %.0f uses 75 percent speed ceiling"),Load),OK&&FMath::Abs(R.Run.Hauler.Velocity.Size()-Target)<.1);
        Pursuit.Add(V(Make({{"load",Load},{"speed",R.Run.Hauler.Velocity.Size()},{"expected",Target}})).Data);
    }
    FRun Healthy(Root/TEXT("save_healthy")),K01(Root/TEXT("save_k01"));
    Check(TEXT("healthy C03 and unchanged K01 keep existing 180 m/s local limit"),Healthy.Seed(Snow)&&K01.Seed(Cold)&&Healthy.G->Flight.PropulsionLimit==180&&K01.G->Flight.PropulsionLimit==180&&WFCold::DriveSpeedScale(K01.D())==1);
    if(!Check(TEXT("existing post-delivery owned-core repair reaches retest"),Limited.G->Session.BuyPumpCore(Limited.G->Session.PumpCoreQuote()).Ok&&Limited.G->Session.Act(TEXT("diagnose")).Ok&&Limited.G->Session.Act(TEXT("isolate")).Ok&&Limited.G->Session.Act(TEXT("spare")).Ok&&Limited.G->Session.Act(TEXT("replace")).Ok))return Finish();
    const auto Before=Json(Limited.D());Limited.WriteOk=false;
    Check(TEXT("rejected retest cannot restore propulsion or consume another core"),!Limited.G->Session.Act(TEXT("retest")).Ok&&Json(Limited.D())==Before&&Limited.G->Flight.PropulsionLimit==135);
    Limited.WriteOk=true;
    if(!Check(TEXT("successful retest restores propulsion once and survives save/reopen"),Limited.G->Session.Act(TEXT("retest")).Ok&&!Limited.G->Session.Act(TEXT("retest")).Ok&&Limited.Reload()&&Limited.G->Flight.PropulsionLimit==180))return Finish();
    Export(TEXT("repaired.json"),Limited.D());
    Export(TEXT("limits.json"),Make({{"passed",Passed},{"manualFaultMps",Slow},{"manualHealthyMps",Fast},{"pursuit",Pursuit},{"afterRetestMps",Limited.G->Flight.PropulsionLimit}}));
    if(!Passed)return Finish();
    const auto Bindings=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF470_BINDINGS"))));
    auto Bind=[&](FRun& R){
        R.G->Session.RapidQuantumCandidate=true;
        R.G->Session.SmoothFlightCandidate=false; // Matches current DefaultGame.ini.
        R.G->Session.DriveDamageCandidate=true;R.G->Session.FreightPursuitCandidate=true;
        if(WFFleet::Model(R.E())!=TEXT("snowowl_c03"))return true;
        TArray<FWayfarerCargoTrack> Tracks;
        auto Vec=[](const List& A0){return FVector3f(A0[0]->AsNumber(),A0[1]->AsNumber(),A0[2]->AsNumber());};
        for(auto Item:A(M(Bindings,"routes"),"routes")){
            FWayfarerCargoTrack Track;
            for(auto Key0:A(Item->AsObject(),"keys")){
                auto X=Key0->AsObject();FWayfarerCargoKey K;K.Time=N(X,"time");K.RoverCm=Vec(A(X,"roverCm"));K.CaseCm=Vec(A(X,"caseCm"));
                K.Door=N(X,"door");K.Platform=N(X,"platform");K.DeckFlaps=N(X,"deck");K.GroundFlap=N(X,"ground");Track.Keys.Add(K);
            }Tracks.Add(Track);
        }
        return R.Cargo.ConfigureVessel(*WFVessel::Find(TEXT("snowowl_c03"),1,false),WFEconomy::Capacity(R.E()),Tracks,R.D());
    };
    List Outcomes;
    auto Journey=[&](const TCHAR* Id,const Map& Seed){
        FRun R(Root/(FString(TEXT("save_"))+Id));const FString Name(Id);
        if(!Check(Name+TEXT(": valid owned ship and accepted cargo track bindings"),Seed&&FWayfarerSession::Valid(Seed)&&R.Seed(Seed)&&Bind(R)))return;
        R.Remote();const int Before=I(R.D(),"credits");
        if(!Check(Name+TEXT(": select actual cold contract, accept, load and finish transfer"),R.G->SelectOrder(TEXT("cold_bulk"))&&R.G->Act(TEXT("accept"))&&R.G->Act(TEXT("load"))&&R.Drain()&&I(R.D(),"loaded")==3))return;
        const auto Departure=Clone(R.D());const auto Terms=Clone(M(R.D(),"contract_terms"));
        Export(Name+TEXT("-departure.json"),Departure);
        if(!Check(Name+TEXT(": enter navigation through actual travel action"),R.G->Travel()))return;
        // Native navigation ticks, no teleport or custom itinerary. Collision remains
        // the accepted finite-position callback, so this is not physical/GPU acceptance.
        double Elapsed=0,FaultAt=-1,Peak=4,QuantumSeconds=0;bool SawStellar=false,SawApproach=false;
        List Samples;int Ticks=0;
        while(R.G->Flight.State.Dock.IsEmpty()&&Ticks<30000&&!R.G->Flight.SaveFailed){
            R.G->TickNavigation(.02f,true);Elapsed+=.02;++Ticks;
            const auto V0=M(R.D(),"voyage");Peak=FMath::Max(Peak,N(V0,"temperature"));
            if(FaultAt<0&&WFCold::Broken(R.D())){FaultAt=Elapsed;Check(TEXT("fault updates actual navigation drive limit"),R.G->Flight.PropulsionLimit==135);}
            const auto View=WFUI225::Read(*R.G);SawStellar|=bool(R.G->Flight.State.StellarTransfer);SawApproach|=View.Segment==TEXT("approach");
            if(View.Quantum)QuantumSeconds+=.02;

            if(Ticks%500==0)Samples.Add(V(Make({{"seconds",Elapsed},{"phase",View.Phase},{"mode",View.ModeId},{"cooling",View.Cooling},{"temperatureC",N(V0,"temperature")},{"quality",N(V0,"quality")},{"standby",WFCold::Standby(R.D())},{"speedLimit",View.Limit}})).Data);
        }
        if(!Check(Name+TEXT(": real rapid-quantum navigation reaches contracted relay without repair"),!R.G->Flight.SaveFailed&&R.G->Session.Dock()==TEXT("relay")&&SawStellar&&SawApproach&&FaultAt>0&&S(M(R.D(),"voyage"),"event")==TEXT("pump")))return;
        Check(TEXT("quantum cruise duration remains the measured MAIN468 24.20 seconds"),FMath::Abs(QuantumSeconds-24.20)<=.04);
        const auto Arrival=Clone(R.D());const auto Bill=WFEconomy::Invoice(Arrival);R.Remote();
        const int Quality=FMath::FloorToInt(N(M(Arrival,"voyage"),"quality"));
        const int ExpectedLoss=FMath::FloorToInt(double(I(Terms,"gross"))*(100-Quality)*I(Terms,"loss_percent")/10000.);
        const int ExpectedNet=I(Terms,"gross")-I(Terms,"service")-ExpectedLoss;
        Check(Name+TEXT(": arrived invoice follows locked terms and measured quality"),I(Bill,"loss")==ExpectedLoss&&I(Bill,"net")==ExpectedNet);
        const bool RepairAtArrival=R.G->Session.Allowed(TEXT("diagnose"));
        if(Name==TEXT("C03-standby"))Check(TEXT("C03 whole journey keeps full quality while arrival fault still requires repair"),Quality==100&&Peak<=6.000001&&WFCold::Broken(R.D())&&RepairAtArrival);
        Export(Name+TEXT("-arrival.json"),Arrival);
        if(!Check(Name+TEXT(": actual delivery settles once, unloads and reopens the ledger"),R.G->Act(TEXT("deliver"))&&!R.G->Act(TEXT("deliver"))&&R.Drain()&&R.Reload()&&R.G->Session.Stage()==TEXT("settled")&&I(R.D(),"credits")==Before+ExpectedNet&&WFView::CargoOnboard(*R.G)==0))return;
        const auto Summary=WFBusiness::Summary(R.D());const auto Latest=M(Summary,"latest");
        Check(Name+TEXT(": settlement net agrees with credits and saved business ledger"),I(Latest,"net")==ExpectedNet&&FWayfarerSession::Valid(R.D()));
        auto Row=Make({{"ship",Name},{"cargoU",12},{"capacityU",WFEconomy::Capacity(R.E())},{"navigationSeconds",Elapsed},{"quantumSeconds",QuantumSeconds},{"faultAtSeconds",FaultAt},
            {"peakTemperatureC",Peak},{"arrivalQuality",Quality},{"creditsBefore",Before},{"creditsAfter",I(R.D(),"credits")},{"settledNet",ExpectedNet},{"bill",Bill},{"latest",Latest},{"samples",Samples},
            {"faultStillPresent",WFCold::Broken(R.D())},{"repairAtArrival",RepairAtArrival},{"postSettlementRepairAvailable",R.G->Session.Allowed(TEXT("diagnose"))},{"reopened",R.Reopens}});
        // Observe the current campaign boundary rather than treating a historical
        // voyage fault as proof of persistent ship damage.
        Export(Name+TEXT("-settled.json"),R.D());
        const bool Next=R.G->Act(TEXT("next"));
        Set(Row,"nextOrdersOpened",Next);Set(Row,"faultAfterNextOrders",WFCold::Broken(R.D()));
        Export(Name+TEXT("-next-orders.json"),R.D());
        Outcomes.Add(V(Row).Data);Export(Name+TEXT("-result.json"),Row);
    };
    Journey(TEXT("C03-standby"),Snow);

    Check(TEXT("one changed C03 navigation outcome recorded; unchanged K01 voyage reused"),Outcomes.Num()==1);
    Export(TEXT("journey.json"),Make({{"passed",Passed},{"outcomes",Outcomes},{"scope","Actual native accept/load/rapid navigation/deliver/unload/save/reopen. Deterministic pump fault, no player repair. C03 uses accepted real cargo tracks; hull/world collision callback is only finite-position validation. Not GPU/manual play, stochastic mean, final price/speed balance, or a published client."}}));
    return Finish();
