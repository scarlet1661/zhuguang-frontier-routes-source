    auto DockAt=[&](FRun& Run,const FString& Dock){
        for(int J=0;J<20000&&Run.G->Session.Dock().IsEmpty()&&!Run.G->Flight.SaveFailed;++J)Run.G->TickNavigation(.05f,true);
        Run.Remote();return Run.G->Session.Dock()==Dock;
    };
    const FString Yard=TEXT("haven"),Signed=TEXT("mine_surface");
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF336_PHASE"))==TEXT("reopen")){
        FRun Other(Root/TEXT("save_mid_return"));
        Check(TEXT("second process restores manual diversion, contract, cargo and damage"),
            !Other.Store->ReadOnly&&Other.G->Session.NavigationPort()==Yard&&Other.G->Session.DeliveryPort()==Signed&&
            !Other.G->Flight.Cruise&&I(Other.D(),"loaded")==2&&WFDriveDamage::Capacity(Other.D(),true)<1.);
        Check(TEXT("second process resumes toward the yard and retains original cargo"),
            Other.G->Travel()&&DockAt(Other,Yard)&&Other.G->Session.NavigationPort()==Signed&&!Other.G->Session.Allowed(TEXT("deliver")));
        Check(TEXT("settled campaign reopens without a second payment"),!F.Store->ReadOnly&&A(F.D(),"paid").Num()==1&&!F.G->Session.Allowed(TEXT("deliver")));
        return Finish();
    }
    if(!Check(TEXT("reach origin of signed eight-unit food run"),F.G->ChooseDestination(TEXT("agri_surface"))&&F.Fly(TEXT("agri_surface"))))return Finish();
    F.G->Session.DriveDamageCandidate=true;F.G->Session.SmoothFlightCandidate=true;
    if(!Check(TEXT("sign and load eight units and depart"),F.G->ChooseDestination(Signed)&&F.G->SelectOrder(TEXT("mine_food"))&&
        F.G->Act(TEXT("accept"))&&F.G->Act(TEXT("load"))&&F.Drain()&&!F.G->Session.AtFreightStopover()&&F.G->Travel()))return Finish();
    auto Phase=[&](const TCHAR* Wanted){
        for(int J=0;J<20000&&WFSecurity::Phase(F.D())!=Wanted&&!F.G->Flight.SaveFailed;++J)F.G->TickNavigation(.05f,true);
        return WFSecurity::Phase(F.D())==Wanted&&!F.G->Flight.SaveFailed;
    };
    auto Transfer=[&](){return M(M(F.D(),"flight"),"stellar_transfer");};
    auto At=[&](){WFTransit::FPlan P;WFTransit::FState Step;return WFTransit::Restore(Transfer(),P,Step)?WFTransit::Position(P,Step):FVector3d::ZeroVector;};
    if(!Check(TEXT("real projectile hits starboard before escape"),Phase(TEXT("decision"))&&F.G->Session.ChooseEscape()&&
        F.G->Session.CommitStellarPilot(Transfer(),3.)&&F.G->Session.CommitStellarPilot(Transfer(),1.)&&WFDriveDamage::Capacity(F.D(),true)<1.&&Phase(TEXT("await"))))return Finish();
    const auto Before=Clone(F.D());const auto Contact=Json(M(M(M(Before,"voyage"),"interception"),"contact"));const int Credits=I(Before,"credits");
    Set(Stats,"returnChoiceSeed",Before);
    const auto Choices=F.G->Session.ReturnPorts();
    if(!Check(TEXT("approach offers signed nearest port and reachable yard"),Choices.Num()==2&&Choices[0]==Signed&&Choices.Contains(Yard)&&!F.G->Session.Divert(TEXT("relay"))))return Finish();
    FRun Default(Root/TEXT("save_default"));Check(TEXT("two distinct C presses keep the signed route"),Default.Seed(Before)&&Default.G->Travel()&&
        Default.G->ReturnSelection==Signed&&Default.G->Travel()&&!Has(M(Default.D(),"voyage"),"diversion")&&WFSecurity::Phase(Default.D())==TEXT("resolved"));
    if(!Check(TEXT("first press opens chooser and does not write campaign"),F.G->Travel()&&F.G->ReturnSelection==Signed&&Json(F.D())==Json(Before)))return Finish();
    F.G->ReturnSelection=Yard;const auto Disk=Read(F.Store->Path());
    F.WriteOk=false;Check(TEXT("failed diversion preserves actual file, current route and selection"),!F.G->Session.Divert(Yard)&&Json(F.D())==Json(Before)&&Read(F.Store->Path())==Disk&&F.G->ReturnSelection==Yard);
    Check(TEXT("C save failure keeps chooser and does not change course"),!F.G->Travel()&&F.G->Flight.SaveFailed&&F.G->ReturnSelection==Yard&&F.G->Session.NavigationPort()==Signed&&Read(F.Store->Path())==Disk);
    F.WriteOk=true;const auto From=At();
    if(!Check(TEXT("confirm starts at actual ship position and keeps signed encounter"),F.G->Travel()&&F.G->Session.NavigationPort()==Yard&&
        F.G->Session.DeliveryPort()==Signed&&FVector3d::Dist(From,At())<.01&&Json(M(M(M(F.D(),"voyage"),"interception"),"contact"))==Contact))return Finish();
    for(int J=0;J<100;++J)F.G->TickNavigation(.05f,true);
    F.G->Stop();FRun Mid(Root/TEXT("save_mid_return"));
    if(!Check(TEXT("X, save and reopen keep chosen port"),!F.G->Flight.Cruise&&Mid.Seed(F.D())&&F.Reload()&&
        F.G->Session.NavigationPort()==Yard&&F.G->ReturnSelection.IsEmpty()))return Finish();
    auto Bad=Clone(F.D());Set(M(M(Bad,"flight"),"stellar_transfer"),"return_start",Array({0.,0.,0.}));
    Check(TEXT("invalid return-start record rejected"),!FWayfarerSession::Valid(Bad));
    if(!Check(TEXT("C resumes the diversion and hands over to local approach"),F.G->Travel()))return Finish();
    for(int J=0;J<20000&&F.G->Flight.State.StellarTransfer&&!F.G->Flight.SaveFailed;++J)F.G->TickNavigation(.05f,true);
    if(!Check(TEXT("local approach retains both destinations"),F.G->Flight.State.SceneContext==Yard&&F.G->Flight.State.Dock.IsEmpty()&&F.G->Session.NavigationPort()==Yard))return Finish();
    auto Arrived=F.G->Flight.State;Arrived.Dock=Yard;Arrived.Position=FWayfarerFlight::Port(Yard);
    const auto LocalBytes=Read(F.Store->Path());F.WriteOk=false;
    Check(TEXT("failed berth commit preserves diversion and cargo on disk"),!F.G->Session.SaveFlight(FWayfarerSession::FlightData(Arrived))&&F.G->Session.NavigationPort()==Yard&&Read(F.Store->Path())==LocalBytes);
    F.WriteOk=true;
    if(!Check(TEXT("dock at haven without delivering or spending credits"),DockAt(F,Yard)&&F.G->Session.DeliveryPort()==Signed&&
        F.G->Session.AtFreightStopover()&&!Has(M(F.D(),"voyage"),"diversion")&&!F.G->Session.Allowed(TEXT("deliver"))&&I(F.D(),"loaded")==2&&I(F.D(),"credits")==Credits&&A(F.D(),"paid").IsEmpty()))return Finish();
    if(!Check(TEXT("reload at yard and deliver at the original mining port exactly once"),F.Reload()&&F.G->Session.AtFreightStopover()&&F.Fly(Signed)&&!F.G->Session.AtFreightStopover()&&F.G->Act(TEXT("deliver"))&&F.Drain()&&
        A(F.D(),"paid").Num()==1&&!F.G->Act(TEXT("deliver"))))return Finish();
    return Finish();
