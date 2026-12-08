    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF439_OUT"));
    auto Dump=[&](const TCHAR* Name,const Map& Data){FFileHelper::SaveStringToFile(Json(Data),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    const auto Phase=FPlatformMisc::GetEnvironmentVariable(TEXT("WF439_PHASE"));
    if(Phase==TEXT("reopen")){
        WFTransit::FPlan P;WFTransit::FState S0;
        if(!Check(TEXT("second process restores saved rapid chain without money cargo or route reinterpretation"),F.G->Session.IsValid()&&Json(F.D())==Read(Out/TEXT("mid-flight.json"))&&F.G->StellarSample(P,S0)&&P.RapidQuantum))return Finish();
        F.G->Session.RapidQuantumCandidate=false; // Existing saved route owns its rules even if new-departure opt-in is off.
        Check(TEXT("loaded presentation establishes a fresh event cursor without replay"),F.G->TransitPresentation().Cue==WFTransitPresentation::ECue::None);
        F.Remote();if(!Check(TEXT("loaded chain accepts navigator resume"),F.G->Travel()))return Finish();
        for(int J=0;J<15000&&F.G->Flight.State.Dock.IsEmpty();++J){F.G->TickNavigation(.02f,true);if(F.G->Flight.SaveFailed)break;}
        Check(TEXT("automatic remaining legs reach unchanged local approach and dock at outer hub"),F.G->Session.Dock()==TEXT("outer_hub")&&!F.G->Flight.SaveFailed);
        const auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF439_SEED"))));
        Check(TEXT("one new port cycle, unchanged own goods and balance, no per-hop settlement"),I(M(F.E(),"market"),"cycle")==I(M(M(Seed,"economy"),"market"),"cycle")+1&&I(F.D(),"credits")==I(Seed,"credits")&&Json(M(F.E(),"hold"))==Json(M(M(Seed,"economy"),"hold"))&&F.Reload());
        Dump(TEXT("final-state.json"),F.D());return Finish();
    }
    if(Phase==TEXT("core")){
        auto Core=Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},{"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},{"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}});
        Dump(TEXT("core.json"),Core);return Finish();
    }
    const auto Legacy=WFTransitAudit::Run(),OldCurves=WFFlightPath::Audit();
    Dump(TEXT("legacy-transit.json"),Legacy);Dump(TEXT("legacy-curves.json"),OldCurves);
    const auto Baseline=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF439_LEGACY_BASELINE"))));
    const auto LC=A(Legacy,"checks"),BC=A(Baseline,"checks");bool SameLegacy=BC.Num()==108&&LC.Num()==BC.Num();
    for(int J=0;SameLegacy&&J<LC.Num();++J)SameLegacy=S(LC[J]->AsObject(),"name")==S(BC[J]->AsObject(),"name")&&B(LC[J]->AsObject(),"pass")==B(BC[J]->AsObject(),"pass");
    Check(TEXT("transit outcomes exactly match measured published437 baseline; conservative curves pass"),SameLegacy&&B(OldCurves,"passed"));
    auto Entry=[](const FString& Id){return WFQuantumNavigation::DepartureGate(Id);};
    List Routes;bool All=true,AtLeastTwo=false;
    for(const auto& A0:WFStellar::Locations())for(const auto& B0:WFStellar::Locations())if(A0.Id!=B0.Id){
        auto P=WFQuantumNavigation::Plan(A0.Id,B0.Id,Entry(A0.Id));WFTransit::FState S0;
        bool OK=P.Valid&&WFSmoothFlight::Enable(P,S0,20.);
        if(OK){
            const double Begin=P.EscapeSeconds+P.Route.ChargeSeconds;
            const auto Preview=WFRoutePreview::Query(A0.Id,B0.Id,true);
            OK=Begin==5.5&&P.Route.CruiseSeconds>=15&&P.Route.CruiseSeconds<=28&&
                FMath::Abs((P.Route.Points[0]-A0.Frame.ToSystem(Entry(A0.Id))).Size()-60)<.001&&
                B(Preview,"valid")&&N(Preview,"quantumSeconds")==P.Route.Duration()&&I(Preview,"quantumLegs")==P.Route.Points.Num()-1;
            for(int J=1;J<P.Route.Points.Num();++J)OK&=(P.Route.Points[J]-P.Route.Points[J-1]).Size()<=WFQuantumNavigation::LegRangeMetres+.01;
            int MaxLeg=-1;bool Charge=false,Finished=false;
            for(int J=0;J<4000&&!Finished&&OK;++J){const auto Next=WFTransit::Advance(P,S0,.05);OK&=Next.Valid;if(!Next.Valid)break;S0=Next.State;
                MaxLeg=FMath::Max(MaxLeg,WFQuantumNavigation::Leg(P,S0.Elapsed).Index);Charge|=WFTransit::Phase(P,S0)==TEXT("charge");Finished=Next.JustCompleted;}
            OK&=Finished&&Charge&&MaxLeg==P.Route.Points.Num()-2&&(WFTransit::Position(P,S0)-B0.Frame.ToSystem(P.Exit)).Size()<.001;
            AtLeastTwo|=P.Route.Points.Num()>2;
        }
        All&=OK;Routes.Add(V(Make({{"from",A0.Id},{"to",B0.Id},{"passed",OK},{"cruiseSeconds",P.Route.CruiseSeconds},{"legs",P.Route.Points.Num()-1}})).Data);
    }
    Dump(TEXT("routes.json"),Make({{"passed",All},{"routes",Routes}}));
    if(!Check(TEXT("all 56 canonical routes quantum 5.5s after safe admission, auto-chain and arrive; previews match"),All&&Routes.Num()==56&&AtLeastTwo))return Finish();
    List Timings;bool Timed=true;
    for(const auto& Place:WFStellar::Locations()){
        FWayfarerFlight Local;Local.State.Dock=Local.OriginPort=Local.State.SceneContext=Place.Id;
        Local.State.Position=FWayfarerFlight::Port(Place.Id);Local.Destination=Place.Id==TEXT("haven")?TEXT("relay"):TEXT("haven");Local.CanTravel=true;
        Local.Persist=[](const FWayfarerFlightSnapshot&,bool){return true;};
        Local.ConfigureSurfacePorts({WFSurface::AgriculturalProfile(),WFSurface::MiningProfile()},[](FVector3f A0,FVector3f B0){return !A0.ContainsNaN()&&!B0.ContainsNaN();});
        bool OK=Local.StartJourney(true,false);double Clock=0.;
        while(OK&&Clock<30.&&!WFQuantumNavigation::AdmitEntry(Place.Id,FVector3d(Local.State.Position-FWayfarerFlight::Port(Place.Id)))){Local.Tick(.02f,true);Clock+=.02;OK=!Local.SaveFailed&&Local.StopReason.IsEmpty();}
        const auto Plan=WFQuantumNavigation::Plan(Place.Id,Local.Destination,FVector3d(Local.State.Position-FWayfarerFlight::Port(Place.Id)));
        const double Total=Clock+Plan.EscapeSeconds+Plan.Route.ChargeSeconds;OK&=Plan.Valid&&Total<10.;Timed&=OK;
        Timings.Add(V(Make({{"port",Place.Id},{"localSeconds",Clock},{"startToQuantumSeconds",Total},{"passed",OK}})).Data);
    }
    Dump(TEXT("all-departure-timing.json"),Make({{"passed",Timed},{"ports",Timings},{"physicalHullVerified",false},{"limit","Production local pilot with finite-only clearance callback; real hull sweep and frame timing remain to verify."}}));
    if(!Check(TEXT("all eight unobstructed local departures plus alignment reach quantum within ten seconds"),Timed))return Finish();
    Check(TEXT("berth and below-clearance surface entry cannot start quantum"),!WFQuantumNavigation::Plan(TEXT("haven"),TEXT("relay"),{}).Valid&&!WFQuantumNavigation::Plan(TEXT("agri_surface"),TEXT("haven"),{}).Valid);
    // Short inter-orbit route deliberately crosses the agricultural world.
    auto P=WFQuantumNavigation::Plan(TEXT("haven"),TEXT("meadow"),Entry(TEXT("haven")));WFTransit::FState S0;
    WFSmoothFlight::Enable(P,S0,20.);bool Inside=false,QuantumClear=true;
    for(int J=0;J<1000;++J){const auto Next=WFTransit::Advance(P,S0,.02);if(!Next.Valid){QuantumClear=false;break;}
        for(const auto& Seg:WFQuantumNavigation::MaterialSegments(P,S0,Next.State))QuantumClear&=WFPlanetSurface::ClearSegment(Seg.From,Seg.To,20.);
        S0=Next.State;if(!WFQuantumNavigation::SafePoint(WFTransit::Position(P,S0))){Inside=true;break;}}
    if(!Check(TEXT("canonical quantum can cross solid planet without exempting material portions"),Inside&&QuantumClear&&WFQuantumNavigation::InQuantum(P,S0)))return Finish();
    const auto InsideRecord=WFTransit::Record(P,S0);WFTransit::FPlan Reopened;WFTransit::FState ReopenedState;
    Check(TEXT("save/reload inside quantum preserves exact path and valid nonmaterial state"),WFTransit::Restore(InsideRecord,Reopened,ReopenedState)&&Equal(V(InsideRecord).Data,V(WFTransit::Record(Reopened,ReopenedState)).Data));
    Check(TEXT("forged route signature fails closed"),[&](){auto Bad=Clone(InsideRecord);Set(Bad,"signature","wrong");return !WFTransit::Restore(Bad,Reopened,ReopenedState);}());
    if(!Check(TEXT("manual takeover from solid world begins safe braking"),WFSmoothFlight::Request(P,S0,false)))return Finish();
    bool BrakingOK=true;int BrakeTicks=0;
    while(S0.Smooth->Mode!=WFSmoothFlight::EMode::Manual&&BrakeTicks++<5000){auto N0=WFTransit::Advance(P,S0,.02);BrakingOK&=N0.Valid;if(!N0.Valid)break;S0=N0.State;}
    Check(TEXT("manual control is handed over only after exiting solid matter"),BrakingOK&&S0.Smooth->Mode==WFSmoothFlight::EMode::Manual&&WFQuantumNavigation::SafePoint(S0.Smooth->Position)&&S0.Smooth->Velocity.IsNearlyZero());
    const auto ManualBefore=S0;const auto ManualNext=WFTransit::Pilot(P,S0,.02,{0,0,1},true,180,0);
    Check(TEXT("manual flight keeps a physical sweep even at a quantum route time"),ManualNext.Valid&&WFQuantumNavigation::MaterialSegments(P,ManualBefore,ManualNext.State).Num()==1&&!WFQuantumNavigation::InQuantum(P,ManualNext.State));
    Check(TEXT("C resumes same itinerary after safe X stop"),WFSmoothFlight::Request(P,S0,true));
    for(int J=0;J<200&&!S0.Running;++J){auto N0=WFTransit::Advance(P,S0,.02);if(!N0.Valid)break;S0=N0.State;}
    Check(TEXT("phase-boundary clipping preserves local departure and arrival"),[&](){
        auto Q=WFQuantumNavigation::Plan(TEXT("haven"),TEXT("relay"),Entry(TEXT("haven")));WFTransit::FState A0;WFSmoothFlight::Enable(Q,A0,20.);
        A0=WFTransit::Advance(Q,A0,5.).State;A0=WFTransit::Advance(Q,A0,Q.EscapeSeconds+Q.Route.ChargeSeconds-5.-.01).State;auto B0=WFTransit::Advance(Q,A0,.02).State;
        const auto Seg=WFQuantumNavigation::MaterialSegments(Q,A0,B0);
        return Seg.Num()==1&&(Seg[0].To-Q.Route.Points[0]).Size()<.001;
    }());
    auto ContactPlan=WFQuantumNavigation::Plan(TEXT("haven"),TEXT("relay"),Entry(TEXT("haven")));WFTransit::FState Contact;WFSmoothFlight::Enable(ContactPlan,Contact,20.);
    Check(TEXT("existing pursuit contact remains on destination approach outside quantum"),WFFreightPursuit::Contact(ContactPlan,Contact)&&ContactPlan.Smooth&&Contact.Elapsed>=ContactPlan.EscapeSeconds+ContactPlan.Route.Duration());
    // Real gameplay, independent durable save. No personal PlayerData is read.
    const auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF439_SEED"))));
    if(!Check(TEXT("previous earned campaign opens unchanged with rapid opt-in"),Seed&&F.Seed(Seed)&&F.G->Session.IsValid()))return Finish();
    if(!Check(TEXT("choose outer hub and begin departure using normal command"),F.G->ChooseDestination(TEXT("outer_hub"))&&F.G->Travel()))return Finish();
    double DepartClock=0;
    for(int J=0;J<10000&&!F.G->Flight.State.StellarTransfer;++J){F.G->TickNavigation(.02f,true);DepartClock+=.02;if(F.G->Flight.SaveFailed)break;}
    if(!Check(TEXT("departure transfers to versioned rapid plan through original local guard"),F.G->StellarSample(P,S0)&&P.RapidQuantum&&!F.G->Flight.SaveFailed))return Finish();
    Dump(TEXT("departure-timing.json"),Make({{"startToLocalGateSeconds",DepartClock},{"localGateToQuantumSeconds",P.EscapeSeconds+P.Route.ChargeSeconds},{"totalSeconds",DepartClock+P.EscapeSeconds+P.Route.ChargeSeconds},{"limit","CPU local movement; physical berth clearance and natural client timing require Shipping"}}));
    Check(TEXT("normal command reaches rapid quantum in under ten seconds excluding boarding machinery"),DepartClock+P.EscapeSeconds+P.Route.ChargeSeconds<10.);
    for(int J=0;J<600&&S0.Elapsed<9.;++J){F.G->TickNavigation(.02f,true);if(!F.G->StellarSample(P,S0)||F.G->Flight.SaveFailed)break;}
    if(!Check(TEXT("gameplay enters first quantum leg"),WFQuantumNavigation::InQuantum(P,S0)))return Finish();
    F.G->Pause();F.G->StellarSample(P,S0);const auto PauseRecord=Json(WFTransit::Record(P,S0));const auto PauseData=Json(F.D());
    for(int J=0;J<20;++J)F.G->TickNavigation(.1f,true);
    WFTransit::FState Held;F.G->StellarSample(P,Held);
    Check(TEXT("pause freezes path and balance without route steps"),PauseRecord==Json(WFTransit::Record(P,Held))&&PauseData==Json(F.D())&&F.G->TransitPresentation().Suspended);
    F.G->Resume();F.Remote();F.G->TickNavigation(.02f,true);
    const auto Disk=Read(F.Store->Path()),BeforeData=Json(F.D());F.WriteOk=false;
    Check(TEXT("failed checkpoint retains durable money goods and route at last confirmed point"),!F.G->CheckpointNavigation()&&Read(F.Store->Path())==Disk&&Json(F.D())==BeforeData&&F.G->Flight.SaveFailed);
    F.WriteOk=true;if(!Check(TEXT("retry resumes without duplicate departure"),F.G->Travel()&&!F.G->Flight.SaveFailed))return Finish();
    F.G->Stop();F.G->StellarSample(P,S0);
    Check(TEXT("braking remains visually quantum without early manual label or interruption cue"),S0.Smooth->Mode==WFSmoothFlight::EMode::BrakeRoute&&F.G->TransitPresentation().ShowQuantum&&F.G->TransitPresentation().Control==TEXT("braking")&&F.G->TransitPresentation().QuantumPhase==TEXT("cruise")&&F.G->TransitPresentation().Cue==WFTransitPresentation::ECue::None);
    for(int J=0;J<500;++J){F.G->TickNavigation(.02f,true);F.G->StellarSample(P,S0);if(S0.Smooth->Mode==WFSmoothFlight::EMode::Manual||F.G->Flight.SaveFailed)break;}
    Check(TEXT("actual X control reaches safe manual flight"),!F.G->Flight.SaveFailed&&S0.Smooth->Mode==WFSmoothFlight::EMode::Manual&&WFQuantumNavigation::SafePoint(S0.Smooth->Position));
    if(!Check(TEXT("actual C rejoins automatic chain"),F.G->Travel()))return Finish();
    for(int J=0;J<300;++J){F.G->TickNavigation(.02f,true);if(F.G->Flight.SaveFailed)break;}
    if(!Check(TEXT("mid-chain save exits cleanly"),!F.G->Flight.SaveFailed&&F.G->PrepareExit()))return Finish();
    Dump(TEXT("mid-flight.json"),F.D());return Finish();
