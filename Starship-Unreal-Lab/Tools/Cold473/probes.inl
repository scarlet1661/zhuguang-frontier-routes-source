    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF473_OUT"));
    auto Export=[&](const FString& Name,const Map& Data){return FFileHelper::SaveStringToFile(Json(Data),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF473_PHASE"))==TEXT("reopen")){
        FRun R(Root/TEXT("save_rate"));const auto Expected=Parse(Read(Out/TEXT("limited-persisted.json")));
        WFTransit::FPlan P;WFTransit::FState S0;
        Check(TEXT("fresh process retains limited route position velocity and format"),Expected&&Json(R.D())==Json(Expected)&&WFTransit::Restore(M(M(R.D(),"flight"),"stellar_transfer"),P,S0)&&S0.Smooth->RouteRate==.75&&I(R.D(),"state_schema")==22&&I(Parse(Read(R.Store->Path())),"version")==31);
        return Finish();
    }
    auto P=WFQuantumNavigation::Plan(TEXT("haven"),TEXT("relay"),FVector3d(0,0,-300),false);
    WFTransit::FState Initial; if(!Check(TEXT("accepted rapid route can start unchanged"),WFSmoothFlight::Enable(P,Initial,20.)))return Finish();
    const auto Old=WFTransit::Record(P,Initial);WFTransit::FPlan RP;WFTransit::FState RS;
    Check(TEXT("old fifteen-field motion roundtrips without adding a rate"),M(Old,"motion")->Values.Num()==15&&WFTransit::Restore(Old,RP,RS)&&Json(WFTransit::Record(RP,RS))==Json(Old));
    auto Slow=WFSmoothFlight::Step(P,Initial,1.,{},false,135,0),Matched=WFSmoothFlight::Step(P,Initial,.75,{},false,180,0);
    if(!Check(TEXT("one real second advances only 0.75 conventional route seconds with matching position and velocity"),Slow.Valid&&Matched.Valid&&FMath::Abs(Slow.State.Elapsed-.75)<1e-8&&(Slow.State.Smooth->Position-Matched.State.Smooth->Position).Size()<.001&&(Slow.State.Smooth->Velocity-Matched.State.Smooth->Velocity*.75).Size()<1e-6&&Slow.Consumed==1))return Finish();
    const auto RateRecord=WFTransit::Record(P,Slow.State);
    Check(TEXT("limited motion roundtrips exactly"),WFTransit::Restore(RateRecord,RP,RS)&&Json(WFTransit::Record(RP,RS))==Json(RateRecord));
    auto Bad=Clone(RateRecord);Set(M(Bad,"motion"),"routeRate",1.2);
    Check(TEXT("corrupt rate is rejected rather than normalised"),!WFTransit::Restore(Bad,RP,RS));
    Bad=Clone(RateRecord);Set(M(Bad,"motion"),"routeRate",.5);
    Check(TEXT("rate inconsistent with persisted actual velocity is rejected"),!WFTransit::Restore(Bad,RP,RS));
    auto Stop=WFSmoothFlight::Step(P,Slow.State,.2,{},false,0,0);
    Check(TEXT("zero thrust holds position and hides misleading ETA"),Stop.Valid&&Stop.State.Elapsed==Slow.State.Elapsed&&(Stop.State.Smooth->Position-Slow.State.Smooth->Position).Size()<.001&&Stop.State.Speed==0&&WFSmoothFlight::RemainingSeconds(P,Stop.State,0)<0);
    const auto Paused=WFSmoothFlight::Step(P,Slow.State,0,{},false,135,0);
    Check(TEXT("paused zero delta preserves entire motion record"),Paused.Valid&&Json(WFTransit::Record(P,Paused.State))==Json(RateRecord));
    auto Take=Slow.State;const auto StartPos=Take.Smooth->Position;bool OK=WFSmoothFlight::Request(P,Take,false);
    Check(TEXT("X starts braking without teleporting or resetting the limited velocity"),OK&&(Take.Smooth->Position-StartPos).Size()<.001&&FMath::Abs(Take.Smooth->StartRate-.75)<1e-8);
    for(int I=0;OK&&I<500&&Take.Smooth->Mode!=WFSmoothFlight::EMode::Manual;++I){auto Q=WFSmoothFlight::Step(P,Take,.02,{},false,135,0);OK=Q.Valid;Take=Q.State;}
    Check(TEXT("limited route braking actually reaches stationary manual"),OK&&Take.Smooth->Mode==WFSmoothFlight::EMode::Manual&&Take.Speed<1e-8);
    OK=OK&&WFSmoothFlight::Request(P,Take,true);
    for(int I=0;OK&&I<500&&Take.Smooth->Mode!=WFSmoothFlight::EMode::Auto;++I){auto Q=WFSmoothFlight::Step(P,Take,.02,{},false,135,0);OK=Q.Valid;Take=Q.State;}
    Check(TEXT("C resumes the existing route at the limited rate"),OK&&Take.Smooth->Mode==WFSmoothFlight::EMode::Auto&&Take.Smooth->RouteRate==.75);
    if(!Passed)return Finish();
    auto RunPath=[&](double Limit){
        WFTransit::FState S0=Initial;double Wall=0,Quantum=0;bool Valid=true;int N0=0;
        while(Valid&&S0.Smooth->Mode!=WFSmoothFlight::EMode::Finished&&N0++<20000){
            auto Q=WFSmoothFlight::Step(P,S0,.02,{},false,Limit,0);Valid=Q.Valid;
            if(!Valid)break;
            const double A0=FMath::Max(S0.Elapsed,P.EscapeSeconds),B0=FMath::Min(Q.State.Elapsed,P.EscapeSeconds+P.Route.Duration());
            Quantum+=FMath::Max(0.,B0-A0);Wall+=Q.Consumed;S0=Q.State;
        }
        return Make({{"valid",Valid&&S0.Smooth->Mode==WFSmoothFlight::EMode::Finished},{"wallSeconds",Wall},{"quantumSeconds",Quantum},{"expectedSeconds",(P.EscapeSeconds+P.ApproachSeconds)*180./Limit+P.Route.Duration()}});
    };
    const auto Healthy=RunPath(180),Limited=RunPath(135);
    Check(TEXT("both complete identical geometry; only conventional duration increases by 4/3"),B(Healthy,"valid")&&B(Limited,"valid")&&FMath::Abs(N(Healthy,"wallSeconds")-N(Healthy,"expectedSeconds"))<.021&&FMath::Abs(N(Limited,"wallSeconds")-N(Limited,"expectedSeconds"))<.021&&FMath::Abs(N(Healthy,"quantumSeconds")-N(Limited,"quantumSeconds"))<1e-8);
    Check(TEXT("ETA includes conventional derating and preserves quantum time"),FMath::Abs(WFSmoothFlight::RemainingSeconds(P,Initial,135)-N(Limited,"expectedSeconds"))<1e-8);
    Export(TEXT("navigation.json"),Make({{"healthy",Healthy},{"limited",Limited},{"singleSecond",RateRecord}}));
    if(!Passed)return Finish();
    const auto Snow=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF473_SNOW"))));
    const auto Bindings=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF473_BINDINGS"))));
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
        List Samples;int Ticks=0;Map BeforeUpgrade;
        while(R.G->Flight.State.Dock.IsEmpty()&&Ticks<30000&&!R.G->Flight.SaveFailed){
            const auto Previous=Clone(R.D());R.G->TickNavigation(.02f,true);Elapsed+=.02;++Ticks;
            if(!BeforeUpgrade&&I(R.D(),"state_schema")==22)BeforeUpgrade=Previous;
            const auto V0=M(R.D(),"voyage");Peak=FMath::Max(Peak,N(V0,"temperature"));
            if(FaultAt<0&&WFCold::Broken(R.D())){FaultAt=Elapsed;Check(TEXT("fault updates actual navigation drive limit"),R.G->Flight.PropulsionLimit==135);}
            const auto View=WFUI225::Read(*R.G);SawStellar|=bool(R.G->Flight.State.StellarTransfer);SawApproach|=View.Segment==TEXT("approach");
            if(View.Quantum)QuantumSeconds+=.02;

            if(Ticks%500==0)Samples.Add(V(Make({{"seconds",Elapsed},{"phase",View.Phase},{"mode",View.ModeId},{"cooling",View.Cooling},{"temperatureC",N(V0,"temperature")},{"quality",N(V0,"quality")},{"standby",WFCold::Standby(R.D())},{"speedLimit",View.Limit}})).Data);
        }
        if(!Check(Name+TEXT(": real rapid-quantum navigation reaches contracted relay without repair"),!R.G->Flight.SaveFailed&&R.G->Session.Dock()==TEXT("relay")&&SawStellar&&SawApproach&&FaultAt>0&&S(M(R.D(),"voyage"),"event")==TEXT("pump")))return;
        Check(TEXT("quantum cruise duration remains the measured MAIN468 24.20 seconds"),FMath::Abs(QuantumSeconds-24.20)<=.04);
        Check(TEXT("actual derated voyage is slower than the unchanged MAIN470 78.12 seconds"),Elapsed>80.);
        if(BeforeUpgrade){
            Export(TEXT("before-upgrade.json"),BeforeUpgrade);
            FRun Atomic(Root/TEXT("save_rate"));
            if(!Check(TEXT("independent save uses real pre-upgrade voyage state"),Atomic.Seed(BeforeUpgrade)))return;
            WFTransit::FPlan AP;WFTransit::FState AS;
            if(!WFTransit::Restore(M(M(Atomic.D(),"flight"),"stellar_transfer"),AP,AS)){Check(TEXT("preupgrade navigation readable"),false);return;}
            auto Next=WFSmoothFlight::Step(AP,AS,1.,{},false,135,0);auto Proposed=WFTransit::Record(AP,Next.State);
            const auto BeforeCommit=Json(Atomic.D()),Disk=Read(Atomic.Store->Path());const int OldVersion=I(Parse(Disk),"version");
            Atomic.WriteOk=false;
            Check(TEXT("denied route commit preserves whole campaign and disk"),Next.Valid&&Has(M(Proposed,"motion"),"routeRate")&&!Atomic.G->Session.CommitStellarPilot(Proposed,Next.Consumed)&&Json(Atomic.D())==BeforeCommit&&Read(Atomic.Store->Path())==Disk);
            Atomic.WriteOk=true;
            if(!Check(TEXT("retry promotes once and persists actual limited motion"),Atomic.G->Session.CommitStellarPilot(Proposed,Next.Consumed)&&I(Atomic.D(),"state_schema")==22&&I(Parse(Read(Atomic.Store->Path())),"version")==31))return;
            TArray<FString> Archives;IFileManager::Get().FindFiles(Archives,*(Atomic.Store->Path()+FString::Printf(TEXT(".upgrade-v%d-*"),OldVersion)),true,false);
            bool Exact=false;for(auto File:Archives)Exact|=Read(FPaths::GetPath(Atomic.Store->Path())/File)==Disk;
            Check(TEXT("format upgrade retains exact older envelope as recovery source"),Exact);
            Export(TEXT("limited-persisted.json"),Atomic.D());
            auto Wrong=Clone(Atomic.D());Set(Wrong,"state_schema",21);
            Check(TEXT("new motion cannot masquerade as an older format"),!FWayfarerSession::Valid(Wrong)&&!FWayfarerSaveStore::Decode(FWayfarerSaveStore::Encode(Wrong)));
        }else Check(TEXT("derated voyage produced a persisted rate"),false);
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

    Export(TEXT("core.json"),Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},
        {"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},{"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}}));
    Check(TEXT("one changed C03 navigation outcome recorded; unchanged K01 voyage reused"),Outcomes.Num()==1);
    Export(TEXT("journey.json"),Make({{"passed",Passed},{"outcomes",Outcomes},{"scope","Actual native accept/load/rapid navigation/deliver/unload/save/reopen. Deterministic pump fault, no player repair. C03 uses accepted real cargo tracks; hull/world collision callback is only finite-position validation. Not GPU/manual play, stochastic mean, final price/speed balance, or a published client."}}));
    return Finish();
