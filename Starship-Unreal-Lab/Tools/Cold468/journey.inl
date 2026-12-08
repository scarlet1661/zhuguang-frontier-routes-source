    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF468_OUT"));
    auto Export=[&](const FString& Name,const Map& Data){return FFileHelper::SaveStringToFile(Json(Data),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    const auto Snow=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF468_SNOW"))));
    const auto Cold=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF468_COLD"))));
    const auto Bindings=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF468_BINDINGS"))));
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
            if(FaultAt<0&&WFCold::Broken(R.D()))FaultAt=Elapsed;
            const auto View=WFUI225::Read(*R.G);SawStellar|=bool(R.G->Flight.State.StellarTransfer);SawApproach|=View.Segment==TEXT("approach");
            if(View.Quantum)QuantumSeconds+=.02;
            if(Ticks%500==0)Samples.Add(V(Make({{"seconds",Elapsed},{"phase",View.Phase},{"mode",View.ModeId},{"cooling",View.Cooling},{"temperatureC",N(V0,"temperature")},{"quality",N(V0,"quality")},{"standby",WFCold::Standby(R.D())}})).Data);
        }
        if(!Check(Name+TEXT(": real rapid-quantum navigation reaches contracted relay without repair"),!R.G->Flight.SaveFailed&&R.G->Session.Dock()==TEXT("relay")&&SawStellar&&SawApproach&&FaultAt>0&&S(M(R.D(),"voyage"),"event")==TEXT("pump")))return;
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
    Journey(TEXT("K01-cold-max"),Cold);
    Check(TEXT("two complete independently saved cold-business outcomes recorded"),Outcomes.Num()==2);
    Export(TEXT("journey.json"),Make({{"passed",Passed},{"outcomes",Outcomes},{"scope","Actual native accept/load/rapid navigation/deliver/unload/save/reopen. Deterministic pump fault, no player repair. C03 uses accepted real cargo tracks; hull/world collision callback is only finite-position validation. Not GPU/manual play, stochastic mean, final price/speed balance, or a published client."}}));
    return Finish();
